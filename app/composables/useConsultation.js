const errorText = {
  sensitive_data: 'Похоже, в тексте есть контакты, реквизиты или другие чувствительные данные. Уберите их или воспользуйтесь формой связи.',
  empty_input: 'Напишите вопрос о проекте.',
  input_limit: 'Сократите сообщение перед отправкой.',
  context_limit: 'Сообщение слишком длинное для текущего диалога. Сократите его или начните новый диалог.',
  output_length: 'Ответ достиг предела длины. Попробуйте уточнить или сузить вопрос.',
  stream_interrupted: 'Ответ прервался. Можно повторить запрос или перейти к форме связи.',
  timeout: 'Ответ занял слишком много времени. Можно повторить запрос или перейти к форме связи.',
  session_expired: 'Серверная сессия завершилась. Начните новый диалог, чтобы продолжить.',
  session_full: 'Диалог достиг предела. Начните новый диалог, чтобы продолжить.',
  session_required: 'Для продолжения начните новый диалог.',
  duplicate: 'Это действие уже было принято. Повтор доступен отдельной кнопкой.',
  busy: 'Консультант сейчас занят. Повторите запрос чуть позже.',
  rate_limit: 'Запросы поступают слишком часто. Попробуйте через минуту.',
  daily_limit: 'Консультация временно недоступна. Вы можете продолжить через форму связи.',
  unverified_price: 'Для оценки стоимости опишите задачу в форме связи.',
}

export function useConsultation(service) {
  const thread = ref([])
  const draft = ref('')
  const error = ref('')
  const busy = ref('')
  const acknowledged = ref(false)
  const canRetry = ref(false)
  let token
  let controller

  async function request(path, { method = 'POST', body, signal } = {}) {
    const headers = {}
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    if (token) headers.Authorization = 'Bearer ' + token
    const response = await fetch('/api/ai/' + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal,
      cache: 'no-store', credentials: 'omit', redirect: 'error'
    })
    if (!response.ok) {
      const problem = await response.json().catch(() => ({}))
      throw new Error(problem.error || 'model_unavailable')
    }
    return response
  }

  async function run(kind, action) {
    if (busy.value) return
    const current = new AbortController()
    controller = current
    busy.value = kind
    error.value = ''
    try {
      await action(current.signal)
    } catch (problem) {
      if (controller !== current) return
      error.value = current.signal.aborted
        ? 'Запрос остановлен.'
        : errorText[problem.message] || 'Консультант временно недоступен. Можно оставить описание в форме связи.'
    } finally {
      if (controller === current) {
        controller = undefined
        busy.value = ''
      }
    }
  }

  function send(text = draft.value) {
    text = text.trim()
    if (!acknowledged.value || !text || busy.value) return
    const turn = reactive({ user: text, answer: '', complete: false })
    thread.value.push(turn)
    canRetry.value = false
    return run('chat', async signal => {
      try {
        if (!token) {
          const response = await request('session', { body: { acknowledged: true }, signal })
          const session = await response.json()
          if (signal.aborted) return
          token = session.token
        }
        if (signal.aborted) return
        const response = await request('chat', {
          body: { text, action_id: actionId(), service: service.value }, signal
        })
        await readEvents(response, (name, data) => {
          if (name === 'delta') turn.answer += data.text
          if (name === 'error') throw new Error(data.code)
          if (name === 'done') turn.complete = data.complete === true
        })
        if (!turn.complete) throw new Error('stream_interrupted')
        if (draft.value.trim() === text) draft.value = ''
      } catch (problem) {
        if (busy.value === 'reset') return
        draft.value = text
        canRetry.value = problem.message !== 'sensitive_data'
        if (!turn.answer) thread.value.pop()
        throw problem
      }
    })
  }

  async function reset() {
    controller?.abort()
    // Delete even while an upstream action is in flight.
    const active = token
    controller = undefined
    busy.value = 'reset'
    token = undefined
    try {
      if (active) {
        const response = await fetch('/api/ai/session', {
          method: 'DELETE', headers: { Authorization: 'Bearer ' + active }, credentials: 'omit',
          signal: AbortSignal.timeout(5000), cache: 'no-store', redirect: 'error'
        })
        if (!response.ok && response.status !== 404) throw new Error()
      }
    } catch {
      return false
    } finally {
      busy.value = ''
      thread.value = []
      draft.value = ''
      error.value = ''
      acknowledged.value = false
      canRetry.value = false
    }
    return true
  }

  return { thread, draft, error, busy, acknowledged, canRetry, send, reset, stop: () => controller?.abort() }
}

function actionId() {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('')
}

async function readEvents(response, consume) {
  if (!response.headers.get('content-type')?.startsWith('text/event-stream') || !response.body) {
    throw new Error('stream_interrupted')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let done = false
  try {
    while (!done) {
      const result = await reader.read()
      if (result.done) break
      buffer += decoder.decode(result.value, { stream: true })
      const events = buffer.split(/\r?\n\r?\n/)
      buffer = events.pop()
      for (const event of events) {
        const lines = event.split(/\r?\n/)
        const name = lines.find(line => line.startsWith('event:'))?.slice(6).trim()
        const data = lines.filter(line => line.startsWith('data:')).map(line => line.slice(5)).join('\n')
        if (name && data) consume(name, JSON.parse(data))
        if (name === 'done') done = true
      }
    }
    if (!done) throw new Error('stream_interrupted')
  } finally {
    await reader.cancel().catch(() => {})
    reader.releaseLock()
  }
}
