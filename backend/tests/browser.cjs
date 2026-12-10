// Requires Playwright and a local Nuxt preview proxied to the mock FastAPI.
const assert = require('node:assert/strict')
const { chromium, webkit } = require(process.env.PLAYWRIGHT_NODE_MODULE || 'playwright')

const origin = process.env.LY_TEST_ORIGIN || 'http://127.0.0.1:4173'
if (!/^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(origin)) throw new Error('Use a local mock server only')
const question = 'Мне нужна CRM для двух клиник с интеграцией с 1С'

async function run(engine, width, apiMode) {
  const browser = await engine.launch()
  try {
    const page = await browser.newPage({ viewport: { width, height: 844 }, reducedMotion: 'reduce' })
    const errors = []
    let paidActions = 0
    let submitted = null
    page.on('pageerror', error => errors.push(error.message))
    page.on('request', request => {
      if (/\/api\/ai\/(chat|brief)$/.test(request.url())) paidActions += 1
    })
    await page.route('**/api/health', route => route.fulfill({ json: {
      service: 'lyaskovsky-contact', ready: apiMode
    } }))
    await page.route('**/api/contact', route => {
      submitted = route.request().postDataJSON()
      return route.fulfill({ json: { accepted: true } })
    })
    if (apiMode) {
      await page.route('**/api/ai/health', route => route.fulfill({ json: {
        enabled: true, ready: true, maxInputChars: 2500, requiresDisclosure: false
      } }))
    }
    await page.goto(origin + '/services/corporate-systems')
    const launcher = page.getByRole('button', { name: 'Открыть LYASKOVSKY AI' })
    await launcher.click()
    const dialog = page.getByRole('dialog')
    assert.match(await dialog.innerText(), /Корпоративные системы/)
    assert.equal(paidActions, 0)
    await page.keyboard.press('Escape')
    await page.waitForFunction(() => !document.querySelector('dialog').open)
    assert.equal(await launcher.evaluate(el => document.activeElement === el), true)
    await launcher.click()
    assert.equal(await dialog.getByText('AITUNNEL').count(), 0)
    assert.equal(await dialog.getByRole('button', { name: 'Оценить проект' }).count(), 0)
    const composer = dialog.getByRole('textbox', { name: 'Сообщение консультанту' })
    if (width <= 640) {
      await composer.focus()
      await page.evaluate(() => {
        Object.defineProperty(visualViewport, 'height', { configurable: true, value: 420 })
        visualViewport.dispatchEvent(new Event('resize'))
      })
      await page.waitForFunction(() => document.querySelector('.ai-chat').getBoundingClientRect().height === 420)
      await page.evaluate(() => {
        Object.defineProperty(visualViewport, 'offsetTop', { configurable: true, value: 270 })
        visualViewport.dispatchEvent(new Event('scroll'))
      })
      await page.waitForFunction(() => {
        const chat = document.querySelector('.ai-chat')
        return chat.getBoundingClientRect().top === 270
          && chat.querySelector('textarea').getBoundingClientRect().bottom <= 690
      })
      assert.equal(await page.locator('body').evaluate(el => getComputedStyle(el).position), 'fixed')
      await page.evaluate(() => {
        delete visualViewport.height
        delete visualViewport.offsetTop
        visualViewport.dispatchEvent(new Event('resize'))
      })
    }
    await composer.fill(question)
    await composer.press('Shift+Enter')
    assert.equal(paidActions, 0)
    await composer.press('Enter')
    assert.equal(await dialog.getByRole('region', { name: 'Обработка сообщения' }).count(), 0)
    await dialog.getByText('кто сейчас обрабатывает заявки?', { exact: false }).waitFor()
    assert.equal(await dialog.getByRole('button', { name: 'Техническое задание' }).count(), 0)
    assert.equal(paidActions, 1)
    const box = await dialog.boundingBox()
    assert(box.width <= width && box.height <= 844)

    const approved = 'Описание CRM для двух клиник и 1С'
    await dialog.getByRole('link', { name: 'Перейти к форме связи' }).click()
    await page.waitForURL(origin + '/#contact')
    assert.equal(submitted, null)
    assert(!page.url().includes('CRM'))
    await page.locator('#contact-message').fill(approved)
    await page.locator('#contact-name').fill('Тест')
    await page.locator('#contact-email').fill('synthetic@example.ru')
    if (apiMode) {
      const consent = page.locator('#contact-consent-checkbox')
      assert.equal(await consent.isChecked(), false)
      await page.getByRole('button', { name: 'Отправить письмо' }).click()
      assert.equal(submitted, null)
      await consent.check()
      await page.getByRole('button', { name: 'Отправить письмо' }).click()
      await page.getByText('Спасибо! Заявка принята.', { exact: false }).waitFor()
      assert.equal(submitted.message, approved)
      assert.equal(submitted.consent, true)
    } else {
      assert.equal(await page.locator('#contact-consent-checkbox').count(), 0)
      // Intercept the external protocol handoff before it can open a mail client.
      await page.route('mailto:**', route => route.abort())
      await page.getByRole('button', { name: 'Открыть черновик письма' }).click()
      await page.getByText('Проверьте черновик', { exact: false }).waitFor()
      assert.equal(submitted, null)
      assert.equal(await page.locator('#contact-message').inputValue(), approved)
    }

    await page.evaluate(() => window.scrollTo(0, 0))
    await launcher.click()
    assert.match(await dialog.innerText(), /Мне нужна CRM для двух клиник/)
    assert.equal(paidActions, 1)

    if (apiMode) {
      await composer.fill('Уточните задачу')
      await dialog.getByRole('button', { name: 'Отправить', exact: true }).click()
      await dialog.getByRole('button', { name: 'Остановить' }).click()
      await dialog.getByText('Запрос остановлен.', { exact: true }).waitFor()
      assert.equal(await composer.inputValue(), 'Уточните задачу')
      await page.route('**/api/ai/chat', route => route.fulfill({
        contentType: 'text/event-stream',
        body: 'event: delta\ndata: {"text":"<img src=x onerror=alert(1)> **Безопасный текст**"}\n\nevent: done\ndata: {"complete":true}\n\n'
      }))
      await dialog.getByRole('button', { name: 'Повторить' }).click()
      await dialog.getByText('Безопасный текст', { exact: true }).waitFor()
      assert.equal(await dialog.locator('img[src="x"]').count(), 0)
    }
    const [deleted] = await Promise.all([
      page.waitForResponse(response => response.request().method() === 'DELETE' && response.url().endsWith('/api/ai/session')),
      dialog.getByRole('button', { name: 'Новый диалог' }).click()
    ])
    assert.equal(deleted.ok(), true)
    await dialog.getByRole('heading', { name: 'Чем могу помочь?' }).waitFor()
    assert.equal(errors.length, 0, errors.join('\n'))
    console.log(engine.name(), width, apiMode ? 'API form' : 'mailto', 'passed')
  } finally {
    await browser.close()
  }
}

;(async () => {
  await run(chromium, 1440, true)
  await run(webkit, 390, false)
  await run(chromium, 1440, false)
  await run(webkit, 390, true)
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    let posts = 0
    page.on('request', request => {
      if (request.method() === 'POST') posts += 1
    })
    await page.route('**/api/ai/health', route => route.fulfill({ json: { enabled: false, ready: false } }))
    await page.route('**/api/health', route => route.fulfill({ json: { service: 'lyaskovsky-contact', ready: true } }))
    await page.goto(origin + '/#contact')
    await page.getByRole('button', { name: 'Отправить письмо', exact: true }).waitFor()
    assert.equal(await page.getByRole('button', { name: 'Открыть LYASKOVSKY AI' }).count(), 0)
    assert.equal(posts, 0)
    console.log('Disabled AI leaves contact form available and performs no paid action')
  } finally {
    await browser.close()
  }
})().catch(error => { console.error(error); process.exitCode = 1 })
