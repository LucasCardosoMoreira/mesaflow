import hashlib
from collections import defaultdict
from decimal import Decimal
from sqlalchemy import select, func
from .models import *
from .schemas import OrderInput
from .security import fail, actor, audit, lock

OPERATION_ROLES = ("manager", "service", "kitchen")


def accessible(order, current):
    if current.employee:
        if current.employee.role not in OPERATION_ROLES:
            fail(403, "Acesso restrito à operação.")
    elif order.client_id != current.id:
        fail(404, "Pedido não encontrado.")


def get_order(db, order_id, current, locked=False):
    stmt = select(Order).where(Order.id == order_id)
    if locked:
        stmt = stmt.with_for_update()
    order = db.scalar(stmt.execution_options(populate_existing=True))
    if not order:
        fail(404, "Pedido não encontrado.")
    accessible(order, current)
    return order


def tab_total(db, tab_id):
    return db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.tab_id == tab_id, Order.status != "cancelled")) or Decimal(0)


def tab_paid(db, tab_id):
    return db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.tab_id == tab_id, Payment.status == "paid")) or Decimal(0)


def serialize_order(db, order):
    tab = db.get(Tab, order.tab_id)
    table = db.get(Table, tab.table_id) if tab.table_id else None
    paid = tab_paid(db, tab.id) >= tab_total(db, tab.id) and tab_total(db, tab.id) > 0
    return {"id": order.id, "number": order.number, "name": order.name, "mode": order.mode, "address": order.address, "table_id": tab.table_id, "table_number": table.number if table else None, "tab_id": tab.id, "payment_method": order.payment_method, "payment_status": "paid" if paid else "pending", "status": order.status, "total": str(order.total), "version": order.version, "cancel_requested": order.cancel_requested, "created_at": order.created_at.isoformat(), "employee_id": order.employee_id, "external": bool(order.external_id), "items": [{"product_id": i.product_id, "name": i.name, "quantity": i.quantity, "price": str(i.price), "notes": i.notes} for i in order.items], "history": [{"status": h.status, "actor": h.actor, "reason": h.reason, "created_at": h.created_at.isoformat()} for h in order.history]}


def requirements(items):
    result = defaultdict(Decimal)
    for item in items:
        for recipe in item.recipe_snapshot:
            result[recipe["ingredient_id"]] += Decimal(recipe["quantity"]) * item.quantity
    return result


def move_stock(db, demand, kind, current, order_id, reason):
    for ingredient_id in sorted(demand):
        quantity = demand[ingredient_id]
        ingredient = db.scalar(select(Ingredient).where(Ingredient.id == ingredient_id).with_for_update().execution_options(populate_existing=True))
        if kind == "reserve":
            if not ingredient.active or ingredient.balance - ingredient.reserved < quantity:
                fail(409, f"Estoque insuficiente de {ingredient.name}. Revise o carrinho.")
            ingredient.reserved += quantity
        elif kind == "release":
            ingredient.reserved -= quantity
        elif kind == "consume":
            ingredient.reserved -= quantity
            ingredient.balance -= quantity
        db.add(StockMove(ingredient_id=ingredient_id, order_id=order_id, kind=kind, quantity=quantity, actor=actor(current), reason=reason))
    db.flush()


def build_items(db, data, previous=None):
    result = []
    old = {i.product_id: i for i in (previous or [])}
    # Lock products in stable order to serialize recipe/price changes with snapshot creation.
    products = {p.id: p for p in db.scalars(select(Product).where(Product.id.in_([i.product_id for i in data.items])).order_by(Product.id).with_for_update())}
    for entry in data.items:
        product = products.get(entry.product_id)
        if not product or not product.active or not db.get(Category, product.category_id).active:
            fail(409, "Um produto não está mais disponível. Revise o carrinho.")
        snapshot = [{"ingredient_id": r.ingredient_id, "quantity": str(r.quantity), "unit": r.unit} for r in product.recipes]
        if not snapshot:
            fail(409, f"{product.name} está sem ficha técnica e não pode ser vendido.")
        prior = old.get(product.id)
        result.append(OrderItem(product_id=product.id, name=prior.name if prior else product.name, price=prior.price if prior else product.price, quantity=entry.quantity, notes=entry.notes, recipe_snapshot=prior.recipe_snapshot if prior else snapshot))
    return result


def idempotent(db, current, key, payload, scope):
    if not key or len(key) > 100:
        fail(400, "Informe Idempotency-Key (até 100 caracteres).")
    scope = f"{scope}:{current.id}"
    fingerprint = hashlib.sha256(payload.model_dump_json().encode()).hexdigest()
    lock(db, f"{scope}:{key}")
    record = db.get(Idempotency, (scope, key))
    if record and record.fingerprint != fingerprint:
        fail(409, "Esta chave já foi usada com outros dados.")
    return scope, fingerprint, record


def choose_tab(db, data, current):
    if data.tab_id:
        if not current.employee:
            fail(403, "Cliente não pode selecionar comanda administrativa.")
        tab = db.scalar(select(Tab).where(Tab.id == data.tab_id).with_for_update())
        if not tab or tab.closed or tab.table_id != (data.table_id if data.mode == "table" else None):
            fail(409, "Comanda inválida ou encerrada.")
        return tab
    if data.mode == "table":
        lock(db, f"table:{data.table_id}")
        if not db.get(Table, data.table_id):
            fail(422, "Mesa não encontrada.")
        tab = db.scalar(select(Tab).where(Tab.table_id == data.table_id, Tab.closed == False).with_for_update())
        if tab:
            if tab_paid(db, tab.id) > 0:
                fail(409, "Comanda paga aguardando entrega. Abra nova comanda após encerramento.")
            return tab
    tab = Tab(name=data.name, table_id=data.table_id if data.mode == "table" else None)
    db.add(tab)
    db.flush()
    return tab


