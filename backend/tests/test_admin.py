from conftest import client


def test_full_crud_categories_ingredients_suppliers_employees(manager):
    category=manager.post('/api/admin/categories',json={'name':'Categoria de teste'});assert category.status_code==200,category.text
    cid=category.json()['id']
    assert manager.put('/api/admin/categories/'+cid,json={'name':'Categoria alterada'}).status_code==200
    ingredient=manager.post('/api/admin/ingredients',json={'name':'Insumo de teste','unit':'g','minimum':'20'});assert ingredient.status_code==200,ingredient.text
    iid=ingredient.json()['id']
    assert manager.put('/api/admin/ingredients/'+iid,json={'name':'Insumo alterado','unit':'g','minimum':'30'}).status_code==200
    assert manager.put('/api/admin/ingredients/'+iid,json={'name':'Insumo alterado','unit':'ml','minimum':'30'}).status_code==409
    data={'name':'Fornecedor de teste','cnpj':'11111111111111','phone':'62999999999','email':'fornecedor@example.test','ingredient_ids':[iid]}
    supplier=manager.post('/api/admin/suppliers',json=data);assert supplier.status_code==200,supplier.text
    sid=supplier.json()['id'];assert supplier.json()['ingredient_ids']==[iid]
    data['name']='Fornecedor alterado';assert manager.put('/api/admin/suppliers/'+sid,json=data).status_code==200
    employee={'name':'Funcionário teste','username':'func.test','role':'service','password':'PasswordForTest2026','phone':'62999999999','email':'func@example.test'}
    e=manager.post('/api/admin/employees',json=employee);assert e.status_code==200,e.text
    eid=e.json()['id'];assert 'password_hash' not in e.json() and 'password' not in e.json()
    employee['name']='Funcionário alterado';employee.pop('password')
    assert manager.put('/api/admin/employees/'+eid,json=employee).status_code==200
    c=client();r=c.post('/api/auth/login',json={'username':'func.test','password':'PasswordForTest2026'});assert r.status_code==200
    c.headers['X-CSRF-Token']=r.json()['csrf']
    for resource,rid in [('categories',cid),('ingredients',iid),('suppliers',sid),('employees',eid)]:
        assert manager.delete('/api/admin/'+resource+'/'+rid).status_code==200
        assert next(r for r in manager.get('/api/admin/'+resource).json() if r['id']==rid)['active']==False
    assert c.get('/api/orders').status_code==401


def test_reservation_and_paid_tab_rules(guest,manager,service):
    from test_workflow import order,payload
    o=order(guest,payload(guest,mode='table'))
    pay=service.post('/api/tabs/'+o['tab_id']+'/payments',json={'method':'cash','outcome':'paid'},headers={'Idempotency-Key':'integral'})
    assert pay.status_code==200
    data=payload(guest,mode='table');data['version']=o['version']
    assert guest.put('/api/orders/'+o['id'],json=data).status_code==409
    assert manager.post('/api/orders/'+o['id']+'/status',json={'status':'cancelled','version':o['version'],'reason':'Cancelamento após pagamento'}).status_code==409
    assert guest.post('/api/orders',json=payload(guest,mode='table'),headers={'Idempotency-Key':'after-paid'}).status_code==409
    assert service.post('/api/tabs/'+o['tab_id']+'/close',json={}).status_code==409


def test_cookie_and_public_menu_privacy(guest):
    other=client();r=other.post('/api/auth/logout',json={})
    assert r.status_code==200
    fresh=other.post('/api/session/guest',json={})
    cookie=fresh.headers['set-cookie']
    assert 'HttpOnly' in cookie and 'SameSite=lax' in cookie
    menu=guest.get('/api/menu').json()
    assert all('recipes' not in p and 'balance' not in p for p in menu['products'])
    assert guest.get('/api/orders').headers['cache-control']=='no-store'
