import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import fs from 'node:fs'

test('Acessibilidade WCAG A/AA: cardápio, modal, login e dashboard',async({page})=>{
  const reports:any[]=[]
  async function audit(name:string){const result=await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();reports.push({name,violations:result.violations});console.log(name,JSON.stringify(result.violations.map(v=>({id:v.id,count:v.nodes.length}))))}
  await page.goto('/');await expect(page.getByRole('button',{name:'Adicionar Classic da casa',exact:true})).toBeVisible();await audit('cardapio')
  await page.getByRole('button',{name:'Adicionar Classic da casa',exact:true}).click();await audit('modal-produto');await page.keyboard.press('Escape');await expect(page.getByRole('dialog')).toHaveCount(0)
  await page.goto('/login');await expect(page.getByRole('button',{name:'Entrar na operação'})).toBeEnabled();await audit('login')
  const env=fs.readFileSync('../backend/.env','utf8'),password=process.env.E2E_MANAGER_PASSWORD||env.match(/^BOOTSTRAP_PASSWORD=(.*)$/m)?.[1]?.trim()||''
  await page.getByLabel('Usuário',{exact:true}).fill('gerente');await page.getByLabel('Senha',{exact:true}).fill(password);await page.getByRole('button',{name:'Entrar na operação'}).click();await expect(page).toHaveURL(/\/app\/gestao$/);await expect(page.getByRole('heading',{name:/Olá,/})).toBeVisible();await audit('dashboard')
  fs.writeFileSync('../docs/accessibility.json',JSON.stringify(reports,null,2))
  expect(reports.flatMap(r=>r.violations.map((v:any)=>({id:v.id,targets:v.nodes.map((n:any)=>n.target)})))).toEqual([])
})
