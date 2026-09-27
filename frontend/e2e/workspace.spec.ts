import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import fs from 'node:fs'
import path from 'node:path'

const password = process.env.E2E_PASSWORD || fs.readFileSync(path.resolve('../backend/.env'), 'utf8').match(/^DEMO_PASSWORD=(.*)$/m)![1].trim()
test('Design operacional: mesas, filtros da cozinha e pedido com comanda integrada', async ({ browser }) => {
  test.setTimeout(120000)
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
  const page = await context.newPage()
  const customerName = 'Revisão visual ' + Date.now()
  await page.goto('/login')
  await page.getByLabel('Usuário', { exact: true }).fill('atendimento')
  await page.getByLabel('Senha', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Entrar na operação' }).click()
  await expect(page.getByRole('heading', { name: 'Início do atendimento' })).toBeVisible()
  await expect(page.locator('.workspace-shortcuts')).toBeVisible()
  const screenshots = path.resolve('../docs/screenshots/redesign')
  fs.mkdirSync(screenshots, { recursive: true })
  const accessibility: unknown[] = []
  for (const [route, name, heading] of [
    ['/app', 'inicio', 'Início do atendimento'],
    ['/app/novo', 'novo-pedido', 'Novo pedido'],
    ['/app/mesas', 'mesas', 'Mesas e contas'],
  ]) {
    await page.goto(route)
    await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible()
    await expect(page.getByText('Carregando dados…', { exact: true })).toHaveCount(0)
    for (const [size, width, height] of [['desktop', 1440, 1000], ['tablet', 1024, 768], ['mobile', 390, 844]] as const) {
      await page.setViewportSize({ width, height })
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
      await page.screenshot({ path: path.join(screenshots, `${name}-${size}.png`), fullPage: true })
    }
    await page.setViewportSize({ width: 1440, height: 1000 })
    const result = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
    accessibility.push({ route, violations: result.violations })
    expect(result.violations).toEqual([])
  }
  await page.getByRole('button', { name: 'Filtrar mesas: Livres', exact: true }).click()
  const table = page.locator('.table-card').first()
  await expect(table).toBeVisible()
  const number = (await table.getAttribute('aria-label'))!.match(/Mesa (\d+)/)![1]
  await table.click()
  await expect(page.getByRole('complementary', { name: 'Detalhes da mesa selecionada' })).toContainText('Mesa ' + number)
  await page.getByRole('link', { name: 'Registrar pedido direto' }).click()
  await page.getByRole('button', { name: 'Adicionar Classic da casa', exact: true }).click()
  await page.getByLabel('Observações (opcional)').fill('Sem cebola — revisão de design')
  await page.getByRole('button', { name: /Adicionar ·/ }).click()
  await expect(page.getByRole('complementary', { name: 'Comanda do novo pedido' })).toContainText('Classic da casa')
  await page.getByLabel('Nome para identificação').fill(customerName)
  await expect(page.getByLabel('Mesa', { exact: true })).not.toHaveValue('')
  await page.screenshot({ path: path.join(screenshots, 'novo-pedido-comanda-desktop.png'), fullPage: true })
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: /Ver comanda ·/ }).click()
  await expect(page.getByRole('complementary', { name: 'Comanda do novo pedido' })).toBeFocused()
  await page.setViewportSize({ width: 1440, height: 1000 })
  await page.getByRole('button', { name: 'Revisar pedido', exact: true }).click()
  await page.getByRole('button', { name: 'Confirmar pedido', exact: true }).click()
  await expect(page).toHaveURL(/\/app\/pedidos/)
  await expect(page.getByRole('row').filter({ hasText: customerName })).toBeVisible()
  await context.close()

  const kitchen = await browser.newContext({ viewport: { width: 1024, height: 768 } })
  const k = await kitchen.newPage()
  await k.goto('/login')
  await k.getByLabel('Usuário', { exact: true }).fill('cozinha')
  await k.getByLabel('Senha', { exact: true }).fill(password)
  await k.getByRole('button', { name: 'Entrar na operação' }).click()
  await expect(k.getByRole('heading', { name: 'Fila da cozinha', exact: true })).toBeVisible()
  await expect(k.locator('.kitchen-card').filter({ hasText: customerName })).toBeVisible()
  await k.getByRole('button', { name: 'Ampliar texto', exact: true }).click()
  await expect(k.locator('.kitchen-workspace')).toHaveClass(/large-text/)
  await k.getByRole('button', { name: 'Texto normal', exact: true }).click()
  await k.getByRole('button', { name: /Em espera/ }).click()
  await expect(k.locator('.kitchen-lane')).toHaveCount(1)
  await k.getByRole('button', { name: /Todos/ }).click()
  await expect(k.locator('.kitchen-lane')).toHaveCount(3)
  for (const [size, width, height] of [['desktop', 1440, 1000], ['tablet', 1024, 768], ['mobile', 390, 844]] as const) {
    await k.setViewportSize({ width, height })
    expect(await k.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy()
    await k.screenshot({ path: path.join(screenshots, `cozinha-${size}.png`), fullPage: true })
  }
  const result = await new AxeBuilder({ page: k }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
  accessibility.push({ route: '/app/cozinha', violations: result.violations })
  fs.writeFileSync(path.resolve('../docs/redesign-accessibility.json'), JSON.stringify(accessibility, null, 2))
  expect(result.violations).toEqual([])
  await kitchen.close()
})
