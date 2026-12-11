<script setup>
defineProps({ design: Boolean })
</script>
<template>
  <span v-if="design" class="cb-figma" aria-hidden="true"><i v-for="n in 5" /></span
  ><span v-else class="cb-pdf" aria-hidden="true">PDF</span>
</template>
