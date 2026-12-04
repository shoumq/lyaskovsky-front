<script setup>
import services from '~/data/services.json'

const route = useRoute()
const service = Object.hasOwn(services, route.params.slug) && services[route.params.slug]
if (!service) throw createError({ statusCode: 404, statusMessage: 'Service not found' })

useSiteEffects()
useSeoMeta({ title: service.title, description: service.description })
useHead({ link: [{ rel: 'canonical', href: 'https://lyaskovsky.ru/services/' + route.params.slug }] })
</script>

<template>
  <main id="main">
    <section class="hero service-hero" aria-labelledby="hero-title">
      <div class="wrap hero-main">
        <div class="hero-copy">
          <h1 id="hero-title">{{ service.prefix }}<span>{{ service.accent }}</span>{{ service.suffix }}</h1>
          <p>{{ service.description }}</p>
          <div class="hero-actions">
            <a class="btn btn-dark" href="/#contact">Обсудить проект <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
            <a class="inline-link" href="/#services">Все услуги</a>
          </div>
        </div>
        <figure class="hero-visual"><img :src="service.image" :alt="service.alt" width="960" height="720" fetchpriority="high" decoding="async" /></figure>
      </div>
    </section>
    <div class="portfolio section">
      <div class="wrap">
        <div class="solution-pair">
          <section v-for="section in service.sections" :key="section.heading" class="solution-item">
            <h2>{{ section.heading }}</h2>
            <p class="solution-description">{{ section.text }}</p>
          </section>
        </div>
      </div>
    </div>
  </main>
</template>
