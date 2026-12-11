<script setup>
import {
  LayoutGrid,
  SquareCheck,
  ShieldCheck,
  Folder,
  MessageCircle,
  Settings2,
  Layers,
  Bell,
  ChevronDown,
  Check,
  Menu,
} from 'lucide-vue-next'
const { data, me, base, section, pending, canManage, modal, chat, manager, save } = useCabinet()
const icons = {
  overview: LayoutGrid,
  tasks: SquareCheck,
  approvals: ShieldCheck,
  files: Folder,
  messages: MessageCircle,
  manage: Settings2,
}
const navigation = computed(() =>
  canManage.value
    ? { ...cabinetSections, messages: 'Сообщения', manage: 'Управление проектом' }
    : cabinetSections,
)
const canContact = computed(() => data.value.project.role === 'client' && data.value.managers.length > 0)
const nav = ref(false),
  error = ref('')
const route = useRoute()
const dropdown = ref('')
const top = ref(null)
const projectTrigger = ref(null)
const noticeTrigger = ref(null)
const profileTrigger = ref(null)
const profileId = useId()
const dropdownTriggers = { projects: projectTrigger, notices: noticeTrigger, profile: profileTrigger }
const projectsId = useId()
const noticesId = useId()
const noticeError = ref('')
const openingNotice = ref(null)
const unread = computed(() => data.value.notices.some((n) => !n.seen))
watch(section, () => (nav.value = false))
watch([() => route.fullPath, modal, nav], () => (dropdown.value = ''))
function dismissOutside(event) {
  if (!dropdown.value) return
  const panel = top.value?.querySelector('[data-dropdown="' + dropdown.value + '"]')
  if (!panel?.contains(event.target)) dropdown.value = ''
}
onMounted(() => document.addEventListener('pointerdown', dismissOutside))
onBeforeUnmount(() => document.removeEventListener('pointerdown', dismissOutside))

