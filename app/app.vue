<script setup>
const { checkAvailability } = useContactAvailability()
onMounted(checkAvailability)
</script>

<template>
  <div>
    <a class="skip-link" href="#main">К содержимому</a>
    <SiteHeader />
    <NuxtPage :page-key="route => route.path" />
    <SiteFooter />
    <ClientOnly><AiLauncher /></ClientOnly>
  </div>
</template>