def create_order(db, data, current, key, external_id=None):
    if current.employee and current.employee.role not in ("manager", "service"):
        fail(403, "Seu perfil não registra pedidos.")
    scope, fingerprint, record = idempotent(db, current, key, data, "order")
    if record:
        return db.get(Order, record.resource_id)
    if external_id:
        lock(db, external_id)
        prior = db.scalar(select(Order).where(Order.external_id == external_id))
        if prior:
            return prior
    tab = choose_tab(db, data, current)
    items = build_items(db, data)
    order = Order(name=data.name, mode=data.mode, address=data.address if data.mode == "delivery" else "", payment_method=data.payment_method, client_id=None if current.employee else current.id, employee_id=current.employee_id, tab_id=tab.id, items=items, total=sum((i.price*i.quantity for i in items), Decimal(0)), external_id=external_id)
    db.add(order)
    db.flush()
    move_stock(db, requirements(items), "reserve", current, order.id, "Envio do pedido")
    db.add(StatusEvent(order_id=order.id, status="waiting", actor=actor(current), reason="Pedido recebido"))
    db.add(Idempotency(scope=scope, key=key, fingerprint=fingerprint, resource_id=order.id))
    audit(db, current, "pedido.criado", order.id)
    db.flush()
    db.expire(order, ["history"])
    return order


def edit_order(db, order, data, current):
    if current.employee and current.employee.role not in ("manager", "service"):
        fail(403, "Seu perfil não altera pedidos.")
    tab = db.scalar(select(Tab).where(Tab.id == order.tab_id).with_for_update())
    if order.status != "waiting":
        fail(409, "O preparo já foi iniciado. Este pedido não pode ser alterado.")
    if order.version != data.version:
        fail(409, "Pedido atualizado em outro dispositivo. Revise os dados.")
    if tab_paid(db, tab.id) > 0 or tab.closed:
        fail(409, "Pedido de uma comanda já paga não pode ser alterado.")
    if data.mode != order.mode or data.table_id != tab.table_id:
        fail(422, "A modalidade e a mesa não podem mudar após o envio.")
    items = build_items(db, data, order.items)
    old, new = requirements(order.items), requirements(items)
    # Acquire the union before releasing/reserving to avoid interleaved lock order.
    db.scalars(select(Ingredient).where(Ingredient.id.in_(sorted(set(old)|set(new)))).order_by(Ingredient.id).with_for_update()).all()
    move_stock(db, old, "release", current, order.id, "Revisão do pedido")
    move_stock(db, new, "reserve", current, order.id, "Revisão do pedido")
    order.items = items
    order.total = sum((i.price*i.quantity for i in items), Decimal(0))
    order.name, order.address, order.payment_method = data.name, data.address, data.payment_method
    order.version += 1
    db.add(StatusEvent(order_id=order.id, status="waiting", actor=actor(current), reason="Itens alterados antes do preparo"))
    audit(db, current, "pedido.editado", order.id)
    db.flush()
    db.expire(order, ["history"])
    return order


def close_if_finished(db, tab):
    db.flush()
    orders = db.scalars(select(Order).where(Order.tab_id == tab.id)).all()
    if orders and all(o.status in ("delivered", "cancelled") for o in orders) and tab_paid(db, tab.id) >= tab_total(db, tab.id):
        tab.closed = True


def transition(db, order, data, current):
    role = current.employee.role
    tab = db.scalar(select(Tab).where(Tab.id == order.tab_id).with_for_update())
    if data.version != order.version:
        fail(409, "Pedido atualizado por outra pessoa. Atualize a tela.")
    if data.status == "cancelled":
        if role != "manager":
            fail(403, "Somente o gerente pode cancelar pedidos.")
        if order.status != "waiting":
            fail(409, "Cancelamento permitido somente em espera.")
        if tab_paid(db, tab.id) > 0:
            fail(409, "Comanda paga: é necessário estorno por integração real. Cancelamento bloqueado neste protótipo.")
        move_stock(db, requirements(order.items), "release", current, order.id, data.reason)
    else:
        next_state = {"waiting": "preparing", "preparing": "ready", "ready": "delivering" if order.mode == "delivery" else "delivered", "delivering": "delivered"}.get(order.status)
        if data.status != next_state:
            fail(409, "Transição inválida. Siga a próxima etapa do pedido.")
        allowed = ("manager", "kitchen") if data.status in ("preparing", "ready") else ("manager", "service")
        if role not in allowed:
            fail(403, "Seu perfil não pode executar esta etapa.")
        if data.status == "preparing":
            move_stock(db, requirements(order.items), "consume", current, order.id, data.reason)
    order.status = data.status
    order.version += 1
    db.add(StatusEvent(order_id=order.id, status=data.status, actor=actor(current), reason=data.reason))
    audit(db, current, "pedido.status", order.id, data.reason)
    close_if_finished(db, tab)
    db.flush()
    db.expire(order, ["history"])
    return order