function toggleDropdown(name) {
  noticeError.value = ''
  error.value = ''
  dropdown.value = dropdown.value === name ? '' : name
}
function escapeDropdown(event) {
  if (!dropdown.value) return
  event.preventDefault()
  const trigger = dropdownTriggers[dropdown.value]
  dropdown.value = ''
  trigger.value?.focus()
}
function leaveDropdown(event) {
  if (dropdown.value && event.relatedTarget) {
    dismissOutside({ target: event.relatedTarget })
  }
}
function mobileChat() {
  nav.value = false
  chat()
}
async function logout() {
  try {
    await cabinetApi('/logout', { method: 'POST', headers: { 'X-CSRF-Token': me.value.csrf } })
    await navigateTo('/cabinet/login')
  } catch (e) {
    error.value = cabinetError(e)
  }
}
async function openNotice(n) {
  if (openingNotice.value !== null) return
  openingNotice.value = n.id
  noticeError.value = ''
  try {
    if (!n.seen) await save('/notices/' + n.id, {})
    dropdown.value = ''
    noticeTrigger.value?.focus()
    await navigateTo(base + n.target)
    if (n.target.includes('chat=1')) chat()
  } catch (e) {
    noticeError.value = cabinetError(e)
  } finally {
    openingNotice.value = null
  }
}
</script>
<template>
  <div class="cb-shell">
    <aside class="cb-side">
      <CabinetBrand />
      <nav aria-label="Разделы проекта">
        <NuxtLink
          v-for="(label, key) in navigation"
          :key="key"
          :to="base + key"
          :aria-current="section === key ? 'page' : undefined"
          ><component :is="icons[key]" />{{ label
          }}<span v-if="key === 'approvals' && pending.length" class="cb-count">{{
            pending.length
          }}</span></NuxtLink
        >
      </nav>
      <button v-if="canContact" class="cb-manager" aria-label="Написать менеджеру" @click="chat()">
        <span class="cb-avatar">{{ initials(manager) }}</span><span
          ><strong>{{ manager }}</strong
          ><small>Менеджер проекта</small></span
        ><MessageCircle />
      </button>
    </aside>
    <div class="cb-work">
      <header ref="top" class="cb-top" @keydown.esc="escapeDropdown" @focusout="leaveDropdown">
        <button class="cb-mobile cb-icon" aria-label="Меню" @click="nav = true"><Menu /></button>
        <div class="cb-dropdown cb-projects" data-dropdown="projects">
          <button ref="projectTrigger" class="cb-project" :aria-label="'Мои проекты · ' + data.project.name"
            :aria-expanded="dropdown === 'projects'" :aria-controls="projectsId" @click="toggleDropdown('projects')">
            <Layers aria-hidden="true" /><span>Мои проекты</span><small>/</small>
            <strong>{{ data.project.name }}</strong><ChevronDown aria-hidden="true" />
          </button>
          <div v-show="dropdown === 'projects'" :id="projectsId" class="cb-dropdown-panel">
            <p class="cb-dropdown-heading">Мои проекты</p>
            <ul class="cb-dropdown-list">
              <li v-for="p in me.projects" :key="p.id">
                <NuxtLink :to="'/cabinet/projects/' + p.id + '/overview'" :aria-current="p.id === data.project.id ? 'true' : undefined"
                  @click="dropdown = ''; projectTrigger?.focus()">
                  <span>{{ p.name }}</span><Check v-if="p.id === data.project.id" aria-hidden="true" />
                </NuxtLink>
              </li>
            </ul>
          </div>
        </div>
        <div class="cb-spacer" />
        <div class="cb-dropdown cb-notices" data-dropdown="notices">
          <button ref="noticeTrigger" class="cb-icon cb-bell" aria-label="Уведомления"
            :aria-expanded="dropdown === 'notices'" :aria-controls="noticesId" @click="toggleDropdown('notices')">
            <Bell aria-hidden="true" /><i v-if="unread" aria-hidden="true" />
          </button>
          <div v-show="dropdown === 'notices'" :id="noticesId" class="cb-dropdown-panel">
            <p class="cb-dropdown-heading">Уведомления</p>
            <p v-if="!data.notices.length" class="cb-dropdown-empty">Пока нет уведомлений.</p>
            <ul v-else class="cb-dropdown-list">
              <li v-for="n in data.notices" :key="n.id">
                <button :disabled="openingNotice !== null" @click="openNotice(n)">
                  <span>{{ n.seen ? '' : '• ' }}{{ n.body }}</span>
                </button>
              </li>
            </ul>
            <p v-if="noticeError" role="alert" class="cb-dropdown-empty">{{ noticeError }}</p>
          </div>
        </div>
        <div class="cb-dropdown cb-account" data-dropdown="profile">
          <button ref="profileTrigger" class="cb-profile" :aria-label="'Профиль · ' + me.name"
            :aria-expanded="dropdown === 'profile'" :aria-controls="profileId" @click="toggleDropdown('profile')">
            <span class="cb-avatar" aria-hidden="true">{{ initials(me.name) }}</span>
          </button>
          <div v-show="dropdown === 'profile'" :id="profileId" class="cb-dropdown-panel">
            <div class="cb-dropdown-account">
              <strong>{{ me.name }}</strong>
              <span>{{ me.email }}</span>
            </div>
            <ul class="cb-dropdown-list">
              <li v-if="canManage">
                <NuxtLink :to="base + 'manage'" @click="dropdown = ''; profileTrigger?.focus()">
                  Управление проектом
                </NuxtLink>
              </li>
              <li><button @click="logout">Выйти</button></li>
            </ul>
            <p v-if="error" role="alert" class="cb-dropdown-empty">{{ error }}</p>
          </div>
        </div>
      </header>
      <main class="cb-content"><slot /></main>
    </div>
    <CabinetModal v-if="nav" title="Разделы проекта" @close="nav = false"
      ><nav class="cb-menu">
        <NuxtLink
          v-for="(label, key) in navigation"
          :key="key"
          :to="base + key"
          :aria-current="section === key ? 'page' : undefined"
          @click="nav = false"
          ><component :is="icons[key]" />{{ label }}</NuxtLink
        ><button v-if="canContact" @click="mobileChat"><MessageCircle /> Написать менеджеру</button>
      </nav></CabinetModal
    >
  </div>
</template>
