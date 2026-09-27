import secrets
from datetime import timedelta
from decimal import Decimal
from fastapi import FastAPI, Depends, Request, Response, Header
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from sqlalchemy import select, func, delete
from sqlalchemy.exc import IntegrityError, OperationalError
from .db import database
from .config import settings
from .models import *
from .schemas import *
from .security import session, roles, issue, session_data, digest, hasher, fail, actor, audit, lock
from .services import *
from .integrations import DemonstrationGateway, DemonstrationDelivery

app = FastAPI(title="MesaFlow API", version="1.0.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
operation = roles("manager", "service", "kitchen")
management = roles("manager")
inventory = roles("manager", "stock")
cashier = roles("manager", "service")


@app.middleware("http")
async def headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "public, max-age=0, must-revalidate" if request.url.path == "/api/menu" else "no-store"
    return response


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return JSONResponse({"error": {"code": exc.status_code, "message": str(exc.detail)}}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    fields = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return JSONResponse({"error": {"code": 422, "message": "Confira os campos. O pedido deve conter produtos e dados válidos.", "fields": fields}}, status_code=422)


@app.exception_handler(IntegrityError)
async def integrity_error(request, exc):
    return JSONResponse({"error": {"code": 409, "message": "Registro duplicado ou vínculo inválido. Revise os dados."}}, status_code=409)


@app.exception_handler(OperationalError)
async def connection_error(request, exc):
    return JSONResponse({"error": {"code": 503, "message": "Banco temporariamente indisponível. Tente novamente."}}, status_code=503)


@app.exception_handler(Exception)
async def unexpected_error(request, exc):
    return JSONResponse({"error": {"code": 500, "message": "Não foi possível concluir a operação. Tente novamente."}}, status_code=500)


@app.get("/api/health")
def health(db=Depends(database)):
    db.execute(select(1))
    return {"status": "ok", "demo": settings.demo_mode}


@app.get("/api/session")
def read_session(current=Depends(session)):
    return session_data(current)


@app.post("/api/session/guest")
def guest(request: Request, response: Response, db=Depends(database)):
    if request.headers.get("origin") and request.headers["origin"].rstrip("/") != settings.app_origin.rstrip("/"):
        fail(403, "Origem não autorizada.")
    previous = db.get(AuthSession, digest(request.cookies.get("mesaflow_session", "")))
    if previous and previous.expires_at > now():
        return session_data(previous)
    return session_data(issue(db, response))


@app.post("/api/auth/login")
def login(data: Login, request: Request, response: Response, current=Depends(session), db=Depends(database)):
    # Persisted lock and attempts: not a per-instance memory limiter.
    key = digest(data.username.lower())
    lock(db, f"login:{key}")
    limit = db.get(LoginLimit, key)
    if not limit:
        limit = LoginLimit(key=key, attempts=0, window=now())
        db.add(limit)
    if now()-limit.window > timedelta(minutes=15):
        limit.attempts, limit.window = 0, now()
    if limit.attempts >= 5:
        return JSONResponse({"error": {"code": 429, "message": "Muitas tentativas. Aguarde 15 minutos."}}, status_code=429)
    employee = db.scalar(select(Employee).where(Employee.username == data.username.lower(), Employee.active == True))
    valid = False
    try:
        valid = hasher.verify(employee.password_hash if employee else hasher.hash(secrets.token_urlsafe(20)), data.password)
    except Exception:
        pass
    if not valid:
        limit.attempts += 1
        return JSONResponse({"error": {"code": 401, "message": "Usuário ou senha inválidos."}}, status_code=401)
    limit.attempts = 0
    # Keep guest orders private in their original session; login rotates cookie.
    audit(db, current, "login", employee.id)
    return session_data(issue(db, response, employee.id))


@app.post("/api/auth/logout")
def logout(response: Response, current=Depends(session), db=Depends(database)):
    current.expires_at = now()
    response.delete_cookie("mesaflow_session", path="/", secure=settings.environment != "development", httponly=True, samesite="lax")
    return {"message": "Sessão encerrada."}


def product_data(p):
    return {"id": p.id, "name": p.name, "category_id": p.category_id, "description": p.description, "price": str(p.price), "image": p.image, "active": p.active, "recipes": [{"ingredient_id": r.ingredient_id, "quantity": str(r.quantity), "unit": r.unit} for r in p.recipes]}


@app.get("/api/menu")
def menu(db=Depends(database)):
    categories = db.scalars(select(Category).where(Category.active == True).order_by(Category.name)).all()
    products = db.scalars(select(Product).where(Product.active == True, Product.category_id.in_([c.id for c in categories])).order_by(Product.name)).all()
    result = []
    for p in products:
        # Do not leak administrative stock balances or recipes to public cache.
        available = bool(p.recipes) and all((i := db.get(Ingredient, r.ingredient_id)).active and i.balance-i.reserved >= r.quantity for r in p.recipes)
        result.append({k: v for k, v in product_data(p).items() if k != "recipes"} | {"available": available})
    return {"categories": [{"id": c.id, "name": c.name} for c in categories], "products": result, "tables": [{"id": t.id, "number": t.number} for t in db.scalars(select(Table).order_by(Table.number))], "updated_at": now().isoformat()}


@app.post("/api/orders", status_code=201)
def new_order(data: OrderInput, current=Depends(session), db=Depends(database), idempotency_key: str = Header(default="")):
    return serialize_order(db, create_order(db, data, current, idempotency_key))


@app.get("/api/orders")
def list_orders(status: str | None = None, page: int = 1, limit: int = 50, current=Depends(session), db=Depends(database)):
    if page < 1 or not 1 <= limit <= 100:
        fail(422, "Paginação inválida.")
    if current.employee and current.employee.role not in OPERATION_ROLES:
        fail(403, "Seu perfil não consulta pedidos.")
    stmt = select(Order)
    if not current.employee:
        stmt = stmt.where(Order.client_id == current.id)
    if status:
        stmt = stmt.where(Order.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    orders = db.scalars(stmt.order_by(Order.created_at.desc(), Order.id).offset((page-1)*limit).limit(limit)).all()
    return {"items": [serialize_order(db, o) for o in orders], "total": total, "page": page, "limit": limit}


@app.get("/api/orders/{order_id}")
def read_order(order_id: str, current=Depends(session), db=Depends(database)):
    return serialize_order(db, get_order(db, order_id, current))


@app.put("/api/orders/{order_id}")
def update_order(order_id: str, data: OrderInput, current=Depends(session), db=Depends(database)):
    return serialize_order(db, edit_order(db, get_order(db, order_id, current, True), data, current))


@app.post("/api/orders/{order_id}/status")
def status_order(order_id: str, data: Transition, current=Depends(operation), db=Depends(database)):
    return serialize_order(db, transition(db, get_order(db, order_id, current, True), data, current))


@app.post("/api/orders/{order_id}/cancellation-request")
def request_cancel(order_id: str, data: Reason, current=Depends(session), db=Depends(database)):
    order = get_order(db, order_id, current, True)
    if order.status != "waiting":
        fail(409, "O pedido já iniciou o preparo e não pode ser cancelado.")
    order.cancel_requested = True
    audit(db, current, "cancelamento.solicitado", order.id, data.reason)
    return {"message": "Solicitação enviada ao gerente. O pedido ainda não foi cancelado."}


def tab_data(db, tab):
    orders = db.scalars(select(Order).where(Order.tab_id == tab.id).order_by(Order.created_at)).all()
    table = db.get(Table, tab.table_id) if tab.table_id else None
    return {"id": tab.id, "name": tab.name, "table_id": tab.table_id, "table_number": table.number if table else None, "closed": tab.closed, "total": str(tab_total(db, tab.id)), "paid": str(tab_paid(db, tab.id)), "balance": str(tab_total(db, tab.id)-tab_paid(db, tab.id)), "orders": [serialize_order(db, o) for o in orders], "payments": [{"id": p.id, "amount": str(p.amount), "method": p.method, "status": p.status, "provider": p.provider} for p in db.scalars(select(Payment).where(Payment.tab_id == tab.id))]}


@app.get("/api/tables")
def tables(current=Depends(cashier), db=Depends(database)):
    result = []
    for t in db.scalars(select(Table).order_by(Table.number)):
        tab = db.scalar(select(Tab).where(Tab.table_id == t.id, Tab.closed == False))
        waiting = tab and not db.scalar(select(Order.id).where(Order.tab_id == tab.id, Order.status.notin_(["delivered", "cancelled"])).limit(1))
        result.append({"id": t.id, "number": t.number, "seats": t.seats, "state": "payment" if waiting else "occupied" if tab else "free", "tab": tab_data(db, tab) if tab else None})
    return result


@app.get("/api/tabs")
def tabs(current=Depends(cashier), db=Depends(database)):
    return [tab_data(db, t) for t in db.scalars(select(Tab).where(Tab.closed == False).order_by(Tab.created_at))]


@app.post("/api/tabs")
def open_tab(data: TabInput, current=Depends(cashier), db=Depends(database)):
    if data.table_id:
        lock(db, f"table:{data.table_id}")
        if not db.get(Table, data.table_id):
            fail(422, "Mesa inválida.")
        prior = db.scalar(select(Tab).where(Tab.table_id == data.table_id, Tab.closed == False))
        if prior:
            return tab_data(db, prior)
    tab = Tab(**data.model_dump())
    db.add(tab)
    db.flush()
    audit(db, current, "comanda.aberta", tab.id)
    return tab_data(db, tab)


@app.post("/api/tabs/{tab_id}/close")
def close_tab(tab_id: str, current=Depends(cashier), db=Depends(database)):
    tab = db.scalar(select(Tab).where(Tab.id == tab_id).with_for_update())
    if not tab:
        fail(404, "Comanda não encontrada.")
    if db.scalar(select(Order.id).where(Order.tab_id == tab.id).limit(1)):
        close_if_finished(db, tab)
        if not tab.closed:
            fail(409, "Entregue os pedidos e quite o saldo antes de encerrar.")
    else:
        tab.closed = True
    audit(db, current, "comanda.encerrada", tab.id)
    return {"message": "Comanda encerrada."}


@app.post("/api/tabs/{tab_id}/payments")
def pay(tab_id: str, data: PaymentInput, current=Depends(cashier), db=Depends(database), idempotency_key: str = Header(default="")):
    scope, fingerprint, prior = idempotent(db, current, idempotency_key, data, f"payment:{tab_id}")
    if prior:
        recorded = db.get(Payment, prior.resource_id)
        return {"id": recorded.id, "status": recorded.status, "amount": str(recorded.amount), "provider": recorded.provider}
    tab = db.scalar(select(Tab).where(Tab.id == tab_id).with_for_update())
    if not tab or tab.closed:
        fail(409, "Comanda encerrada ou inválida.")
    # Orders may be changing: all operations lock tab before adjusting totals.
    balance = tab_total(db, tab.id)-tab_paid(db, tab.id)
    if balance <= 0:
        fail(409, "Não há saldo a receber.")
    if data.outcome != "paid" and not settings.demo_mode:
        fail(403, "Simulação disponível somente em demonstração.")
    status, provider = DemonstrationGateway().confirm(data.outcome) if settings.demo_mode else ("paid", "Recebimento manual confirmado pelo caixa")
    payment = Payment(tab_id=tab.id, amount=balance, method=data.method, status=status, provider=provider, actor=actor(current))
    db.add(payment)
    db.flush()
    db.add(Idempotency(scope=scope, key=idempotency_key, fingerprint=fingerprint, resource_id=payment.id))
    audit(db, current, "pagamento."+status, payment.id, provider)
    close_if_finished(db, tab)
    return {"id": payment.id, "status": status, "amount": str(balance), "provider": provider}


@app.get("/api/dashboard")
def dashboard(current=Depends(management), db=Depends(database)):
    top = db.execute(select(OrderItem.name, func.sum(OrderItem.quantity).label("quantity")).join(Order).where(Order.status != "cancelled").group_by(OrderItem.name).order_by(func.sum(OrderItem.quantity).desc()).limit(5)).all()
    return {"ongoing": db.scalar(select(func.count(Order.id)).where(Order.status.notin_(["delivered", "cancelled"]))), "completed": db.scalar(select(func.count(Order.id)).where(Order.status == "delivered")), "received": str(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.status == "paid"))), "occupied": db.scalar(select(func.count(Tab.id)).where(Tab.closed == False, Tab.table_id != None)), "top": [{"name": n, "quantity": q} for n,q in top], "alerts": [{"id": i.id, "name": i.name, "available": str(i.balance-i.reserved), "unit": i.unit} for i in db.scalars(select(Ingredient).where(Ingredient.active == True, Ingredient.balance-Ingredient.reserved <= Ingredient.minimum))]}


@app.get("/api/audit")
def audits(page: int = 1, current=Depends(management), db=Depends(database)):
    if page < 1:
        fail(422, "Página inválida.")
    return [{"id": a.id, "actor": a.actor, "action": a.action, "resource": a.resource, "detail": a.detail, "created_at": a.created_at.isoformat()} for a in db.scalars(select(Audit).order_by(Audit.created_at.desc()).offset((page-1)*50).limit(50))]


@app.get("/api/admin/products")
def products(current=Depends(management), db=Depends(database)):
    return [product_data(p) for p in db.scalars(select(Product).order_by(Product.name))]


def save_product(db, data, current, product_id=None):
    category = db.get(Category, data.category_id)
    if not category or not category.active:
        fail(422, "Categoria inválida.")
    if len({r.ingredient_id for r in data.recipes}) != len(data.recipes):
        fail(422, "Não repita matérias-primas na ficha técnica.")
    for r in data.recipes:
        i = db.get(Ingredient, r.ingredient_id)
        if not i or not i.active or i.unit != r.unit:
            fail(422, "Matéria-prima indisponível ou unidade incompatível.")
    p = db.scalar(select(Product).where(Product.id == product_id).with_for_update()) if product_id else Product()
    if not p:
        fail(404, "Produto não encontrado.")
    for k,v in data.model_dump(exclude={"recipes"}).items():
        setattr(p,k,v)
    if product_id:
        p.recipes.clear()
        db.flush()
    p.recipes = [Recipe(**r.model_dump()) for r in data.recipes]
    db.add(p)
    db.flush()
    audit(db, current, "produto.salvo", p.id)
    return product_data(p)


@app.post("/api/admin/products")
def add_product(data: ProductInput, current=Depends(management), db=Depends(database)):
    return save_product(db, data, current)


@app.put("/api/admin/products/{product_id}")
def change_product(product_id: str, data: ProductInput, current=Depends(management), db=Depends(database)):
    return save_product(db, data, current, product_id)


RESOURCES = {"categories": (Category, CategoryInput), "ingredients": (Ingredient, IngredientInput), "suppliers": (Supplier, SupplierInput), "employees": (Employee, EmployeeInput)}


def resource_data(db, obj):
    result = {c.name: str(getattr(obj,c.name)) if isinstance(getattr(obj,c.name), Decimal) else getattr(obj,c.name) for c in obj.__table__.columns if c.name != "password_hash"}
    if isinstance(obj, Supplier):
        result["ingredient_ids"] = list(db.scalars(select(Supply.ingredient_id).where(Supply.supplier_id == obj.id)))
    return result


def resource_routes(resource, model, schema):
    permission = inventory if resource in ("ingredients", "suppliers") else management

    def listing(current=Depends(permission), db=Depends(database)):
        return [resource_data(db, o) for o in db.scalars(select(model).order_by(model.name))]

    def save(data, current, db, resource_id=None):
        obj = db.scalar(select(model).where(model.id == resource_id).with_for_update()) if resource_id else model()
        if not obj:
            fail(404, "Registro não encontrado.")
        values = data.model_dump(exclude={"password", "ingredient_ids"})
        if model is Ingredient and resource_id and values["unit"] != obj.unit:
            fail(409, "Unidade é imutável para preservar receitas e histórico.")
        if model is Employee:
            values["username"] = values["username"].lower()
            if resource_id == current.employee_id and (not values["active"] or values["role"] != "manager"):
                fail(409, "Não é permitido retirar o próprio acesso de gerente.")
            if not resource_id and not data.password:
                fail(422, "Informe senha com pelo menos 12 caracteres.")
            if data.password:
                obj.password_hash = hasher.hash(data.password)
        for k,v in values.items():
            setattr(obj,k,v)
        db.add(obj)
        db.flush()
        if model is Supplier:
            if any(not db.get(Ingredient, i) for i in data.ingredient_ids):
                fail(422, "Matéria-prima inválida.")
            db.execute(delete(Supply).where(Supply.supplier_id == obj.id))
            db.add_all([Supply(supplier_id=obj.id, ingredient_id=i) for i in set(data.ingredient_ids)])
        audit(db, current, resource+".salvo", obj.id)
        return resource_data(db, obj)

    def creating(data, current=Depends(permission), db=Depends(database)):
        return save(data,current,db)

    def updating(resource_id: str, data, current=Depends(permission), db=Depends(database)):
        return save(data,current,db,resource_id)

    creating.__annotations__["data"] = schema
    updating.__annotations__["data"] = schema
    app.add_api_route("/api/admin/"+resource, listing, methods=["GET"], name=resource+"_list")
    app.add_api_route("/api/admin/"+resource, creating, methods=["POST"], name=resource+"_create")
    app.add_api_route("/api/admin/"+resource+"/{resource_id}", updating, methods=["PUT"], name=resource+"_update")


for resource, (model,schema) in RESOURCES.items():
    resource_routes(resource, model, schema)


@app.delete("/api/admin/{resource}/{resource_id}")
def deactivate(resource: str, resource_id: str, current=Depends(session), db=Depends(database)):
    allowed = ("manager", "stock") if resource in ("ingredients", "suppliers") else ("manager",)
    if not current.employee or current.employee.role not in allowed:
        fail(403, "Permissão insuficiente.")
    model = Product if resource == "products" else RESOURCES.get(resource,(None,))[0]
    if not model:
        fail(404, "Cadastro não encontrado.")
    obj = db.scalar(select(model).where(model.id == resource_id).with_for_update())
    if not obj:
        fail(404, "Registro não encontrado.")
    if model is Employee and obj.id == current.employee_id:
        fail(409, "Não é permitido desativar o próprio acesso.")
    if model is Ingredient and obj.reserved > 0:
        fail(409, "Há insumos reservados. Aguarde os pedidos antes de desativar.")
    obj.active = False
    audit(db, current, resource+".desativado", obj.id)
    return {"message": "Registro desativado. Histórico preservado."}


@app.post("/api/stock/{ingredient_id}/movements")
def stock_change(ingredient_id: str, data: StockInput, current=Depends(inventory), db=Depends(database)):
    i = db.scalar(select(Ingredient).where(Ingredient.id == ingredient_id).with_for_update())
    if not i or not i.active:
        fail(404, "Matéria-prima não encontrada.")
    if data.quantity == 0 or i.balance+data.quantity < i.reserved:
        fail(409, "Movimentação inválida ou compromete reservas existentes.")
    i.balance += data.quantity
    db.add(StockMove(ingredient_id=i.id, kind="adjustment", quantity=data.quantity, actor=actor(current), reason=data.reason))
    audit(db, current, "estoque.ajustado", i.id, data.reason)
    return resource_data(db,i)


@app.get("/api/stock/movements")
def movements(page: int = 1, current=Depends(inventory), db=Depends(database)):
    if page < 1:
        fail(422, "Página inválida.")
    return [{"id": m.id, "ingredient": db.get(Ingredient,m.ingredient_id).name, "kind": m.kind, "quantity": str(m.quantity), "actor": m.actor, "reason": m.reason, "created_at": m.created_at.isoformat()} for m in db.scalars(select(StockMove).order_by(StockMove.created_at.desc()).offset((page-1)*50).limit(50))]


@app.get("/api/integrations")
def integrations(current=Depends(management)):
    return {"demo": settings.demo_mode, "payment": "Demonstração" if settings.demo_mode else "Recebimento manual", "delivery": "Demonstração" if settings.demo_mode else "Não configurado", "real_configured": False}


@app.post("/api/integrations/delivery")
def external_order(data: ExternalInput, current=Depends(management), db=Depends(database), idempotency_key: str = Header(default="")):
    if not settings.demo_mode:
        fail(403, "Integração simulada disponível somente em demonstração.")
    return serialize_order(db, create_order(db, data, current, idempotency_key, DemonstrationDelivery().key(data.provider,data.external_id)))
