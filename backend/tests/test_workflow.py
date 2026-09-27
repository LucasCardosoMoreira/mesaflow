from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import uuid
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import Ingredient, Order, Product, StockMove, OrderItem, Payment
from conftest import client


def payload(c, quantity=1, mode='pickup'):
    menu=c.get('/api/menu').json()
    p=next(p for p in menu['products'] if p['name']=='Classic da casa')
    return {'name':'Cliente de teste','mode':mode,'table_id':menu['tables'][-1]['id'] if mode=='table' else None,'payment_method':'pix','items':[{'product_id':p['id'],'quantity':quantity,'notes':'Sem cebola'}]}


def order(c, data=None, key=None):
    r=c.post('/api/orders',json=data or payload(c),headers={'Idempotency-Key':key or str(uuid.uuid4())})
    assert r.status_code==201,r.text
    return r.json()


def status(c,o,state):
    return c.post(f"/api/orders/{o['id']}/status",json={'status':state,'version':o['version'],'reason':'Teste de transição'})


def test_customer_kitchen_delivery_payment(guest,kitchen,service,manager):
    o=order(guest)
    assert any(x['id']==o['id'] for x in kitchen.get('/api/orders').json()['items'])
    assert o['payment_status']=='pending'
    o=status(kitchen,o,'preparing').json()
    o=status(kitchen,o,'ready').json()
    o=status(service,o,'delivered').json()
    assert o['status']=='delivered'
    r=service.post(f"/api/tabs/{o['tab_id']}/payments",json={'method':'pix','outcome':'paid'},headers={'Idempotency-Key':'pay-flow'})
    assert r.status_code==200,r.text
    assert guest.get('/api/orders/'+o['id']).json()['payment_status']=='paid'


def test_service_table_employee_link(service):
    o=order(service,payload(service,mode='table'))
    assert o['employee_id'] is not None and o['table_number']==12
    assert any(t['state']=='occupied' and t['number']==12 for t in service.get('/api/tables').json())


def test_edit_waiting_and_reject_after_preparation(guest,kitchen):
    data=payload(guest);o=order(guest,data)
    data['items'][0]['quantity']=2;data['version']=o['version']
    r=guest.put('/api/orders/'+o['id'],json=data)
    assert r.status_code==200,r.text
    o=r.json();assert Decimal(o['total'])==Decimal('59.80')
    o=status(kitchen,o,'preparing').json()
    data['version']=o['version']
    r=guest.put('/api/orders/'+o['id'],json=data)
    assert r.status_code==409 and 'preparo' in r.json()['error']['message']


def test_only_manager_cancels_and_releases(guest,service,manager,kitchen):
    o=order(guest)
    with SessionLocal() as db:
        before={i.id:i.reserved for i in db.scalars(select(Ingredient))}
    assert status(service,o,'cancelled').status_code==403
    assert status(guest,o,'cancelled').status_code==403
    assert guest.post('/api/orders/'+o['id']+'/cancellation-request',json={'reason':'Mudei de ideia'}).status_code==200
    r=status(manager,o,'cancelled');assert r.status_code==200,r.text
    with SessionLocal() as db:
        movements=db.scalars(select(StockMove).where(StockMove.order_id==o['id'],StockMove.kind=='release')).all()
        assert movements
        for m in movements:assert db.get(Ingredient,m.ingredient_id).reserved==before[m.ingredient_id]-m.quantity
    o2=order(guest);o2=status(kitchen,o2,'preparing').json()
    assert status(manager,o2,'cancelled').status_code==409


def test_empty_rejected(guest):
    data=payload(guest);data['items']=[]
    assert guest.post('/api/orders',json=data,headers={'Idempotency-Key':'empty'}).status_code==422


