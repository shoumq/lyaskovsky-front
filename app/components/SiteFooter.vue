<script setup>
import { contact, homeNavigation, legalLinks } from '~/data/site'

const { apiReady } = useContactAvailability()
</script>

<template>
  <footer class="site-footer">
    <div class="wrap footer-inner">
      <SiteBrand />
      <nav class="footer-nav" aria-label="Навигация в подвале">
        <a v-for="item in homeNavigation" :key="item.id" :href="'/#' + item.id">{{ item.label }}</a>
      </nav>
      <address class="footer-contacts">
        <a :href="contact.telegram" target="_blank" rel="noopener noreferrer">Telegram</a>
        <a :href="'tel:' + contact.phone">{{ contact.displayedPhone }}</a>
        <a :href="'mailto:' + contact.email">{{ contact.email }}</a>
      </address>
      <div v-if="apiReady" class="footer-legal">
        <a v-for="link in legalLinks" :key="link.href" :href="link.href">{{ link.label }}</a>
      </div>
      <small>© 2026 LYASKOVSKY.</small>
    </div>
  </footer>
</template>
