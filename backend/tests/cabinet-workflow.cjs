// Mutates the disposable layout-test fixture. Run explicitly after cabinet-browser.cjs.
const { chromium } = require(process.env.PLAYWRIGHT_NODE_MODULE || 'playwright')
const assert = require('node:assert/strict')
const origin = process.env.LY_TEST_ORIGIN
if (!/^http:\/\/127\.0\.0\.1:\d+$/.test(origin) || process.env.CABINET_TEST_FIXTURE !== '1') {
  throw Error('Set a local LY_TEST_ORIGIN and CABINET_TEST_FIXTURE=1 for a disposable demo database')
}
async function run() {
  const browser = await chromium.launch()
  try {
    const client = await browser.newPage({ viewport: { width: 1536, height: 1024 } })
    const manager = await browser.newPage({ viewport: { width: 1536, height: 1024 } })
    const errors = []
    for (const page of [client, manager]) page.on('pageerror', (e) => errors.push(e.message))
    async function login(page, role) {
      await page.goto(origin + '/cabinet/login')
      await page.getByLabel('Почта', { exact: true }).fill(role + '@demo.test')
      await page.getByLabel('Пароль', { exact: true }).fill(process.env.CABINET_DEMO_PASSWORD)
      await page.getByRole('button', { name: 'Войти', exact: true }).click()
      await page.getByRole('heading', { name: 'Обзор проекта' }).waitFor()
    }
    async function manage() {
      await manager.getByRole('navigation', { name: 'Разделы проекта' })
        .getByRole('link', { name: 'Управление проектом', exact: true }).click()
      await manager.getByRole('heading', { name: 'Управление проектом' }).waitFor()
    }
    await login(client, 'client')
    await login(manager, 'manager')
    await client.getByRole('link', { name: 'Задачи', exact: true }).click()
    await client.getByRole('button', { name: /Дашборд аналитики/ }).click()
    await client.getByRole('link', { name: 'Макеты аналитики v2.0' }).click()
    const png = await (
      await client.request.get(
        await client
          .locator('.cb-preview')
          .getAttribute('src')
          .then((s) => origin + s),
      )
    ).body()
    await client.getByLabel('Комментарий к макету').fill('Добавьте сравнение нескольких менеджеров.')
    await client.getByRole('button', { name: 'Нужны правки' }).click()
    await client.getByText('Комментарий передан команде').waitFor()
    await manager.getByRole('link', { name: /Согласования/ }).click()
    await manager.getByRole('button', { name: 'На доработке', exact: true }).click()
    await manager.getByText('Добавьте сравнение нескольких менеджеров.').waitFor()
    await manage()
    await manager.getByRole('button', { name: 'Материалы', exact: true }).click()
    const option = manager.getByLabel('Запись').locator('option').filter({ hasText: 'Макеты аналитики' })
    await manager.getByLabel('Запись').selectOption(await option.getAttribute('value'))
    await manager.getByLabel('Версия', { exact: true }).fill('v2.1')
    await manager.getByLabel('Что изменилось').fill('Добавлен выбор нескольких менеджеров.')
    await manager
      .getByLabel('Экспорт PDF или PNG')
      .setInputFiles({ name: 'dashboard.png', mimeType: 'image/png', buffer: png })
    await manager.getByLabel('Запросить решение').selectOption({ label: 'Алексей Орлов' })
    await manager.getByLabel('Срок', { exact: true }).fill('2026-12-16')
    await manager.getByRole('button', { name: 'Опубликовать' }).click()
    await manager.getByText('Изменения сохранены').waitFor()
    await client.reload()
    await client.getByRole('button', { name: 'Открыть v2.1' }).click()
    await client.getByRole('button', { name: 'Согласовать', exact: true }).click()
    await client.getByRole('button', { name: 'Подтвердить' }).click()
    await client.getByText('Версия согласована').waitFor()
    await client.getByRole('link', { name: 'Обзор', exact: true }).click()
    await client.getByText('34 из 50 задач').waitFor()
    await manager.locator('.cb-tabs').getByRole('button', { name: 'Задачи', exact: true }).click()
    await manager.getByLabel('Запись').selectOption({ label: 'Дашборд аналитики' })
    await manager.getByLabel('Статус', { exact: true }).selectOption('done')
    await manager.getByRole('button', { name: 'Сохранить', exact: true }).click()
    await manager.getByText('Изменения сохранены').waitFor()
    await client.reload()
    await client.getByText('35 из 50 задач').waitFor()
    await client.getByRole('button', { name: /Алексей Орлов/ }).click()
    await client.getByRole('button', { name: 'Выйти' }).click()
    await login(client, 'client')
    await client.getByText('35 из 50 задач').waitFor()
    const [report] = await Promise.all([
      client.waitForEvent('download'),
      client.getByRole('link', { name: 'Скачать отчёт' }).click(),
    ])
    assert.equal(report.suggestedFilename(), 'project-report.pdf')
    assert.equal(await report.failure(), null)
    await client.getByRole('link', { name: 'Задачи', exact: true }).click()
    await client.getByText('19 из 24 задач').waitFor()
    assert.match(await client.locator('.cb-stage-progress').innerText(), /79%/)
    await client.getByRole('button', { name: /Интеграция с 1С/ }).click()
    await client.getByRole('button', { name: 'Задать вопрос менеджеру' }).click()
    await client.getByLabel('Сообщение', { exact: true }).fill('Подтвердите срок проверки интеграции.')
    await client.getByRole('button', { name: 'Отправить', exact: true }).click()
    await client.getByText('Подтвердите срок проверки интеграции.', { exact: true }).waitFor()
    await manager.setViewportSize({width:390,height:844})
    await manager.getByRole('button', { name: 'Меню', exact: true }).click()
    await manager.getByRole('link', { name: 'Сообщения', exact: true }).click()
    await manager.getByRole('link', { name: /Алексей Орлов.*Nexus CRM/ }).click()
    await manager.locator('.cb-bubble:not(.mine)').getByText('Подтвердите срок проверки интеграции.', { exact: true }).waitFor()
    const composer = manager.getByLabel('Сообщение', { exact: true })
    await composer.fill('Проверяем интеграцию')
    await composer.press('Shift+Enter')
    await composer.press('End')
    await composer.pressSequentially('12')
    assert.match(await composer.inputValue(), /\n12$/)
    await composer.fill('Проверяем интеграцию 12 декабря.')
    await composer.press('Enter')
    await manager.locator('.cb-bubble.mine').getByText('Проверяем интеграцию 12 декабря.', { exact: true }).waitFor()
    await client.locator('.cb-bubble:not(.mine)').getByText('Проверяем интеграцию 12 декабря.', { exact: true }).waitFor({timeout:12000})
    const sendButton = await manager.getByRole('button',{name:'Отправить',exact:true}).boundingBox()
    assert(sendButton.y+sendButton.height<=844 && sendButton.x+sendButton.width<=390)
    const admin = await browser.newPage()
    await login(admin, 'admin')
    await admin.getByRole('navigation', { name: 'Разделы проекта' })
      .getByRole('link', { name: 'Управление проектом', exact: true }).click()
    await admin.getByRole('button', { name: 'Проекты', exact: true }).click()
    await admin.getByLabel('Название', { exact: true }).fill('Новый тестовый проект')
    await admin.getByRole('button', { name: 'Сохранить', exact: true }).click()
    await admin.locator('.cb-project').getByText('Новый тестовый проект').waitFor()
    await admin.getByRole('button', { name: 'Доступ', exact: true }).click()
    await admin.getByLabel('Имя', { exact: true }).fill('Ольга Смирнова')
    await admin.getByLabel('Почта', { exact: true }).fill('viewer@demo.test')
    await admin.getByLabel('Права').selectOption('viewer')
    await admin.getByRole('button', { name: 'Сохранить', exact: true }).click()
    await admin.getByText('Изменения сохранены').waitFor()
    assert.deepEqual(errors, [])
    console.log(
      'Two browser sessions passed revision, publication, approval, task completion, re-login and linked conversation',
    )
  } finally {
    await browser.close()
  }
}
run().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
