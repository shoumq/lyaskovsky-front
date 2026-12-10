<script setup>
defineProps({
  direction: { type: String, default: 'diagonal' }
})
</script>

<template>
  <svg class="site-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor"
       stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path v-if="direction === 'down'" d="M12 4v15m-5-5 5 5 5-5" />
    <path v-else-if="direction === 'left'" d="M20 12H4m6-6-6 6 6 6" />
    <path v-else d="M5 19 19 5M8 5h11v11" />
  </svg>
</template>
