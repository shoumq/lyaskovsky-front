<script setup>
defineProps({
  name: { type: String, required: true },
  alt: { type: String, required: true },
  width: { type: Number, required: true },
  height: { type: Number, required: true },
  priority: Boolean
})
</script>

<template>
  <img class="motion-artwork" :src="`/assets/motion/${name}.svg`" :alt="alt"
       :width="width" :height="height" :loading="priority ? 'eager' : 'lazy'"
       :fetchpriority="priority ? 'high' : 'auto'" draggable="false" />
</template>
