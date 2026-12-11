<script setup>
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
const props = defineProps({ src: String, material: Object })
const page = ref(1)
const total = ref(0)
const preview = ref('')
const failed = ref(false)
const attempt = ref(0)
const reader = ref(null)
const isPdf = computed(() => props.material.mime === 'application/pdf')
watch(
  [() => props.src, page, attempt],
  async (_, __, cleanup) => {
    failed.value = false
    preview.value = ''
    if (!isPdf.value) return
    const controller = new AbortController()
    let objectUrl
    cleanup(() => {
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    })
    try {
      const response = await $fetch.raw(props.src, {
        query: { page: page.value },
        responseType: 'blob',
        signal: controller.signal,
        retry: 0,
      })
      if (controller.signal.aborted) return
      objectUrl = URL.createObjectURL(response._data)
      preview.value = objectUrl
      total.value = Number(response.headers.get('x-page-count'))
      if (reader.value) reader.value.scrollTop = 0
    } catch {
      if (!controller.signal.aborted) failed.value = true
    }
  },
  { immediate: true },
)
</script>
<template>
  <p v-if="failed" role="status">
    Предпросмотр недоступен. <button @click="attempt++">Повторить</button>
  </p>
  <img
    v-else-if="!isPdf"
    :key="attempt"
    class="cb-preview"
    :src="src"
    :alt="material.name + ' ' + material.label"
    @error="failed = true"
  />
  <div v-else class="cb-reader">
    <div ref="reader" class="cb-sheet" tabindex="0" :aria-label="material.name">
      <img v-if="preview" :src="preview" :alt="material.name + ', страница ' + page" />
      <p v-else role="status">Загружаем страницу…</p>
    </div>
    <div v-if="total" class="cb-pagination">
      <button v-if="total > 1" aria-label="Предыдущая страница" :disabled="page <= 1" @click="page--">
        <ChevronLeft />
      </button>
      <small>Страница {{ page }} из {{ total }}</small>
      <button v-if="total > 1" aria-label="Следующая страница" :disabled="page >= total" @click="page++">
        <ChevronRight />
      </button>
    </div>
  </div>
</template>
