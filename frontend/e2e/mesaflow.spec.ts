import { test, expect, type BrowserContext, type Page } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

const base=process.env.E2E_URL||'http://localhost:5173'
const env=fs.readFileSync(path.resolve('../backend/.env'),'utf8')
const password=process.env.E2E_PASSWORD||env.match(/^DEMO_PASSWORD=(.*)$/m)?.[1]?.trim()||''
const managerPassword=process.env.E2E_MANAGER_PASSWORD||env.match(/^BOOTSTRAP_PASSWORD=(.*)$/m)?.[1]?.trim()||password
const shots=path.resolve('../docs/screenshots')
fs.mkdirSync(shots,{recursive:true})

async function login(page:Page,user:string) {
  await page.goto('/login')
  await expect(page.getByRole('button',{name:'Entrar na operação'})).toBeEnabled()
  await page.getByLabel('Usuário',{exact:true}).fill(user)
  await page.getByLabel('Senha',{exact:true}).fill(user==='gerente'?managerPassword:password)
  await page.getByRole('button',{name:'Entrar na operação'}).click()
  await expect(page).toHaveURL(/\/app/)
}
async function session(context:BrowserContext,user?:string) {
  let r=await context.request.post(base+'/api/session/guest',{data:{}});let s=await r.json()
  if(user){r=await context.request.post(base+'/api/auth/login',{data:{username:user,password:user==='gerente'?managerPassword:password},headers:{'X-CSRF-Token':s.csrf}});expect(r.ok()).toBeTruthy();s=await r.json()}
  return s
}
async function create(context:BrowserContext,csrf:string,name:string,mode='pickup',table?:string) {
  const menu=await (await context.request.get(base+'/api/menu')).json()
  const p=menu.products.find((p:any)=>p.name==='Classic da casa')
  const r=await context.request.post(base+'/api/orders',{headers:{'X-CSRF-Token':csrf,'Idempotency-Key':crypto.randomUUID()},data:{name,mode,table_id:table||null,payment_method:'pix',items:[{product_id:p.id,quantity:1,notes:'Sem cebola'}]}})
  expect(r.ok()).toBeTruthy();return r.json()
}

test('Cardápio, carrinho, edição, cozinha, entrega e pagamento por interfaces reais',async({browser})=>{
  const customer=await browser.newContext({viewport:{width:390,height:844}}),kitchen=await browser.newContext({viewport:{width:1024,height:768}}),service=await browser.newContext({viewport:{width:1440,height:1000}})
  const c=await customer.newPage(),k=await kitchen.newPage(),s=await service.newPage()
  const customerName='Apresentação '+Date.now();const errors:string[]=[];c.on('pageerror',e=>errors.push(e.message))
  await c.goto('/')
  await expect(c.getByRole('button',{name:'Adicionar Classic da casa',exact:true})).toBeVisible()
  await c.screenshot({path:path.join(shots,'cliente-mobile.png'),fullPage:true})
  await c.getByRole('button',{name:'Adicionar Classic da casa',exact:true}).click()
  await c.getByLabel('Observações (opcional)').fill('Sem cebola')
  await c.getByRole('button',{name:/Adicionar ·/}).click()
  await c.goto('/carrinho')
  await c.getByLabel('Nome para identificação').fill(customerName)
  await c.getByRole('button',{name:'Revisar pedido'}).click()
  await c.getByRole('button',{name:'Confirmar pedido',exact:true}).click()
  await expect(c).toHaveURL(/\/pedidos/)
  await expect(c.getByText(customerName)).toBeVisible()
  const number=await c.locator('.order-header h3').first().innerText()
  await c.getByRole('button',{name:'Alterar itens'}).click()
  await c.getByRole('button',{name:'Aumentar Classic da casa'}).click()
  await c.getByRole('button',{name:'Revisar pedido'}).click()
  await c.getByRole('button',{name:'Confirmar alteração',exact:true}).click()
  await expect(c).toHaveURL(/\/pedidos/)
  await expect(c.locator('.order-items').getByText('2×')).toBeVisible()
  await login(k,'cozinha')
  const card=k.locator('.kitchen-card').filter({hasText:number})
  await expect(card).toBeVisible()
  await card.getByRole('button',{name:'Iniciar preparo'}).click()
  await k.getByRole('button',{name:'Confirmar etapa'}).click()
  await expect(c.locator('.order-header .badge')).toHaveText(/Em preparo/)
  await expect(c.getByRole('button',{name:'Alterar itens'})).toHaveCount(0)
  await card.getByRole('button',{name:'Marcar como pronto'}).click()
  await k.getByRole('button',{name:'Confirmar etapa'}).click()
  await expect(c.locator('.order-header .badge')).toHaveText(/Pronto/)
  await k.screenshot({path:path.join(shots,'cozinha-tablet.png'),fullPage:true})
  await login(s,'atendimento');await s.goto('/app/pedidos')
  const row=s.getByRole('row').filter({hasText:customerName})
  s.once('dialog',d=>d.accept());await row.getByRole('button',{name:'Entregar',exact:true}).click()
  await expect(c.locator('.order-header .badge')).toHaveText(/Entregue/)
  await s.goto('/app/caixa')
  const cash=s.locator('.cash-card').filter({hasText:customerName})
  await cash.getByRole('button',{name:'Conferir e receber'}).click()
  await s.getByRole('button',{name:'Confirmar recebimento integral'}).click()
  await expect(c.locator('.total-row .badge')).toHaveText(/Pago/)
  expect(errors).toEqual([])
  await customer.close();await kitchen.close();await service.close()
})

