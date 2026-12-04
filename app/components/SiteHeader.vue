<script setup>
const route = useRoute()
const open = ref(false)
const homeSection = id => (route.path === '/' ? '#' : '/#') + id
watch(() => route.fullPath, () => { open.value = false })
</script>

<template>
  <header class="site-header" id="top">
    <div class="wrap header-inner">
      <a class="brand" href="/" aria-label="LYASKOVSKY - на главную">
        <img src="/assets/lyaskovsky-logo-v3.svg" alt="" width="950" height="164" decoding="async" />
      </a>
      <nav class="desktop-nav" aria-label="Основная навигация">
        <a :href="homeSection('services')">Услуги</a>
        <a :href="homeSection('portfolio')">Решения</a>
        <a :href="homeSection('approach')">Как работаем</a>
        <a :href="homeSection('about')">О нас</a>
        <a :href="homeSection('subcontract')">Субподряд</a>
      </nav>
      <a class="header-contact" :href="homeSection('contact')">Обсудить проект <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
      <button class="menu-toggle" type="button" :aria-label="open ? 'Закрыть меню' : 'Открыть меню'" @click="open = !open"  :aria-expanded="open" aria-controls="mobile-nav">
        <span></span><span></span>
      </button>
    </div>
    <nav id="mobile-nav" class="mobile-nav" aria-label="Мобильная навигация" :hidden="!open" @click="open = false">
      <a :href="homeSection('services')">Услуги</a><a :href="homeSection('portfolio')">Решения</a><a :href="homeSection('approach')">Как работаем</a><a :href="homeSection('about')">О нас</a><a :href="homeSection('subcontract')">Субподряд</a><a :href="homeSection('contact')">Контакты</a>
    </nav>
  </header>
</template>
