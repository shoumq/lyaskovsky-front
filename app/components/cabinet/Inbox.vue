<script setup>
import { MessageCircle, ChevronRight } from 'lucide-vue-next'
const { base, pid, query } = useCabinet()
const conversations = ref([])
const loading = ref(true)
const error = ref('')
const controller = new AbortController()
let timer, pending = false
const selected = computed(() => conversations.value.find(thread =>
  String(thread.project_id) === pid && String(thread.customer) === query.value.customer
))
async function load() {
  if (pending || document.hidden) return
  pending = true
  try {
    conversations.value = await cabinetApi('/inbox', { signal: controller.signal })
    error.value = ''
  } catch (e) {
    if (!controller.signal.aborted) error.value = cabinetError(e)
  } finally {
    pending = false
    loading.value = false
  }
}
onMounted(() => {
  load()
  timer = setInterval(load, 5000)
  document.addEventListener('visibilitychange', load)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  controller.abort()
  document.removeEventListener('visibilitychange', load)
})
</script>

<template>
  <div class="cb-heading"><h1>Сообщения</h1></div>
  <p v-if="error" role="alert">{{ error }} <button @click="load">Повторить</button></p>
  <p v-if="loading" role="status">Загружаем диалоги…</p>
  <div v-else class="cb-inbox" :class="{ 'has-thread': selected }">
    <nav class="cb-panel cb-inbox-list" aria-label="Диалоги с заказчиками">
      <p v-if="!conversations.length" class="cb-inbox-empty">В доступных проектах пока нет заказчиков.</p>
      <NuxtLink v-for="thread in conversations" :key="thread.project_id + ':' + thread.customer"
        :to="{ path: '/cabinet/projects/' + thread.project_id + '/messages', query: { customer: thread.customer } }"
        :aria-current="selected === thread ? 'true' : undefined">
        <span class="cb-avatar" aria-hidden="true">{{ initials(thread.name) }}</span>
        <span class="cb-inbox-label">
          <strong>{{ thread.name }}</strong>
          <small>{{ thread.project }}</small>
          <span v-if="thread.preview">{{ thread.preview }}</span>
        </span>
        <ChevronRight aria-hidden="true" />
      </NuxtLink>
    </nav>
    <section v-if="selected" class="cb-panel cb-inbox-thread" :aria-label="'Диалог с ' + selected.name">
      <header>
        <NuxtLink class="cb-link cb-mobile" :to="base + 'messages'">Все диалоги</NuxtLink>
        <div><h2>{{ selected.name }}</h2><small>{{ selected.project }}</small></div>
      </header>
      <CabinetChat :key="selected.customer" :customer="selected.customer" embedded />
    </section>
    <div v-else-if="conversations.length" class="cb-panel cb-inbox-empty cb-inbox-placeholder">
      <MessageCircle aria-hidden="true" />
      <p>{{ query.customer ? 'Диалог недоступен. Выберите другой из списка.' : 'Выберите диалог с заказчиком' }}</p>
    </div>
  </div>
</template>