test('Responsividade, cadastro com ficha técnica, dashboard e acesso de almoxarife',async({browser})=>{
  const ctx=await browser.newContext(),p=await ctx.newPage()
  await login(p,'gerente')
  await expect(p.getByRole('heading',{name:/Olá,/})).toBeVisible()
  for(const [name,width,height] of [['desktop',1440,1000],['tablet',1024,768],['mobile',390,844]] as const){
    await p.setViewportSize({width,height});await p.screenshot({path:path.join(shots,'dashboard-'+name+'.png'),fullPage:true,animations:'disabled'})
    expect(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy()
  }
  await p.setViewportSize({width:1440,height:1000});await p.goto('/app/products')
  await p.getByRole('button',{name:'Cadastrar produto'}).click()
  await p.getByLabel('Nome',{exact:true}).fill('Burger acadêmico '+Date.now())
  await p.getByLabel('Categoria',{exact:true}).selectOption({label:'Hambúrgueres'})
  await p.getByLabel('Preço (R$)').fill('27.50')
  await p.getByRole('button',{name:'Adicionar insumo'}).click()
  await p.getByLabel('Matéria-prima',{exact:true}).selectOption({label:'Pão brioche (un)'})
  await p.getByRole('button',{name:'Salvar registro'}).click()
  await expect(p.getByRole('dialog')).toHaveCount(0)
  await expect(p.getByText(/Burger acadêmico/).first()).toBeVisible()
  for(const route of ['categories','suppliers','employees','ingredients','mesas','auditoria','integracoes']){
    await p.goto('/app/'+route);await expect(p.locator('h1')).toBeVisible();await expect(p.locator('.error')).toHaveCount(0)
    expect(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBeTruthy()
  }
  await p.goto('/app/integracoes');await p.getByLabel('Identificador externo').fill('e2e-'+Date.now());await p.getByLabel('Produto',{exact:true}).selectOption({label:'Classic da casa'});await p.getByRole('button',{name:'Simular recebimento'}).click();await expect(p.getByRole('status')).toContainText('recebido')
  await ctx.close()
  const stock=await browser.newContext(),sp=await stock.newPage();await login(sp,'estoque');await expect(sp.getByRole('heading',{name:'Estoque e insumos'})).toBeVisible();await expect(sp.getByRole('link',{name:'Funcionários',exact:true})).toHaveCount(0);await stock.close()
})

test('Latência de atualização medida entre dois dispositivos ativos — cinco amostras',async({browser})=>{
  const customer=await browser.newContext(),kitchen=await browser.newContext()
  const cs=await session(customer),ks=await session(kitchen,'cozinha'),p=await customer.newPage()
  const samples:number[]=[]
  for(let n=0;n<5;n++){
    const o=await create(customer,cs.csrf,'Latência '+n)
    await p.goto('/pedidos');const card=p.locator('.order-card').filter({hasText:'#'+o.number});await expect(card.locator('.order-header .badge')).toHaveText(/Em espera/)
    const start=Date.now()
    const r=await kitchen.request.post(base+'/api/orders/'+o.id+'/status',{headers:{'X-CSRF-Token':ks.csrf},data:{status:'preparing',version:o.version,reason:'Medição entre dispositivos'}})
    expect(r.ok()).toBeTruthy()
    await expect(card.locator('.order-header .badge')).toHaveText(/Em preparo/,{timeout:7000})
    samples.push(Date.now()-start)
  }
  fs.writeFileSync(path.resolve('../docs/latency-local.json'),JSON.stringify({environment:'PostgreSQL local; FastAPI local; Chrome; dois contextos ativos',measured_at:new Date().toISOString(),samples_ms:samples,max_ms:Math.max(...samples),target_ms:3000},null,2))
  expect(Math.max(...samples)).toBeLessThanOrEqual(3000)
  await customer.close();await kitchen.close()
})

test('PWA de produção: shell e cardápio offline, rascunho local, sem confirmar pedido',async({browser})=>{
  test.skip(!process.env.E2E_PWA_URL,'PWA requires built preview server; use E2E_PWA_URL.')
  const ctx=await browser.newContext({baseURL:process.env.E2E_PWA_URL}),p=await ctx.newPage()
  // Cookies are scoped to hostname, not port: establish a real visitor session first.
  await session(ctx)
  await p.goto(process.env.E2E_PWA_URL!)
  await expect(p.getByRole('button',{name:'Adicionar Classic da casa',exact:true})).toBeVisible()
  await p.evaluate(()=>navigator.serviceWorker.ready.then(()=>true))
  await p.reload();await expect(p.getByRole('button',{name:'Adicionar Classic da casa',exact:true})).toBeVisible()
  await expect.poll(()=>p.evaluate(async()=>{const names=await caches.keys();return (await Promise.all(names.map(async n=>(await (await caches.open(n)).keys()).map(r=>new URL(r.url).pathname)))).flat()})).toContain('/api/menu')
  await ctx.setOffline(true);await p.reload()
  await expect(p.getByText(/Offline: cardápio/)).toBeVisible()
  await expect(p.getByRole('button',{name:'Adicionar Classic da casa',exact:true})).toBeVisible()
  await p.getByRole('button',{name:'Adicionar Classic da casa',exact:true}).click();await p.getByRole('button',{name:/Adicionar ·/}).click()
  await p.getByRole('link',{name:/Carrinho/}).first().click()
  await expect(p.getByRole('button',{name:'Revisar pedido'})).toBeDisabled()
  const cached=await p.evaluate(async()=>{const names=await caches.keys();return(await Promise.all(names.map(async n=>(await(await caches.open(n)).keys()).map(r=>new URL(r.url).pathname)))).flat()})
  expect(cached.filter(v=>v.startsWith('/api/')&&v!=='/api/menu')).toEqual([])
  await p.screenshot({path:path.join(shots,'pwa-offline.png'),fullPage:true})
  await ctx.close()
})
