<script setup>
const AiChat = defineAsyncComponent(() => import('./AiChat.vue'))
const available = ref(false)
const loaded = ref(false)
const opened = ref(false)
const maxInput = ref(2500)
const requiresDisclosure = ref(true)
const launcher = useTemplateRef('launcher')
const overlaps = ref(false)
let frame = 0

function checkOverlap() {
  cancelAnimationFrame(frame)
  frame = requestAnimationFrame(() => {
    const rect = launcher.value?.getBoundingClientRect()
    if (!rect) return
    overlaps.value = Array.from(document.querySelectorAll('main .btn')).some(el => {
      const area = el.getBoundingClientRect()
      return area.right > rect.left && area.left < rect.right
        && area.bottom > rect.top && area.top < rect.bottom
    })
  })
}

onMounted(async () => {
  try {
    const response = await fetch('/api/ai/health', { cache: 'no-store', signal: AbortSignal.timeout(2500) })
    if (!response.ok) return
    const health = await response.json()
    available.value = health.enabled === true && health.ready === true
    requiresDisclosure.value = health.requiresDisclosure !== false
    if (Number.isSafeInteger(health.maxInputChars)) maxInput.value = health.maxInputChars
    if (available.value) {
      window.addEventListener('scroll', checkOverlap, { passive: true })
      window.addEventListener('resize', checkOverlap)
      await nextTick()
      checkOverlap()
    }
  } catch {
    // A standalone static site has no AI API.
  }
})

onUnmounted(() => {
  cancelAnimationFrame(frame)
  window.removeEventListener('scroll', checkOverlap)
  window.removeEventListener('resize', checkOverlap)
})

function open() {
  loaded.value = true
  opened.value = true
}

function close(returnFocus) {
  opened.value = false
  if (returnFocus !== false) nextTick(() => launcher.value?.focus())
}
</script>

<template>
  <div v-if="available">
    <button ref="launcher" class="ai-launcher" type="button" aria-label="Открыть LYASKOVSKY AI"
            aria-haspopup="dialog" :aria-expanded="opened" :class="{ 'ai-launcher-overlap': overlaps }" @click="open">
      <svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true">
        <path d="M21 11.5a8.8 8.8 0 0 1-9 8.5 9.2 9.2 0 0 1-3.5-.7L4 21l1.5-4A8.1 8.1 0 0 1 3 11.5 8.8 8.8 0 0 1 12 3a8.8 8.8 0 0 1 9 8.5Z"
              fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" />
        <circle cx="8" cy="11.5" r="1" fill="currentColor" />
        <circle cx="12" cy="11.5" r="1" fill="currentColor" />
        <circle cx="16" cy="11.5" r="1" fill="currentColor" />
      </svg>
    </button>
    <AiChat v-if="loaded" :opened="opened" :max-input="maxInput" :requires-disclosure="requiresDisclosure" @close="close" />
  </div>
</template>

<style>
.ai-launcher {
  position: fixed;
  z-index: 11;
  right: max(14px, env(safe-area-inset-right));
  bottom: max(14px, env(safe-area-inset-bottom));
  display: grid;
  width: 58px;
  height: 58px;
  place-items: center;
  color: var(--paper);
  background: var(--violet-dark);
  border: 0;
  border-radius: 17px;
  box-shadow: 0 8px 22px rgb(34 17 74 / 17%);
}
.ai-launcher:hover { background: var(--violet); }
.ai-launcher-overlap { visibility: hidden; }
</style>
