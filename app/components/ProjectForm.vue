<script setup>
import { contact, legalLinks } from '~/data/site'

const { apiReady } = useContactAvailability()
const sending = ref(false)
const feedback = ref('')
const failed = ref(false)
const submitLabel = computed(() => {
  if (sending.value) return 'Отправляем заявку…'
  return apiReady.value ? 'Отправить заявку' : 'Подготовить письмо'
})

async function submitProject(event) {
  const form = event.currentTarget
  if (sending.value || !form.reportValidity()) return

  const data = new FormData(form)
  const website = String(data.get('website') || '')
  if (website) return

  const name = String(data.get('name') || '').trim()
  const email = String(data.get('email') || '').trim()
  const message = String(data.get('message') || '').trim()
  failed.value = false

  if (!apiReady.value) {
    const subject = encodeURIComponent('Заявка с сайта LYASKOVSKY')
    const body = encodeURIComponent(`Имя: ${name}\nEmail: ${email}\n\nЗадача:\n${message}`)
    feedback.value = `Нажмите «Отправить» в почтовой программе. Если она не открылась, напишите на ${contact.email}.`
    window.location.href = `mailto:${contact.email}?subject=${subject}&body=${body}`
    return
  }

  sending.value = true
  feedback.value = 'Отправляем заявку…'
  try {
    const response = await fetch('/api/contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ name, email, message, website, consent: data.get('consent') === 'on' }),
      signal: AbortSignal.timeout(20000)
    })
    const result = await response.json()
    if (!response.ok || result.accepted !== true) throw new Error('Contact API rejected request')

    form.reset()
    feedback.value = 'Спасибо! Заявка принята. Мы ответим вам по почте.'
  } catch {
    failed.value = true
    feedback.value = `Не удалось подтвердить отправку. Напишите нам на ${contact.email} или в Telegram.`
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <form id="project-form" class="contact-form" :action="'mailto:' + contact.email" method="POST"
        enctype="text/plain" aria-labelledby="form-heading" @submit.prevent="submitProject">
    <h3 id="form-heading">Расскажите о проекте</h3>

    <div class="contact-fields">
      <div class="contact-field">
        <label for="contact-name">Ваше имя</label>
        <input id="contact-name" name="name" autocomplete="name" minlength="2" maxlength="80"
               placeholder="Как к вам обращаться?" required />
      </div>
      <div class="contact-field">
        <label for="contact-email">Email для ответа</label>
        <input id="contact-email" name="email" type="email" autocomplete="email" maxlength="254"
               placeholder="you@company.ru" required />
      </div>
      <div class="contact-field">
        <label for="contact-message">Расскажите о задаче</label>
        <textarea id="contact-message" name="message" minlength="10" maxlength="1500" rows="2"
                  placeholder="Опишите задачу, цели и важные детали…" required></textarea>
      </div>
    </div>

    <div v-if="apiReady" id="contact-consent" class="contact-consent">
      <input id="contact-consent-checkbox" name="consent" type="checkbox" required />
      <div>
        <label for="contact-consent-checkbox">Даю согласие на обработку персональных данных для ответа на обращение.</label>
        <div class="consent-links">
          <a v-for="link in legalLinks" :key="link.href" :href="link.href"
             target="_blank" rel="noopener noreferrer">{{ link.label }}</a>
        </div>
      </div>
    </div>

    <input name="website" type="text" tabindex="-1" autocomplete="off" class="contact-honeypot" aria-hidden="true" />
    <button class="btn btn-violet contact-submit" type="submit" :disabled="sending"
            :aria-busy="sending" aria-describedby="contact-privacy">
      {{ submitLabel }} <SiteArrow />
    </button>
    <p id="contact-feedback" class="contact-feedback" :class="{ 'is-error': failed }" role="status">{{ feedback }}</p>
    <p id="contact-privacy" class="contact-privacy">
      {{ apiReady ? 'Заявка будет отправлена на наш сервер в России.' : 'Откроется черновик письма в вашей почтовой программе.' }}
    </p>
  </form>
</template>
