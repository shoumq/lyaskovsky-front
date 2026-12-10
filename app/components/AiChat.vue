<script setup>
import services from '~/data/services.json'
import { useConsultation } from '~/composables/useConsultation'

const props = defineProps({
  opened: Boolean,
  maxInput: { type: Number, required: true },
  requiresDisclosure: { type: Boolean, default: true }
})
const emit = defineEmits(['close'])
const dialog = useTemplateRef('dialog')
const flow = useTemplateRef('flow')
const closeButton = useTemplateRef('closeButton')
const composer = useTemplateRef('composer')
const disclosureNotice = useTemplateRef('disclosureNotice')
const route = useRoute()
const service = computed(() => typeof route.params.slug === 'string' && Object.hasOwn(services, route.params.slug)
  ? route.params.slug : null)
const { thread, draft, error, busy, acknowledged, canRetry, send,
  reset, stop } = useConsultation(service)
const { openContact } = useProjectDraft()
const nearEnd = ref(true)
const status = ref('')
const resetting = ref(false)
const showDisclosure = ref(false)

function syncDialog() {
  if (props.opened && !dialog.value.open) {
    dialog.value.showModal()
    closeButton.value?.focus()
  } else if (!props.opened && dialog.value.open) dialog.value.close()
}
function sizeToViewport() {
  const height = window.visualViewport?.height
  if (height) dialog.value?.style.setProperty('--ai-viewport-height', height + 'px')
}
onMounted(() => {
  syncDialog()
  sizeToViewport()
  window.visualViewport?.addEventListener('resize', sizeToViewport)
})
onUnmounted(() => window.visualViewport?.removeEventListener('resize', sizeToViewport))
watch(() => props.opened, syncDialog)

function measure() {
  const el = flow.value
  nearEnd.value = el.scrollHeight - el.scrollTop - el.clientHeight < 60
}

function scrollEnd() {
  if (flow.value) flow.value.scrollTop = flow.value.scrollHeight
  nearEnd.value = true
}

watch(() => thread.value.at(-1)?.answer, async () => {
  if (!nearEnd.value) return
  await nextTick()
  if (nearEnd.value) scrollEnd()
})

watch(draft, async () => {
  await nextTick()
  const input = composer.value
  if (!input) return
  input.style.height = 'auto'
  input.style.height = Math.min(input.scrollHeight, 114) + 'px'
})

function onEnter(event) {
  if (event.shiftKey || event.isComposing) return
  event.preventDefault()
  submit()
}

function submit() {
  if (!draft.value.trim() || draft.value.length > props.maxInput || busy.value || showDisclosure.value) return
  if (props.requiresDisclosure && !acknowledged.value) {
    showDisclosure.value = true
    nextTick(() => disclosureNotice.value?.focus())
    return
  }
  acknowledged.value = true
  nearEnd.value = true
  send()
}

function confirmDisclosure() {
  acknowledged.value = true
  showDisclosure.value = false
  submit()
  nextTick(() => composer.value?.focus())
}

function dismissDisclosure() {
  showDisclosure.value = false
  nextTick(() => composer.value?.focus())
}

async function newDialogue() {
  if (resetting.value) return
  resetting.value = true
  showDisclosure.value = false
  const deleted = await reset()
  resetting.value = false
  status.value = deleted ? '' : 'Локальный диалог очищен. Серверное удаление не подтверждено, сессия истечёт автоматически.'
  await nextTick()
  closeButton.value?.focus()
}

function goToContact() {
  emit('close', false)
  openContact()
}
</script>

