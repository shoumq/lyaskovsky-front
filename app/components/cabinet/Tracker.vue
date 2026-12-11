<script setup>
const { api, data, me, save } = useCabinet()
const info = ref(null)
const queue = ref('')
const stage = ref(null)
const busy = ref(false)
const error = ref('')
const notice = ref('')
const controller = new AbortController()
let timer

async function load(initial = false) {
  try {
    info.value = await cabinetApi(api + '/tracker', { signal: controller.signal })
    if (initial) {
      queue.value = info.value.binding?.queue || ''
      stage.value = info.value.binding?.stage || data.value.stages[0]?.id || null
    }
  } catch (e) {
    if (!controller.signal.aborted && initial) error.value = cabinetError(e)
  }
}
async function submit(path, body) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    await save(path, body)
    await load()
    notice.value = path.endsWith('/sync') ? 'Запрос на синхронизацию принят.' : 'Настройки сохранены.'
  } catch (e) {
    error.value = cabinetError(e)
  } finally {
    busy.value = false
  }
}
onMounted(() => {
  load(true)
  timer = setInterval(() => { if (!document.hidden) load() }, 5000)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  controller.abort()
})
const lastSync = computed(() => info.value?.binding?.last_success
  ? new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeStyle: 'short',
    timeZone: data.value.project.timezone }).format(info.value.binding.last_success * 1000)
  : '')
</script>
<template>
  <section class="cb-panel cb-editor cb-stack" aria-label="Яндекс Трекер">
    <p v-if="!info && !error" role="status">Загружаем настройки…</p>
    <template v-if="info">
      <p v-if="!info.configured">Доступ к API Трекера ещё не настроен на сервере.</p>
      <form v-if="me.admin" @submit.prevent="submit('/tracker', { queue: queue.trim().toUpperCase(), stage })">
        <p>Выберите очередь, задачи которой можно показывать участникам этого проекта.</p>
        <label>Ключ очереди<input v-model="queue" maxlength="32" placeholder="Например, CRM" required /></label>
        <label>Этап для новых задач
          <select v-model="stage" required>
            <option :value="null" disabled>Выберите этап</option>
            <option v-for="item in data.stages" :key="item.id" :value="item.id">{{ item.name }}</option>
          </select>
        </label>
        <button class="cb-primary" :disabled="busy || !stage">Сохранить привязку</button>
      </form>
      <div v-if="info.binding" class="cb-stack">
        <p>Очередь {{ info.binding.queue }}</p>
        <p v-if="lastSync">Последняя успешная синхронизация · {{ lastSync }}</p>
        <p v-if="info.configured && info.binding.requested">Синхронизация запланирована.</p>
        <p v-if="info.binding.error" role="alert">{{ info.binding.error }}</p>
        <button :disabled="busy || !info.configured || Boolean(info.binding.requested)"
          @click="submit('/tracker/sync', {})">Синхронизировать сейчас</button>
      </div>
      <p v-else-if="!me.admin">Попросите администратора привязать очередь к этому проекту.</p>
    </template>
    <p v-if="notice" role="status">{{ notice }}</p>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
</template>
