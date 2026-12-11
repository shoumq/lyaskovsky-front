<script setup>
import '~/assets/cabinet.css'
useHead({
  meta: [{ name: 'robots', content: 'noindex, nofollow' }],
  link: [{ rel: 'stylesheet', href: '/cabinet-assets/fonts/inter.css' }],
})
</script>
<template>
  <div class="cabinet cb-login"><slot /></div>
</template>
