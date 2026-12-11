<script setup>
definePageMeta({ layout: 'cabinet-login' })
useHead({ title: 'Личный кабинет · LYASKOVSKY' })
const route = useRoute()
const email = ref(''),
  password = ref(''),
  token = ref(''),
  error = ref(''),
  busy = ref(false),
  me = ref(null),
  notice = ref('')
const projectName = ref(''),
  release = ref('')
async function enter() {
  me.value = await cabinetApi('/me')
  if (me.value.projects.length) {
    const next = route.query.next
    await navigateTo(
      typeof next === 'string' &&
        me.value.projects.some((p) => next.startsWith('/cabinet/projects/' + p.id + '/')) &&
        /^\/cabinet\/projects\/\d+\/(overview|tasks|approvals|files|team|messages)(\?|$)/.test(next)
        ? next
        : '/cabinet/projects/' + me.value.projects[0].id + '/overview',
      { replace: true },
    )
  }
}
onMounted(async () => {
  token.value = new URLSearchParams(location.hash.slice(1)).get('token') || ''
  if (token.value) history.replaceState(null, '', location.pathname)
  else
    try {
      if ((await cabinetApi('/session')).authenticated) await enter()
    } catch (e) {
      if (e.status !== 401) error.value = cabinetError(e)
    }
})
async function submit() {
  busy.value = true
  error.value = ''
  try {
    if (token.value) {
      await cabinetApi('/activate', {
        method: 'POST',
        body: { token: token.value, password: password.value },
      })
      token.value = ''
      password.value = ''
      notice.value = 'Пароль сохранён. Войдите с новым паролем.'
      return
    }
    await cabinetApi('/login', {
      method: 'POST',
      body: { email: email.value, password: password.value },
    })
    await enter()
  } catch (e) {
    error.value = cabinetError(e)
  } finally {
    busy.value = false
  }
}
async function create() {
  try {
    await cabinetApi('/projects', {
      method: 'POST',
      headers: { 'X-CSRF-Token': me.value.csrf },
      body: { name: projectName.value, release: release.value },
    })
    await enter()
  } catch (e) {
    error.value = cabinetError(e)
  }
}
async function logout() {
  await cabinetApi('/logout', { method: 'POST', headers: { 'X-CSRF-Token': me.value.csrf } })
  me.value = null
  password.value = ''
}
</script>
<template>
  <main class="cb-panel cb-auth">
    <CabinetBrand />
    <h1>{{ me ? 'Мои проекты' : token ? 'Новый пароль' : 'Личный кабинет' }}</h1>
    <form v-if="!me" @submit.prevent="submit">
      <p v-if="notice">{{ notice }}</p>
      <label v-if="!token"
        >Почта<input v-model="email" type="email" autocomplete="username" required
      /></label>
      <label
        >Пароль<input
          v-model="password"
          type="password"
          :minlength="token ? 12 : 1"
          :autocomplete="token ? 'new-password' : 'current-password'"
          required
      /></label>
      <button class="cb-primary" :disabled="busy">{{ token ? 'Сохранить пароль' : 'Войти' }}</button>
      <details v-if="!token">
        <summary>Не получается войти?</summary>
        Обратитесь к менеджеру проекта за одноразовой ссылкой.
      </details>
    </form>
    <template v-else
      ><p>Пока нет доступных проектов.</p>
      <form v-if="me.admin" @submit.prevent="create">
        <label>Название проекта<input v-model="projectName" required /></label
        ><label>Релиз<input v-model="release" type="date" required /></label
        ><button>Создать проект</button>
      </form>
      <button @click="logout">Выйти</button></template
    >
    <p v-if="error" role="alert">{{ error }}</p>
  </main>
</template>
