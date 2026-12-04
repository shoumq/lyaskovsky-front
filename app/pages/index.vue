<script setup>
useSiteEffects()
useSeoMeta({
  title: 'Разработка веб-сервисов и корпоративных систем на заказ — LYASKOVSKY',
  description: 'Разрабатываем личные кабинеты и внутренние системы для бизнеса. Связываем CRM с учётными системами и создаём ИИ-помощников для поиска по документам.'
})
useHead({
  link: [{ rel: 'canonical', href: 'https://lyaskovsky.ru/' }],
  script: [{ type: 'application/ld+json', innerHTML: JSON.stringify({
  "@context": "https://schema.org",
  "@type": "Organization",
  "@id": "https://lyaskovsky.ru/#organization",
  "name": "LYASKOVSKY",
  "url": "https://lyaskovsky.ru/",
  "logo": "https://lyaskovsky.ru/assets/lyaskovsky-logo-v3.png",
  "telephone": "+79168160717",
  "email": "lae345@mail.ru"
}) }]
})
</script>

<template>
  <main id="main">
    <section class="hero" aria-labelledby="hero-title">
      <div class="wrap hero-main">
        <div class="hero-copy">
          <h1 id="hero-title">Разрабатываем<br />веб-сервисы<br />и <span>AI-решения</span>.</h1>
          <p>Создаём внутренние системы и клиентские сервисы, связываем данные и автоматизируем ручную работу. Для новых продуктов и уже работающего бизнеса.</p>
          <div class="hero-actions">
            <a class="btn btn-dark" href="#contact">Обсудить задачу <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
            <a class="inline-link" href="#portfolio">Посмотреть решение <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg></a>
          </div>
          <p class="hero-assurance">Не нужно готовое ТЗ - начнём с вашей задачи.</p>
        </div>
        <figure class="hero-visual">
          <picture>
            <source srcset="/assets/lyaskovsky-system-subtle.webp" type="image/webp" />
            <img src="/assets/lyaskovsky-system-subtle.png" alt="Сдержанная серебристая 3D-модель цифровой системы: монитор с лёгкими голубыми акцентами, хранилище данных и вычислительный модуль соединены кабелями" width="1536" height="1024" fetchpriority="high" decoding="async" />
          </picture>
        </figure>
      </div>
    </section>

    <section class="services section" id="services" aria-labelledby="services-heading">
      <div class="wrap">
        <div class="section-heading">
          <h2 id="services-heading">Услуги разработки</h2>
          <p>Четыре направления, которые закрывают большинство задач: от внутренней системы до AI-помощника.</p>
        </div>
        <span id="solutions" class="anchor-alias" aria-hidden="true"></span>
        <div class="service-index">
          <article class="service-line">
            <div class="service-copy"><h3><NuxtLink to="/services/corporate-systems">Корпоративные системы</NuxtLink></h3><p>Заявки, документы, согласования и роли сотрудников - в одном рабочем пространстве.</p></div>
            <figure class="service-visual"><img src="/assets/document-approval-tray.webp" alt="Лоток с документами и синим зажимом для согласования" width="960" height="720" loading="lazy" decoding="async" /></figure>
          </article>
          <article class="service-line">
            <div class="service-copy"><h3><NuxtLink to="/services/web-portals">Веб-сервисы и кабинеты</NuxtLink></h3><p>Клиентские порталы, B2B-сервисы и развитие уже существующих продуктов.</p></div>
            <figure class="service-visual"><img src="/assets/client-order-panel.webp" alt="Панель личного кабинета со статусом заказа и посылкой" width="960" height="720" loading="lazy" decoding="async" /></figure>
          </article>
          <article class="service-line">
            <div class="service-copy"><h3><NuxtLink to="/services/integrations">Интеграции и автоматизация</NuxtLink></h3><p>Связываем сайт, CRM, учётные системы и API, чтобы данные не переносили вручную.</p></div>
            <figure class="service-visual"><img src="/assets/data-transfer-module.webp" alt="Сервер и хранилище данных, соединённые прозрачным каналом с синей капсулой" width="960" height="720" loading="lazy" decoding="async" /></figure>
          </article>
          <article class="service-line">
            <div class="service-copy"><h3><NuxtLink to="/services/ai-assistants">AI-инструменты</NuxtLink></h3><p>Поиск по документам, обработка обращений и помощники для рабочих задач.</p></div>
            <figure class="service-visual"><img src="/assets/ai-document-answer.webp" alt="Стопка документов и стеклянная карточка, увеличивающая выделенный фрагмент" width="960" height="720" loading="lazy" decoding="async" /></figure>
          </article>
        </div>
      </div>
    </section>

    <section class="portfolio section" id="portfolio" aria-labelledby="portfolio-heading">
      <div class="wrap">
        <div class="section-heading">
          <h2 id="portfolio-heading">Примеры решений</h2>
          <p>Два примера того, что можно создать для бизнеса. Это концепции, не выполненные клиентские проекты.</p>
        </div>
        <div class="solution-pair">
          <article class="solution-item" aria-labelledby="solution-corporate-title">
            <h3 id="solution-corporate-title">Корпоративная система</h3>
            <p class="solution-description">Заявки, документы и согласования в одном интерфейсе. Видно статус каждой задачи и ответственного.</p>
          </article>
          <article class="solution-item" aria-labelledby="solution-ai-title">
            <h3 id="solution-ai-title">AI-помощник</h3>
            <p class="solution-description">Находит ответы во внутренних документах, помогает сотрудникам и показывает источники информации.</p>
          </article>
        </div>
        <a class="inline-link solution-action" href="#contact">Обсудить похожее решение <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6" /></svg></a>
      </div>
    </section>

    <section class="approach section dark-section" id="approach" aria-labelledby="approach-heading">
      <div class="wrap approach-layout">
        <div class="approach-copy">
          <h2 id="approach-heading">Как мы работаем</h2>
          <p>Три понятных этапа. На каждом есть результат, который можно обсудить и проверить.</p>
          <ol class="approach-points">
            <li><div><h3>Разбираем задачу</h3><p>Определяем цель, сценарии и ограничения. Согласовываем состав работ.</p></div></li>
            <li><div><h3>Проектируем и разрабатываем</h3><p>Создаём интерфейс, API и интеграции. Показываем промежуточные версии.</p></div></li>
            <li><div><h3>Передаём результат</h3><p>Проверяем сценарии, передаём документацию и обсуждаем поддержку.</p></div></li>
          </ol>
        </div>
        <figure class="approach-model">
          <picture><source srcset="/assets/architecture-layers-v3.webp" type="image/webp" /><img src="/assets/architecture-layers-v3.png" width="1254" height="1254" alt="Трёхуровневая архитектура цифрового продукта: интерфейс сверху, обработка запросов и бизнес-логика в центре, хранение данных в основании. Уровни соединены вертикальными каналами." loading="lazy" decoding="async" /></picture>
        </figure>
      </div>
    </section>

    <section class="about section" id="about" aria-labelledby="about-heading">
      <div class="wrap about-layout">
        <div class="about-left">
          <h2 id="about-heading">О нас<span>.</span></h2>
          <figure class="about-team-visual">
            <div class="team-triptych">
              <div class="team-person">
                <picture><source srcset="/assets/team-member-01.webp" type="image/webp" /><img src="/assets/team-member-01.png" alt="Портрет сотрудника LYASKOVSKY на фоне кирпичной стены" width="640" height="640" loading="lazy" decoding="async" /></picture>
                <h3>Артём Ковалёв</h3><p>Backend-разработка</p>
              </div>
              <div class="team-person">
                <picture><source srcset="/assets/team-member-02.webp" type="image/webp" /><img src="/assets/team-member-02.png" alt="Портрет сотрудника LYASKOVSKY возле панорамного окна" width="640" height="640" loading="lazy" decoding="async" /></picture>
                <h3>Даниил Миронов</h3><p>Frontend-разработка</p>
              </div>
              <div class="team-person">
                <picture><source srcset="/assets/team-member-03.webp" type="image/webp" /><img src="/assets/team-member-03.png" alt="Портрет сотрудника LYASKOVSKY на городской набережной" width="640" height="640" loading="lazy" decoding="async" /></picture>
                <h3>Никита Беляев</h3><p>AI и интеграции</p>
              </div>
            </div>
          </figure>
        </div>
        <div class="about-content">
          <p class="about-statement">Разработчики, которые понимают не только код, но и задачу бизнеса.</p>
          <div class="about-description"><p>Работаем с интерфейсами, backend, API и AI. У участников команды есть опыт корпоративных и инфраструктурных проектов.</p></div>
        </div>
      </div>
    </section>

    <section class="subcontract section" id="subcontract" aria-labelledby="subcontract-heading">
      <div class="wrap subcontract-layout">
        <div class="subcontract-copy">
          <p class="subcontract-label">Для IT-компаний и интеграторов</p>
          <h2 id="subcontract-heading">Разработка<br />на субподряде.</h2>
          <p class="subcontract-lead">Усилим вашу команду или возьмём отдельный модуль. Подключаемся к существующему проекту, работаем по вашим процессам и заранее согласовываем границы ответственности.</p>
          <a class="btn btn-dark" href="#contact">Обсудить субподряд <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
        </div>
        <div class="subcontract-details">
          <ol class="subcontract-points">
            <li><h3>Backend и API</h3><p>Go-сервисы, бизнес-логика, интеграции с внешними системами.</p></li>
            <li><h3>Веб-разработка</h3><p>Личные кабинеты, внутренние интерфейсы, развитие существующих продуктов.</p></li>
            <li><h3>AI и автоматизация</h3><p>Обработка документов, поиск информации, автоматизация рабочих процессов.</p></li>
          </ol>
          <p class="subcontract-terms">Согласуем этапы, критерии приёмки и передачу кода. NDA и работа под вашим брендом - по договорённости; с конечным заказчиком общаемся только по согласованию с вами.</p>
        </div>
      </div>
    </section>

    <section class="contact section dark-section" id="contact" aria-labelledby="contact-heading">
      <div class="wrap contact-layout">
        <div class="contact-copy">
          <span id="faq" class="anchor-alias" aria-hidden="true"></span>
          <h2 id="contact-heading">Есть задача?<br /><span>Давайте обсудим.</span></h2>
          <p>Напишите, что нужно создать или изменить. Техническое задание необязательно.</p>
          <div class="contact-action">
            <a class="btn btn-dark" href="https://t.me/Andreyl912" target="_blank" rel="noopener noreferrer">Написать в Telegram <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
            <a class="btn btn-outline" href="tel:+79168160717">Позвонить: +7 916 816-07-17 <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></a>
            <a class="contact-mail-link" href="mailto:lae345@mail.ru">lae345@mail.ru</a>
          </div>
        </div>
        <form class="contact-form" id="project-form" action="mailto:lae345@mail.ru" method="POST" enctype="text/plain" aria-label="Заявка по электронной почте">
          <h3>Оставить заявку</h3>
          <p class="contact-form-intro">Опишите задачу - подготовим письмо для отправки с вашей почты.</p>
          <div class="contact-fields">
            <div class="contact-field">
              <label for="contact-name">Ваше имя</label>
              <input id="contact-name" type="text" name="name" autocomplete="name" maxlength="80" placeholder="Как к вам обращаться" required />
            </div>
            <div class="contact-field">
              <label for="contact-email">Email для ответа</label>
              <input id="contact-email" type="email" name="email" autocomplete="email" maxlength="254" placeholder="you@company.ru" required />
            </div>
            <div class="contact-field">
              <label for="contact-message">Коротко о задаче</label>
              <textarea id="contact-message" name="message" minlength="10" maxlength="1500" rows="4" placeholder="Что нужно разработать и для чего?" required></textarea>
            </div>
          </div>
          <div class="contact-consent" id="contact-consent" hidden>
            <label><input id="contact-consent-checkbox" type="checkbox" name="consent" /> <span>Даю согласие на обработку персональных данных для ответа на обращение. <a href="./consent.html" target="_blank" rel="noopener noreferrer">Условия согласия</a> · <a href="./privacy.html" target="_blank" rel="noopener noreferrer">Политика обработки данных</a></span></label>
          </div>
          <input type="text" name="website" tabindex="-1" autocomplete="off" class="contact-honeypot" aria-hidden="true" />
          <button class="btn btn-dark contact-submit" type="submit"><span class="contact-submit-label">Подготовить письмо</span> <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19 19 5M8 5h11v11" /></svg></button>
          <p class="contact-feedback" id="contact-feedback" role="status" aria-live="polite"></p>
          <p class="contact-privacy" id="contact-privacy">Откроется ваша почтовая программа. Письмо не отправляется автоматически.</p>
        </form>
      </div>
    </section>
  </main>
</template>
