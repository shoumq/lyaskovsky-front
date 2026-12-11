<script setup>
definePageMeta({
  layout: 'cabinet',
  middleware: (to) => {
    if (to.params.section === 'team') {
      return navigateTo({
        path: '/cabinet/projects/' + to.params.projectId + '/overview',
        query: to.query,
      }, { replace: true })
    }
  },
  key: (route) => String(route.params.projectId),
  validate: (r) =>
    /^\d+$/.test(r.params.projectId) &&
    ['overview', 'tasks', 'approvals', 'files', 'team', 'manage', 'messages'].includes(r.params.section),
})
const route = useRoute(),
  router = useRouter()
const pid = String(route.params.projectId),
  base = '/cabinet/projects/' + pid + '/',
  api = '/projects/' + pid
const data = ref(null),
  me = ref(null),
  error = ref(''),
  modal = ref(''),
  taskContext = ref(null)
const section = computed(() => route.params.section),
  query = computed(() => route.query)
const versionList = computed(() => data.value?.versions || [])
const latest = computed(() =>
  versionList.value.filter((v, i, a) => a.findIndex((f) => f.file === v.file) === i),
)
const pending = computed(() => versionList.value.filter((v) => v.status === 'pending'))
const stage = computed(
  () =>
    data.value?.stages.find((s) => s.main) ||
    data.value?.stages.find((s) => s.percent !== 100) ||
    data.value?.stages.at(-1),
)
const canManage = computed(() => ['admin', 'manager'].includes(data.value?.project.role))
const manager = computed(() => data.value?.managers[0]?.name || 'Менеджер проекта')
let controller = new AbortController(),
  sequence = 0,
  timer,
  alive = true
async function refresh() {
  const seq = ++sequence
  try {
    const user = await cabinetApi('/me', { signal: controller.signal })
    const project = await cabinetApi(api, { signal: controller.signal })
    if (seq !== sequence || !alive) return
    me.value = user
    data.value = project
    if (modal.value === 'chat' && project.project.role !== 'client') {
      modal.value = ''
      if (canManage.value) await navigateTo(base + 'messages', { replace: true })
    }
    error.value = ''
    if (['manage', 'messages'].includes(section.value) && !canManage.value)
      await navigateTo(base + 'overview', { replace: true })
  } catch (e) {
    if (seq !== sequence || !alive) return
    if (e.status === 401) {
      data.value = null
      await navigateTo({ path: '/cabinet/login', query: { next: route.fullPath } }, { replace: true })
    } else {
      error.value = cabinetError(e)
      if (e.status === 404 || e.status === 403) data.value = null
    }
  }
}
async function save(path, body) {
  try {
    const result = await cabinetApi(api + path, {
      method: 'POST',
      headers: { 'X-CSRF-Token': me.value.csrf },
      body,
      signal: controller.signal,
    })
    await refresh()
    return result
  } catch (e) {
    if ([401, 403, 409].includes(e.status)) await refresh()
    throw e
  }
}
function filters(changes, replace = true) {
  const q = { ...route.query, ...changes }
  for (const k of Object.keys(q)) if (q[k] == null || q[k] === '') delete q[k]
  return router[replace ? 'replace' : 'push']({ path: route.path, query: q })
}
function chat(task = null) {
  if (canManage.value) return navigateTo(base + 'messages')
  if (data.value && data.value.project.role !== 'client') return
  taskContext.value = task
  modal.value = 'chat'
}
function visible() {
  if (!document.hidden) refresh()
}
watch(section, () => {
  modal.value = ''
  taskContext.value = null
})
watch(
  () => route.query.chat,
  (v) => {
    if (v) chat()
  },
  { immediate: true },
)
onMounted(() => {
  refresh()
  document.addEventListener('visibilitychange', visible)
  timer = setInterval(visible, 25000)
})
onBeforeUnmount(() => {
  alive = false
  controller.abort()
  clearInterval(timer)
  document.removeEventListener('visibilitychange', visible)
})
provide('cabinet', {
  data,
  me,
  section,
  query,
  pid,
  base,
  api,
  save,
  refresh,
  filters,
  latest,
  pending,
  stage,
  canManage,
  modal,
  chat,
  taskContext,
  manager,
})
useHead(() => ({
  title:
    (cabinetSections[section.value] || (section.value === 'messages' ? 'Сообщения' : 'Управление')) +
    ' · ' +
    (data.value?.project.name || 'Личный кабинет'),
}))
</script>
<template>
  <CabinetShell v-if="data"
    ><p v-if="error" role="alert">{{ error }} <button @click="refresh">Повторить</button></p>
    <CabinetOverview v-if="section === 'overview'" /><CabinetTasks
      v-else-if="section === 'tasks'" /><CabinetApprovals
      v-else-if="section === 'approvals'" /><CabinetFiles v-else-if="section === 'files'" /><CabinetInbox v-else-if="section === 'messages' && canManage" /><CabinetManage v-else-if="section === 'manage' && canManage" />
    <CabinetChat v-if="modal === 'chat'"
  /></CabinetShell>
  <main v-else class="cb-auth cb-panel">
    <CabinetBrand />
    <p>{{ error || 'Загружаем проект…' }}</p>
    <template v-if="error"
      ><button @click="refresh">Повторить</button>
      <NuxtLink to="/cabinet/login">Мои проекты</NuxtLink></template
    >
  </main>
</template>
