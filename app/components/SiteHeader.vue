<script setup>
import { homeNavigation } from '~/data/site'

const route = useRoute()
const open = ref(false)
const scrolled = ref(false)
const activeSection = ref('')
const sectionIds = [...homeNavigation.map(item => item.id), 'subcontract', 'contact']
const toggle = useTemplateRef('toggle')
const header = useTemplateRef('header')
const sectionHref = id => (route.path === '/' ? '#' : '/#') + id
let listeners
let scrollFrame = 0

function closeMenu({ restoreFocus = false } = {}) {
  open.value = false
  if (restoreFocus) toggle.value?.focus()
}

watch(() => route.fullPath, () => closeMenu())

onMounted(() => {
  listeners = new AbortController()
  const { signal } = listeners
  const desktop = window.matchMedia('(min-width: 981px)')
  function updateScroll() {
    scrollFrame = 0
    scrolled.value = window.scrollY > 12
    const marker = Math.min(window.innerHeight * .42, 310)
    activeSection.value = route.path === '/'
      ? sectionIds.findLast(id => document.getElementById(id)?.getBoundingClientRect().top <= marker) || ''
      : ''
  }

  updateScroll()
  watch(() => route.path, updateScroll, { flush: 'post' })
  window.addEventListener('scroll', () => {
    if (!scrollFrame) scrollFrame = requestAnimationFrame(updateScroll)
  }, { passive: true, signal })
  window.addEventListener('keydown', event => {
    if (open.value && event.key === 'Escape') closeMenu({ restoreFocus: true })
  }, { signal })
  document.addEventListener('click', event => {
    if (open.value && !header.value?.contains(event.target)) closeMenu()
  }, { signal })
  desktop.addEventListener('change', event => {
    if (event.matches) closeMenu()
  }, { signal })
})

onBeforeUnmount(() => {
  listeners?.abort()
  cancelAnimationFrame(scrollFrame)
})
</script>

<template>
  <header id="top" ref="header" class="site-header" :class="{ 'is-scrolled': scrolled }">
    <div class="wrap header-inner">
      <SiteBrand />
      <button ref="toggle" type="button" class="menu-toggle" :aria-expanded="open"
              :aria-label="open ? 'Закрыть меню' : 'Открыть меню'" aria-controls="primary-nav"
              @click="open = !open">
        <span></span><span></span>
      </button>
      <nav id="primary-nav" class="primary-nav" :class="{ 'is-open': open }"
           aria-label="Основная навигация">
        <a v-for="item in homeNavigation" :key="item.id" :href="sectionHref(item.id)"
           :aria-current="activeSection === item.id ? 'location' : undefined" @click="closeMenu()">
          {{ item.label }}
        </a>
        <NuxtLink to="/cabinet/login" @click="closeMenu()">Личный кабинет</NuxtLink>
        <a class="btn btn-outline header-contact" :href="sectionHref('contact')" @click="closeMenu()">
          Обсудить проект <SiteArrow />
        </a>
      </nav>
    </div>
  </header>
</template>
