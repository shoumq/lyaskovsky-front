<script setup>
import services from '~/data/services.json'
import { contact } from '~/data/site'

const main = useTemplateRef('main')
useSiteEffects(main)

const solutions = [
  {
    slug: 'corporate-systems',
    image: 'solution-corporate-system',
    width: 1536,
    height: 1024,
    title: 'Корпоративная система',
    description: 'Заявки, документы и процессы в одном месте.',
    alt: 'Интерфейс корпоративной системы со списком заявок и статусами согласования'
  },
  {
    slug: 'ai-assistants',
    image: 'solution-ai-assistant',
    width: 1254,
    height: 1254,
    title: 'AI-помощник',
    description: 'Поиск по базе знаний и помощь сотрудникам.',
    alt: 'Интерфейс AI-помощника с ответом на вопрос и ссылками на документы базы знаний'
  }
]

const steps = [
  { title: 'Разбираем задачу', description: 'Определяем цель, требования и план работы.' },
  { title: 'Проектируем и разрабатываем', description: 'Показываем промежуточный результат и согласовываем решения.' },
  { title: 'Запускаем и передаём', description: 'Передаём систему, документацию и доступы.' }
]

const portraits = [
  'Портрет сотрудника LYASKOVSKY на фоне кирпичной стены',
  'Портрет сотрудника LYASKOVSKY возле панорамного окна',
  'Портрет сотрудника LYASKOVSKY на городской набережной'
]

useSeoMeta({
  title: 'Разработка веб-сервисов и корпоративных систем на заказ — LYASKOVSKY',
  description: 'Разрабатываем личные кабинеты и внутренние системы для бизнеса. Связываем CRM с учётными системами и создаём ИИ-помощников для поиска по документам.'
})
useHead({
  link: [{ rel: 'canonical', href: 'https://lyaskovsky.ru/' }],
  script: [{ type: 'application/ld+json', innerHTML: JSON.stringify({
    '@context': 'https://schema.org',
    '@type': 'Organization',
    '@id': 'https://lyaskovsky.ru/#organization',
    name: 'LYASKOVSKY',
    url: 'https://lyaskovsky.ru/',
    logo: 'https://lyaskovsky.ru/assets/lyaskovsky-brand-mark.png',
    telephone: contact.phone,
    email: contact.email
  }) }]
})
</script>

