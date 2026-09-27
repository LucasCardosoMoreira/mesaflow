"""Explicit, idempotent initialization. Never called during API startup."""
from decimal import Decimal
from sqlalchemy import select
from .db import SessionLocal
from .models import *
from .config import settings
from .security import hasher
from .schemas import OrderInput, Transition
from .services import create_order, transition


def initialize():
    with SessionLocal.begin() as db:
        manager = db.scalar(select(Employee).where(Employee.username == "gerente"))
        if not manager:
            if len(settings.bootstrap_password) < 12:
                raise RuntimeError("Configure BOOTSTRAP_PASSWORD com pelo menos 12 caracteres.")
            manager = Employee(name="Lucas Oliveira", username="gerente", role="manager", password_hash=hasher.hash(settings.bootstrap_password), email="gerente@example.test")
            db.add(manager)
            db.flush()
        if not settings.demo_mode:
            print("Gerente inicial disponível; seed de demonstração desabilitado.")
            return
        if settings.environment == "production" or len(settings.demo_password) < 12:
            raise RuntimeError("Seed exige ambiente demonstrativo e DEMO_PASSWORD >= 12 caracteres.")
        for username, name, role in [("atendimento", "Ana Santos", "service"), ("cozinha", "Rafael Lima", "kitchen"), ("estoque", "Marina Costa", "stock")]:
            if not db.scalar(select(Employee).where(Employee.username == username)):
                db.add(Employee(name=name, username=username, role=role, password_hash=hasher.hash(settings.demo_password)))
        cats = {}
        for name in ["Hambúrgueres", "Porções", "Bebidas", "Sobremesas"]:
            cat = db.scalar(select(Category).where(Category.name == name))
            if not cat:
                cat = Category(name=name)
                db.add(cat)
                db.flush()
            cats[name] = cat
        ins = {}
        for name, unit, balance, minimum in [("Pão brioche","un",200,20),("Hambúrguer bovino","un",200,20),("Queijo cheddar","g",20000,2000),("Alface","g",5000,500),("Batata","g",30000,3000),("Refrigerante lata","un",120,15),("Suco natural","ml",20000,2000),("Brownie","un",8,10),("Molho da casa","g",10000,1000)]:
            i = db.scalar(select(Ingredient).where(Ingredient.name == name))
            if not i:
                i = Ingredient(name=name, unit=unit, balance=balance, minimum=minimum)
                db.add(i)
                db.flush()
                db.add(StockMove(ingredient_id=i.id, kind="adjustment", quantity=balance, actor="Inicialização demonstrativa", reason="Saldo inicial fictício"))
            ins[name] = i
        for name, cnpj, names in [("Sabor & Origem Alimentos", "00000000000101", ["Pão brioche","Hambúrguer bovino","Queijo cheddar","Brownie"]),("Horta do Cerrado", "00000000000102", ["Alface","Batata","Suco natural","Molho da casa"]),("Bebidas Central", "00000000000103", ["Refrigerante lata"])]:
            supplier = db.scalar(select(Supplier).where(Supplier.cnpj == cnpj))
            if not supplier:
                supplier = Supplier(name=name, cnpj=cnpj, phone="(62) 3000-0000", email="contato@example.test")
                db.add(supplier)
                db.flush()
                db.add_all([Supply(supplier_id=supplier.id, ingredient_id=ins[n].id) for n in names])
        samples = [
            ("Classic da casa","Hambúrgueres","Brioche macio, burger de 160 g, cheddar e molho artesanal.",29.9,"burger",[("Pão brioche",1),("Hambúrguer bovino",1),("Queijo cheddar",30),("Molho da casa",20)]),
            ("Double cheddar","Hambúrgueres","Dois burgers, cheddar cremoso e nosso molho da casa.",39.9,"double",[("Pão brioche",1),("Hambúrguer bovino",2),("Queijo cheddar",60),("Molho da casa",20)]),
            ("Green burger","Hambúrgueres","Burger artesanal, alface fresca, cheddar e brioche dourado.",32.9,"green",[("Pão brioche",1),("Hambúrguer bovino",1),("Queijo cheddar",30),("Alface",25)]),
            ("Batata rústica","Porções","Batatas douradas com ervas e molho da casa. Porção de 250 g.",18.9,"fries",[("Batata",250),("Molho da casa",30)]),
            ("Refrigerante lata","Bebidas","Lata de 350 ml, servida bem gelada.",7.5,"soda",[("Refrigerante lata",1)]),
            ("Suco natural","Bebidas","Suco de laranja preparado na hora. Copo de 300 ml.",10.9,"juice",[("Suco natural",300)]),
            ("Brownie artesanal","Sobremesas","Chocolate intenso, casquinha crocante e interior macio.",14.9,"brownie",[("Brownie",1)])]
        products = []
        for name, cat, description, price, image, recipes in samples:
            p = db.scalar(select(Product).where(Product.name == name))
            if not p:
                p = Product(name=name, category_id=cats[cat].id, description=description, price=Decimal(str(price)), image=f"/images/{image}.svg", recipes=[Recipe(ingredient_id=ins[n].id, quantity=q, unit=ins[n].unit) for n,q in recipes])
                db.add(p)
                db.flush()
            products.append(p)
        for number in range(1,13):
            if not db.scalar(select(Table).where(Table.number == number)):
                db.add(Table(number=number, seats=2 if number<5 else 4))
        db.flush()
        if not db.scalar(select(Order.id).limit(1)):
            s = AuthSession(id=uid(), employee_id=manager.id, csrf=uid(), expires_at=now())
            db.add(s)
            db.flush()
            tables = db.scalars(select(Table).order_by(Table.number)).all()
            for idx, (name, state) in enumerate([("Beatriz", "waiting"),("Pedro", "preparing"),("Julia", "ready"),("Carlos", "delivering"),("Mariana", "delivered")]):
                delivery = state == "delivering"
                data = OrderInput(name=name, mode="delivery" if delivery else "table", table_id=None if delivery else tables[idx].id, address="Rua das Flores, 123, Centro" if delivery else "", payment_method="pix", items=[{"product_id": products[idx%3].id,"quantity":1,"notes":"Sem cebola" if idx==0 else ""},{"product_id":products[4].id,"quantity":1}])
                o = create_order(db,data,s, f"seed-{idx}")
                for step in ["preparing","ready","delivering" if delivery else "delivered"]:
                    if o.status == state:
                        break
                    transition(db,o,Transition(status=step,version=o.version,reason="Cenário fictício da apresentação"),s)
            # Only this explicit fixture payment counts as demo revenue.
            db.add(Payment(tab_id=o.tab_id, amount=o.total, method="pix", status="paid", provider="Demonstração — seed", actor="Inicialização demonstrativa"))
            db.flush()
            from .services import close_if_finished
            close_if_finished(db,db.get(Tab,o.tab_id))
        print("Seed idempotente concluído. Contas: gerente, atendimento, cozinha, estoque.")


if __name__ == "__main__":
    initialize()
