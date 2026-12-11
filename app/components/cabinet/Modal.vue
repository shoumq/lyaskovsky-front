<script setup>
import { X } from 'lucide-vue-next'
defineProps({ title: String, drawer: Boolean })
const emit = defineEmits(['close'])
const el = ref(null)
const titleId = useId()
onBeforeUnmount(() => {
  if (el.value?.open) el.value.close()
})
onMounted(() => el.value.showModal())
</script>
<template>
  <dialog
    ref="el"
    class="cb-modal"
    :aria-labelledby="titleId"
    :class="{ drawer }"
    @close="emit('close')"
    @click="
      (e) => {
        if (
          e.target === el &&
          (e.offsetX < 0 || e.offsetX > el.clientWidth || e.offsetY < 0 || e.offsetY > el.clientHeight)
        )
          el.close()
      }
    "
  >
    <header>
      <slot name="heading" :title-id="titleId"><h2 :id="titleId">{{ title }}</h2></slot>
      <button class="cb-icon" aria-label="Закрыть" @click="el.close()"><X /></button>
    </header>
    <slot />
  </dialog>
</template>