<template>
  <main id="main" ref="main" tabindex="-1">
    <section class="hero" aria-labelledby="hero-title">
      <div class="wrap hero-main">
        <div class="hero-copy">
          <p class="eyebrow">Разработка цифровых продуктов</p>
          <h1 id="hero-title">Разрабатываем<br />веб-сервисы<br />и <em>AI-решения.</em></h1>
          <p class="hero-description">Объединяем данные, автоматизируем процессы и создаём удобные инструменты для работы.</p>
          <div class="hero-actions">
            <a class="btn btn-dark" href="#contact">Обсудить проект <SiteArrow /></a>
            <a class="inline-link" href="#portfolio">Посмотреть решения <SiteArrow direction="down" /></a>
          </div>
        </div>
        <figure class="hero-visual">
          <picture data-parallax>
            <source srcset="/assets/lyaskovsky-system-subtle.webp" type="image/webp" />
            <img src="/assets/lyaskovsky-system-subtle.png"
                 alt="Монитор с фиолетовой схемой рабочих процессов, хранилище данных и вычислительный модуль, соединённые кабелями"
                 width="1536" height="1024" fetchpriority="high" decoding="async" />
          </picture>
        </figure>
      </div>
    </section>

    <section id="portfolio" class="solutions" aria-labelledby="portfolio-heading">
      <div class="wrap">
        <div class="section-heading solutions-heading" data-reveal>
          <h2 id="portfolio-heading">Решения для ваших задач</h2>
          <p>Создаём прикладные системы и <span class="keep-together">AI-инструменты</span>, которые решают реальные задачи бизнеса.</p>
        </div>
        <div class="solution-grid">
          <article v-for="solution in solutions" :key="solution.slug" class="solution" data-reveal>
            <NuxtLink class="solution-link" :to="'/services/' + solution.slug">
              <div class="solution-preview" :class="{ 'solution-preview-ai': solution.slug === 'ai-assistants' }">
                <img :src="'/assets/' + solution.image + '.webp'" :alt="solution.alt"
                     :width="solution.width" :height="solution.height" loading="lazy" decoding="async" />
              </div>
              <p class="solution-label">Концепт решения</p>
              <div class="solution-caption">
                <div>
                  <h3>{{ solution.title }}</h3>
                  <p>{{ solution.description }}</p>
                </div>
                <SiteArrow />
              </div>
            </NuxtLink>
          </article>
        </div>
      </div>
    </section>

    <section id="services" aria-labelledby="services-heading">
      <div class="wrap services-layout ruled-section">
        <div class="section-heading services-heading" data-reveal>
          <h2 id="services-heading">Услуги<br />разработки</h2>
          <p>Разрабатываем цифровые решения под задачи бизнеса — от корпоративных систем до <span class="keep-together">AI-инструментов</span>.</p>
          <span class="fold-mark" aria-hidden="true"></span>
        </div>
        <span id="solutions" class="anchor-alias" aria-hidden="true"></span>
        <ol class="service-list" role="list">
          <li v-for="(service, slug, index) in services" :key="slug" data-reveal>
            <NuxtLink class="service-row" :to="'/services/' + slug">
              <span class="index-number" aria-hidden="true">0{{ index + 1 }}</span>
              <div class="service-row-copy">
                <h3>{{ service.name }}</h3>
                <p>{{ service.summary }}</p>
              </div>
              <figure class="service-thumbnail">
                <img :src="service.image" :alt="service.alt" width="1448" height="1086" loading="lazy" decoding="async" />
              </figure>
              <SiteArrow />
            </NuxtLink>
          </li>
        </ol>
      </div>
    </section>

    <section id="approach" aria-labelledby="approach-heading">
      <div class="wrap approach-layout ruled-section">
        <div class="approach-copy">
          <h2 id="approach-heading" data-reveal>Как мы работаем</h2>
          <ol class="approach-steps" role="list">
            <li v-for="(step, index) in steps" :key="step.title" data-reveal>
              <span class="index-number" aria-hidden="true">0{{ index + 1 }}</span>
              <div>
                <h3>{{ step.title }}</h3>
                <p>{{ step.description }}</p>
              </div>
            </li>
          </ol>
        </div>
        <figure class="approach-visual" data-reveal>
          <picture>
            <source srcset="/assets/architecture-layers-v3.webp" type="image/webp" />
            <img src="/assets/architecture-layers-v3.png"
                 alt="Три уровня программной архитектуры с фиолетовыми акцентами: интерфейс, бизнес-логика и хранилище данных"
                 width="1254" height="1254" loading="lazy" decoding="async" />
          </picture>
        </figure>
      </div>
    </section>

    <section id="about" aria-labelledby="about-heading">
      <div class="wrap about-layout ruled-section">
        <div class="section-heading about-copy" data-reveal>
          <p class="eyebrow">Команда</p>
          <h2 id="about-heading">Понимаем не только код, но и задачу бизнеса.</h2>
          <p>Сочетаем техническую экспертизу и понимание бизнес-процессов, чтобы создавать полезные и устойчивые решения.</p>
        </div>
        <div class="team-portraits" data-reveal>
          <picture v-for="(alt, index) in portraits" :key="alt">
            <source :srcset="'/assets/team-member-0' + (index + 1) + '.webp'" type="image/webp" />
            <img :src="'/assets/team-member-0' + (index + 1) + '.png'" :alt="alt"
                 width="640" height="640" loading="lazy" decoding="async" />
          </picture>
        </div>
      </div>
    </section>

    <section id="subcontract" class="subcontract" aria-labelledby="subcontract-heading">
      <div class="wrap subcontract-layout" data-reveal>
        <h2 id="subcontract-heading">Разработка<br />на субподряде.</h2>
        <div class="subcontract-copy">
          <p>Подключаемся к вашим проектам как надёжная команда разработки.</p>
          <p>Backend и API · Веб-разработка · AI и автоматизация</p>
        </div>
        <a class="btn btn-white" href="#contact">Обсудить сотрудничество <SiteArrow /></a>
      </div>
    </section>

    <section id="contact" class="contact-section" aria-labelledby="contact-heading">
      <div class="wrap contact-layout">
        <div class="section-heading contact-copy" data-reveal>
          <span id="faq" class="anchor-alias" aria-hidden="true"></span>
          <h2 id="contact-heading">Есть задача?<br /><em>Давайте<br />обсудим.</em></h2>
          <p>Расскажите о проекте, и мы предложим подходящее решение.</p>
          <a class="btn btn-outline" :href="contact.telegram" target="_blank" rel="noopener noreferrer">
            Написать в Telegram <SiteArrow />
          </a>
        </div>
        <ProjectForm />
      </div>
    </section>
  </main>
</template>
