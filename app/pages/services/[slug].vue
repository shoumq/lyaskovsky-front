<script setup>
import MotionArtwork from '~/components/MotionArtwork.vue'
import services from '~/data/services.json'

const route = useRoute()
const service = Object.hasOwn(services, route.params.slug) && services[route.params.slug]
if (!service) throw createError({ statusCode: 404, statusMessage: 'Service not found' })

const main = useTemplateRef('main')
useSiteEffects(main)

useSeoMeta({ title: service.title, description: service.description })
useHead({
  link: [
    { rel: 'canonical', href: 'https://lyaskovsky.ru/services/' + route.params.slug },
    { rel: 'preload', as: 'image', href: '/assets/motion/' + service.artwork + '.svg', fetchpriority: 'high' }
  ]
})
</script>

<template>
  <main id="main" ref="main" tabindex="-1">
    <section class="hero service-hero" aria-labelledby="hero-title">
      <div class="wrap hero-main">
        <div class="hero-copy">
          <a class="inline-link service-back" href="/#services"><SiteArrow direction="left" /> Все услуги</a>
          <h1 id="hero-title">{{ service.prefix }}<em>{{ service.accent }}</em>{{ service.suffix }}</h1>
          <p class="hero-description">{{ service.description }}</p>
          <div class="hero-actions">
            <a class="btn btn-dark" href="/#contact">Обсудить проект <SiteArrow /></a>
          </div>
        </div>
        <figure class="hero-visual">
          <MotionArtwork :name="service.artwork" :alt="service.alt" :width="1448" :height="1086" priority data-parallax />
        </figure>
      </div>
    </section>

    <div class="wrap service-details">
      <section v-for="section in service.sections" :key="section.heading" class="ruled-section detail-row" data-reveal>
        <h2>{{ section.heading }}</h2>
        <p>{{ section.text }}</p>
      </section>
      <section class="ruled-section detail-row" data-reveal>
        <h2>Что передаём после запуска</h2>
        <p>Передаём систему, документацию и доступы. Перед запуском проверяем согласованные рабочие сценарии и обсуждаем поддержку.</p>
      </section>
    </div>

    <section class="contact-section detail-contact" aria-labelledby="detail-contact-heading">
      <div class="wrap detail-contact-layout" data-reveal>
        <div class="section-heading">
          <h2 id="detail-contact-heading">Есть задача? <em>Давайте обсудим.</em></h2>
          <p>Расскажите о проекте, и мы предложим подходящее решение.</p>
        </div>
        <a class="btn btn-dark" href="/#contact">Обсудить проект <SiteArrow /></a>
      </div>
    </section>
  </main>
</template>
