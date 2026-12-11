// Static same-origin preview with a local seeded database.
const { chromium } = require(process.env.PLAYWRIGHT_NODE_MODULE || 'playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const path = require('node:path')
const origin = process.env.LY_TEST_ORIGIN || 'http://127.0.0.1:8473'
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin)) throw Error('Local fixtures only')
const output = path.resolve(__dirname, '../../output/playwright/cabinet')
async function login(page, role) {
  await page.goto(origin + '/cabinet/login')
  await page.getByLabel('Почта', { exact: true }).fill(role + '@demo.test')
  await page.getByLabel('Пароль', { exact: true }).fill(process.env.CABINET_DEMO_PASSWORD)
  await page.getByRole('button', { name: 'Войти', exact: true }).click()
  await page.getByRole('heading', { name: 'Обзор проекта' }).waitFor()
}
async function run() {
  await fs.mkdir(output, { recursive: true })
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    const errors = []
    page.on('pageerror', (e) => {
      errors.push(e.message)
      console.error(e.message)
    })
    page.on('request', req => {
      if (new URL(req.url()).pathname.startsWith('/api/ai/')) errors.push('Public AI request in cabinet')
    })
    page.on('console', (m) => {
      if (m.type()==='error') errors.push(m.text())
      if (m.type() === 'warning') console.warn(m.text())
    })
    await login(page, 'client')
    for (const [width, height] of [
      [1536, 1024],
      [1280, 800],
      [390, 844],
    ]) {
      await page.setViewportSize({ width, height })
      for (const [section, title] of Object.entries({
        overview: 'Обзор проекта',
        tasks: 'Задачи',
        approvals: 'Согласования',
        files: 'Файлы',
      })) {
        await page.goto(origin + '/cabinet/projects/1/' + section)
        await page.getByRole('heading', { name: title, exact: true }).waitFor()
        await page.evaluate(() => document.fonts.ready)
        await page
          .locator('img:visible')
          .evaluateAll((imgs) => Promise.all(imgs.map((img) => img.decode().catch(() => {}))))
        assert(
          await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
          'Horizontal overflow ' + section + ' ' + width,
        )
        await page.screenshot({ path: path.join(output, width + '-' + section + '.png') })
        if (section === 'overview')
          assert.match(await page.locator('main').innerText(), /34 из 50 задач/)
        if (section === 'tasks') assert.equal(await page.locator('button.cb-task-row').count(), 6)
        if (width===1536 && section==='tasks') {
          const row=page.getByRole('button',{name:/Дашборд аналитики/})
          await row.click()
          await page.getByRole('dialog').waitFor()
          await page.keyboard.press('Escape')
          await page.getByRole('dialog').waitFor({state:'detached'})
          assert(await row.evaluate(el=>el===document.activeElement),'Task drawer must return keyboard focus')
        }
        if (width === 390 && section === 'approvals') {
          await page.getByRole('button', { name: /Макеты аналитики/ }).click()
          await page.locator('textarea').waitFor()
          await page.screenshot({ path: path.join(output, '390-approval-material.png') })
          await page.goBack()
          await page.getByRole('button', { name: /Макеты аналитики/ }).waitFor()
        }
      }
    }
    await page.goto(origin + '/cabinet/projects/1/approvals?version=3')
    await page.getByText('Страница 1 из 1').waitFor()
    await page.locator('.cb-sheet img').evaluate(img => img.decode())
    assert(await page.locator('.cb-sheet img').evaluate(img=> img.naturalWidth > 0))
    const manager = await browser.newPage()
    await login(manager, 'manager')
    await manager.getByRole('button', { name: /Мои проекты/ }).click()
    await manager.getByRole('link', { name: 'Атлас' }).click()
    await manager.getByText('План формируется', { exact: true }).first().waitFor()
    assert.doesNotMatch(await manager.locator('main').innerText(), /34 из 50/)
    await manager.goBack()
    await manager.getByText('34 из 50 задач').waitFor()
    assert.deepEqual(errors, [])
    console.log('12 page/viewport combinations, mobile approval, back and project switch passed')
  } finally {
    await browser.close()
  }
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