def test_idempotency_and_payload_conflict(guest):
    data=payload(guest)
    one=order(guest,data,'same');two=order(guest,data,'same')
    assert one['id']==two['id']
    data['items'][0]['quantity']=2
    assert guest.post('/api/orders',json=data,headers={'Idempotency-Key':'same'}).status_code==409
    with SessionLocal() as db:assert db.scalar(select(func.count()).select_from(Order).where(Order.client_id!=None))==1


def test_ten_duplicate_requests_do_not_duplicate(guest):
    data=payload(guest);cookie=dict(guest.cookies);headers=dict(guest.headers)
    def send(_):
        c=client();c.cookies.update(cookie);c.headers.update(headers)
        return c.post('/api/orders',json=data,headers={'Idempotency-Key':'concurrent-same'})
    with ThreadPoolExecutor(max_workers=10) as pool:responses=list(pool.map(send,range(10)))
    assert all(r.status_code==201 for r in responses),[r.text for r in responses]
    assert len({r.json()['id'] for r in responses})==1


def test_other_session_cannot_read_or_edit(guest):
    o=order(guest);other=client()
    assert other.get('/api/orders/'+o['id']).status_code==404
    data=payload(other);data['version']=1
    assert other.put('/api/orders/'+o['id'],json=data).status_code==404
    assert not other.get('/api/orders').json()['items']


def test_price_and_recipe_history_preserved(guest,manager):
    data=payload(guest);o=order(guest,data)
    p=next(p for p in manager.get('/api/admin/products').json() if p['id']==data['items'][0]['product_id'])
    original_recipe={r['ingredient_id']:Decimal(r['quantity']) for r in p['recipes']}
    p.pop('id');p['price']='99.90';p['name']='Novo nome';p['recipes'][0]['quantity']='2'
    assert manager.put('/api/admin/products/'+data['items'][0]['product_id'],json=p).status_code==200
    previous=guest.get('/api/orders/'+o['id']).json()
    assert previous['total']==o['total'] and previous['items'][0]['name']=='Classic da casa'
    with SessionLocal() as db:
        i=db.scalar(select(OrderItem).where(OrderItem.order_id==o['id']))
        assert {r['ingredient_id']:Decimal(r['quantity']) for r in i.recipe_snapshot}==original_recipe
    assert manager.delete('/api/admin/products/'+data['items'][0]['product_id']).status_code==200
    assert guest.get('/api/orders/'+o['id']).json()['items'][0]['name']=='Classic da casa'


def test_pending_failed_payment_not_revenue_and_payment_idempotency(guest,service,manager):
    o=order(guest)
    initial=manager.get('/api/dashboard').json()['received']
    for outcome in ['pending','failed']:
        r=service.post(f"/api/tabs/{o['tab_id']}/payments",json={'method':'pix','outcome':outcome},headers={'Idempotency-Key':'pay-'+outcome})
        assert r.status_code==200,r.text
        assert manager.get('/api/dashboard').json()['received']==initial
    for _ in range(2):
        repeated=service.post(f"/api/tabs/{o['tab_id']}/payments",json={'method':'pix','outcome':'paid'},headers={'Idempotency-Key':'pay-paid'})
        assert repeated.status_code==200 and repeated.json()['status']=='paid'
    assert Decimal(manager.get('/api/dashboard').json()['received'])==Decimal(initial)+Decimal(o['total'])
    with SessionLocal() as db:assert db.scalar(select(func.count(Payment.id)).where(Payment.tab_id==o['tab_id'],Payment.status=='paid'))==1


def test_ten_simultaneous_orders_stock_consistency(guest):
    data=payload(guest)
    with SessionLocal() as db:
        ingredient=db.scalar(select(Ingredient).where(Ingredient.name=='Pão brioche'));before=ingredient.reserved;ingredient_id=ingredient.id
    clients=[client() for _ in range(10)]
    def send(i):return clients[i].post('/api/orders',json=data,headers={'Idempotency-Key':'parallel-'+str(i)})
    with ThreadPoolExecutor(max_workers=10) as pool:responses=list(pool.map(send,range(10)))
    assert all(r.status_code==201 for r in responses),[r.text for r in responses]
    assert len({r.json()['id'] for r in responses})==10
    with SessionLocal() as db:
        i=db.get(Ingredient,ingredient_id);assert i.reserved==before+10 and i.balance>=i.reserved


