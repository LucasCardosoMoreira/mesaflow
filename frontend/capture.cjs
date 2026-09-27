// Capture the explicitly seeded local demo without changing business data.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{
  const env=fs.readFileSync('../backend/.env','utf8'),password=env.match(/^BOOTSTRAP_PASSWORD=(.*)$/m)[1].trim(),demo=env.match(/^DEMO_PASSWORD=(.*)$/m)[1].trim(),shots=path.resolve('../docs/screenshots');const browser=await chromium.launch({channel:'chrome'});
  const page=await browser.newPage({viewport:{width:1440,height:1000}});
  await page.goto('http://localhost:5173/');await page.getByRole('button',{name:'Adicionar Classic da casa',exact:true}).waitFor();await page.screenshot({path:path.join(shots,'cardapio-desktop.png'),fullPage:true,animations:'disabled'});
  await page.setViewportSize({width:390,height:844});await page.screenshot({path:path.join(shots,'cliente-mobile.png'),fullPage:true,animations:'disabled'});
  async function login(p,user,pass){await p.goto('http://localhost:5173/login');await p.getByRole('button',{name:'Entrar na operação'}).waitFor();await p.getByLabel('Usuário',{exact:true}).fill(user);await p.getByLabel('Senha',{exact:true}).fill(pass);await p.getByRole('button',{name:'Entrar na operação'}).click();await p.waitForURL('**/app**');await p.getByRole('button',{name:'Fechar aviso'}).click();}
  await login(page,'gerente',password);await page.locator('.stat-card').first().waitFor();
  for(const [name,width,height] of [['desktop',1440,1000],['tablet',1024,768],['mobile',390,844]]){await page.setViewportSize({width,height});await page.screenshot({path:path.join(shots,'dashboard-'+name+'.png'),fullPage:true,animations:'disabled'})}
  const kitchen=await browser.newPage({viewport:{width:1024,height:768}});await login(kitchen,'cozinha',demo);await kitchen.locator('.kitchen-card').first().waitFor();await kitchen.screenshot({path:path.join(shots,'cozinha-tablet.png'),fullPage:false,animations:'disabled'});
  console.log('Capturas do seed limpo salvas.');await browser.close()
})().catch(e=>{console.error(e.message);process.exit(1)})