<template>
  <dialog ref="dialog" class="ai-chat" aria-labelledby="ai-title" @cancel.prevent="emit('close')">
    <div class="ai-layout">
      <header class="ai-header">
        <svg class="ai-brand-icon" viewBox="0 0 24 24" width="25" height="25" aria-hidden="true">
          <defs>
            <path id="ai-spark" d="M12 1C10.7 8.2 8.2 10.7 1 12c7.2 1.3 9.7 3.8 11 11 1.3-7.2 3.8-9.7 11-11C15.8 10.7 13.3 8.2 12 1Z" />
          </defs>
          <use href="#ai-spark" />
        </svg>
        <div><h2 id="ai-title">LYASKOVSKY AI</h2><p>ИИ-консультант</p></div>
        <div class="ai-header-actions">
          <button type="button" aria-label="Новый диалог" title="Новый диалог" :disabled="resetting" @click="newDialogue">
            <svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
              <path d="M8 12h5m-2.5-2.5v5m7-9H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2l3 3v-3h6.5a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2Z" />
            </svg>
          </button>
          <button ref="closeButton" type="button" aria-label="Закрыть чат" title="Закрыть чат" @click="emit('close')">
            <svg viewBox="0 0 24 24" width="19" height="19" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
              <path d="m6 6 12 12M18 6 6 18" />
            </svg>
          </button>
        </div>
      </header>

      <div ref="flow" class="ai-flow" @scroll.passive="measure">
        <section v-if="showDisclosure" class="ai-disclosure" aria-label="Обработка сообщения">
          <p ref="disclosureNotice" tabindex="-1">Текст получит поставщик ИИ через AITUNNEL. Обработка возможна за пределами РФ. Не отправляйте личные данные, пароли и конфиденциальные материалы.</p>
          <a href="/privacy.html" target="_blank" rel="noopener noreferrer">Как обрабатываются данные</a>
          <div class="ai-actions">
            <button type="button" :disabled="!draft.trim()" @click="confirmDisclosure">Отправить сообщение</button>
            <button type="button" @click="dismissDisclosure">Вернуться к вводу</button>
          </div>
        </section>
        <section v-else-if="!thread.length" class="ai-welcome">
          <h3>Чем могу помочь?</h3>
          <p v-if="service">Можем начать с вашей задачи по услуге «{{ services[service].name }}».</p>
        </section>
        <section v-for="(turn, index) in thread" :key="index" class="ai-turn">
          <p class="ai-user">{{ turn.user }}</p>
          <svg class="ai-response-icon" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
            <use href="#ai-spark" />
          </svg>
          <div v-if="turn.answer" class="ai-response">
            <p v-for="(line, number) in turn.answer.split('\n')" :key="number" :class="{ 'ai-list-line': /^[-*] /.test(line) }">
              <template v-for="(part, chunk) in line.split(/\*\*([^*]+)\*\*/)" :key="chunk">
                <strong v-if="chunk % 2">{{ part }}</strong><template v-else>{{ part }}</template>
              </template>
            </p>
            <small v-if="!turn.complete && (!busy || index !== thread.length - 1)" class="ai-incomplete">Незавершённый ответ</small>
          </div>
          <p v-else-if="busy === 'chat' && index === thread.length - 1" class="ai-response" role="status">Готовлю ответ…</p>
        </section>
      </div>

      <footer class="ai-footer">
        <button v-if="!nearEnd" class="ai-jump" type="button" @click="scrollEnd">К последнему ответу ↓</button>
        <p v-if="error" class="ai-error" role="alert">{{ error }}</p>
        <p v-if="status" role="status">{{ status }}</p>
        <div class="ai-compose">
          <textarea ref="composer" v-model="draft" rows="1" :maxlength="maxInput"
                    :readonly="!!busy || resetting" aria-label="Сообщение консультанту" placeholder="Напишите о проекте"
                    @keydown.enter="onEnter" />
          <button v-if="busy" type="button" aria-label="Остановить" title="Остановить" @click="stop">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
              <rect x="6" y="6" width="12" height="12" rx="2" />
            </svg>
          </button>
          <button v-else type="button" class="ai-send" :disabled="showDisclosure || !draft.trim() || resetting"
                  :aria-label="canRetry ? 'Повторить' : 'Отправить'" :title="canRetry ? 'Повторить' : 'Отправить'" @click="submit">
            <SiteArrow />
          </button>
        </div>
        <a href="/#contact" @click.prevent="goToContact()">Перейти к форме связи</a>
      </footer>
    </div>
  </dialog>
</template>

<style src="./ai-chat.css"></style>
