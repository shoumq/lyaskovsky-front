<script setup>
import { ArrowUp, MessageCircle, Link2 } from 'lucide-vue-next'
const props = defineProps({ customer: Number, embedded: Boolean })
const modalComponent = resolveComponent('CabinetModal')
const { data, me, base, api, modal, taskContext, save, filters, query, refresh } = useCabinet()
const body = ref('')
const busy = ref(false)
const error = ref('')
const disconnected = ref(false)
const messages = ref([])
const log = ref(null)
const input = ref(null)
const nearEnd = ref(true)
const canWrite = computed(() => props.embedded || data.value.project.role === 'client')
const context = computed(() => props.embedded ? null : taskContext.value)
const zone = data.value.project.timezone
const date = new Intl.DateTimeFormat('ru-RU', { day:'numeric', month:'long', year:'numeric', timeZone:zone })
const time = new Intl.DateTimeFormat('ru-RU', {hour:'2-digit', minute:'2-digit', timeZone:zone})
const taskName = id => data.value.tasks.find(t => t.id === id)?.title || 'Задача'
const controller = new AbortController()
let timer, polling = false, previousAttempt

function toEnd() {
  if (log.value) log.value.scrollTop = log.value.scrollHeight
}
function merge(batch) {
  const last = messages.value.at(-1)?.id || 0
  const fresh = batch.filter(m => m.id > last)
  if (!fresh.length) return
  const follow = nearEnd.value || fresh.some(m => m.sender_id === me.value.id)
  messages.value.push(...fresh)
  if (follow) nextTick(toEnd)
}
watch(() => data.value.messages, batch => { if (!props.embedded) merge(batch) }, {immediate:true})
async function poll() {
  if (document.hidden || polling) return
  polling = true
  try {
    const batch = await cabinetApi(api+'/messages', {
      query:{ after:messages.value.at(-1)?.id || 0, customer:props.customer }, signal:controller.signal
    })
    merge(batch)
    disconnected.value = false
  } catch (e) {
    if (!controller.signal.aborted) {
      disconnected.value = true
      if ([401,403,404].includes(e.status)) await refresh()
    }
  } finally { polling = false }
}
onMounted(() => {
  toEnd()
  poll()
  timer = setInterval(poll, 3000)
  document.addEventListener('visibilitychange', poll)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  controller.abort()
  document.removeEventListener('visibilitychange', poll)
})
async function send() {
  const text = body.value.trim()
  if (!canWrite.value || busy.value || !text) return
  busy.value = true
  error.value = ''
  if (previousAttempt?.body !== text) previousAttempt = { body:text, nonce:crypto.randomUUID(), task:context.value?.id, customer:props.customer }
  try {
    await save('/messages', previousAttempt)
    previousAttempt = null
    body.value = ''
    await poll()
    nextTick(toEnd)
  } catch(e) { error.value = cabinetError(e) }
  finally { busy.value = false; nextTick(() => input.value?.focus()) }
}
function enter(event) {
  if (event.shiftKey || event.isComposing || event.keyCode === 229) return
  event.preventDefault()
  send()
}
function close() {
  modal.value = ''
  if (query.value.chat) filters({chat:null})
}
</script>
<template>
  <component :is="embedded ? 'div' : modalComponent"
    v-bind="embedded ? { class: 'cb-chat-inline' } : { title: 'Чат проекта', class: 'cb-chat', drawer: true }"
    @close="close">
    <template v-if="!embedded" #heading="{titleId}">
      <div class="cb-chat-heading"><span class="cb-chat-mark"><MessageCircle/></span>
        <div><h2 :id="titleId">Чат проекта</h2><small>{{ data.project.name }}</small></div>
      </div>
    </template>
    <div ref="log" class="cb-chat-log" role="log" aria-label="Переписка проекта" aria-live="polite" tabindex="0"
      @scroll="nearEnd = log.scrollHeight - log.clientHeight - log.scrollTop < 70">
      <div v-if="!messages.length" class="cb-chat-empty"><MessageCircle/><strong>Пока нет сообщений</strong><span v-if="canWrite">Здесь можно обсудить проект с командой.</span></div>
      <template v-for="(m,i) in messages" :key="m.id">
        <div v-if="!i || date.format(new Date(m.stamp)) !== date.format(new Date(messages[i-1].stamp))" class="cb-chat-date">{{ date.format(new Date(m.stamp)) }}</div>
        <article class="cb-bubble" :class="{mine:m.sender_id === me.id}">
          <strong>{{ m.sender_id === me.id ? 'Вы' : m.name }}</strong>
          <NuxtLink v-if="m.task" :to="{path:base+'tasks',query:{task:m.task}}" @click="modal=''"><Link2/>{{ taskName(m.task) }}</NuxtLink>
          <p>{{ m.body }}</p><time :datetime="m.stamp">{{ time.format(new Date(m.stamp)) }}</time>
        </article>
      </template>
    </div>
    <div class="cb-chat-foot">
      <p v-if="disconnected" role="status">Обновляем связь с чатом…</p>
      <form v-if="canWrite" @submit.prevent="send">
        <small v-if="context" class="cb-chat-topic"><Link2/>{{ context.title }}</small>
        <div class="cb-chat-entry">
          <textarea ref="input" v-model="body" aria-label="Сообщение" placeholder="Напишите сообщение…" rows="1" maxlength="5000" :readonly="busy" @keydown.enter="enter"/>
          <button type="submit" class="cb-primary" aria-label="Отправить" title="Отправить" :disabled="busy || !body.trim()"><ArrowUp/></button>
        </div>
        <p v-if="error" role="alert">{{ error }} <button type="submit" :disabled="busy">Повторить отправку</button></p>
      </form>
      <small v-else>Чат доступен для чтения</small>
    </div>
  </component>
</template>
