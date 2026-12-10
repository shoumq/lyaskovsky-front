<script setup>
defineProps({
  name: { type: String, required: true },
  alt: { type: String, required: true },
  width: { type: Number, required: true },
  height: { type: Number, required: true },
  interactive: Boolean
})

const preview = useTemplateRef('preview')
const playing = ref(false)
const motionPaused = useState('artwork-motion-paused', () => false)
let visible = false
let manuallyStarted = false
let reducedMotion
let observer

function play() {
  preview.value?.play().catch(() => {})
}

function syncPlayback() {
  if (visible && !document.hidden && !motionPaused.value && (!reducedMotion.matches || manuallyStarted)) play()
  else preview.value?.pause()
}

function togglePlayback() {
  const video = preview.value
  if (reducedMotion.matches) {
    manuallyStarted = video.paused
    if (manuallyStarted) {
      motionPaused.value = false
      play()
    } else video.pause()
    return
  }

  motionPaused.value = !video.paused
  syncPlayback()
}

function onMotionPreferenceChange() {
  manuallyStarted = false
  syncPlayback()
}

watch(motionPaused, syncPlayback)

onMounted(() => {
  reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
  reducedMotion.addEventListener('change', onMotionPreferenceChange)
  document.addEventListener('visibilitychange', syncPlayback)

  if ('IntersectionObserver' in window) {
    observer = new IntersectionObserver(([entry]) => {
      visible = entry.intersectionRatio >= .25
      syncPlayback()
    }, { threshold: .25 })
    observer.observe(preview.value)
  }
})

onBeforeUnmount(() => {
  observer?.disconnect()
  reducedMotion?.removeEventListener('change', onMotionPreferenceChange)
  document.removeEventListener('visibilitychange', syncPlayback)
  preview.value?.pause()
})
</script>

<template>
  <component :is="interactive ? 'button' : 'span'" class="motion-artwork"
             :type="interactive ? 'button' : undefined" :role="interactive ? undefined : 'img'"
             :aria-label="interactive ? (playing ? 'Приостановить анимации' : 'Воспроизвести анимацию') : alt"
             :aria-description="interactive ? alt : undefined"
             @click="interactive && togglePlayback()">
    <video ref="preview" :width="width" :height="height" :poster="'/assets/' + name + '.webp'"
           preload="none" muted playsinline loop aria-hidden="true"
           @playing="playing = true" @pause="playing = false">
      <source :src="'/assets/motion/' + name + '.mp4'" type="video/mp4" />
    </video>
  </component>
</template>