def test_concurrent_shortage_never_negative(guest):
    data=payload(guest)
    with SessionLocal.begin() as db:
        i=db.scalar(select(Ingredient).where(Ingredient.name=='Pão brioche'));i.balance=i.reserved+3
    clients=[client() for _ in range(10)]
    with ThreadPoolExecutor(max_workers=10) as pool:
        responses=list(pool.map(lambda n:clients[n].post('/api/orders',json=data,headers={'Idempotency-Key':str(n)}),range(10)))
    assert sum(r.status_code==201 for r in responses)==3
    assert sum(r.status_code==409 for r in responses)==7
    with SessionLocal() as db:
        for i in db.scalars(select(Ingredient)):assert i.balance>=i.reserved>=0


def test_transition_permissions_versions_no_double_consumption(guest,kitchen,service):
    o=order(guest)
    assert status(service,o,'preparing').status_code==403
    assert status(kitchen,o,'ready').status_code==409
    first=status(kitchen,o,'preparing');assert first.status_code==200
    assert status(kitchen,o,'preparing').status_code==409
    o=first.json();assert status(kitchen,o,'delivered').status_code==409
    with SessionLocal() as db:
        moves=db.scalars(select(StockMove).where(StockMove.order_id==o['id'],StockMove.kind=='consume')).all()
        assert len(moves)==4


def test_csrf_profile_and_login_limit(guest,service):
    assert guest.post('/api/orders',json=payload(guest),headers={'X-CSRF-Token':'bad','Idempotency-Key':'csrf'}).status_code==403
    assert guest.get('/api/admin/employees').status_code==403
    assert service.post('/api/admin/employees',json={'name':'Teste','username':'test','password':'StrongPassword2026','role':'manager'}).status_code==403
    for _ in range(5):assert guest.post('/api/auth/login',json={'username':'gerente','password':'invalid'}).status_code==401
    assert guest.post('/api/auth/login',json={'username':'gerente','password':'TestOnlyPassword!2026'}).status_code==429


def test_stock_and_supplier_permissions(manager):
    stock=client('estoque')
    assert stock.get('/api/orders').status_code==403
    assert stock.get('/api/admin/ingredients').status_code==200
    i=stock.get('/api/admin/ingredients').json()[0]
    r=stock.post('/api/stock/'+i['id']+'/movements',json={'quantity':'5','reason':'Reposição teste'})
    assert r.status_code==200,r.text
    assert stock.post('/api/stock/'+i['id']+'/movements',json={'quantity':'-999999','reason':'Teste insuficiente'}).status_code==409


def test_external_id_unique(manager):
    data=payload(manager);data.update(external_id='app-001',provider='ifood')
    results=[manager.post('/api/integrations/delivery',json=data,headers={'Idempotency-Key':str(uuid.uuid4())}) for _ in range(2)]
    assert all(r.status_code==200 for r in results),[r.text for r in results]
    assert results[0].json()['id']==results[1].json()['id']


def test_edit_recipe_reservations_rollback(guest):
    o=order(guest);data=payload(guest,quantity=50);data['version']=o['version']
    with SessionLocal.begin() as db:
        ingredient=db.scalar(select(Ingredient).where(Ingredient.name=='Pão brioche'));ingredient.balance=ingredient.reserved+1;before=ingredient.reserved
    assert guest.put('/api/orders/'+o['id'],json=data).status_code==409
    with SessionLocal() as db:assert db.scalar(select(Ingredient).where(Ingredient.name=='Pão brioche')).reserved==before
    assert guest.get('/api/orders/'+o['id']).json()['version']==1
