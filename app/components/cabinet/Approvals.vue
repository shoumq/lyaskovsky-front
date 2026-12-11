<script setup>
import { Download, Check, Clock, ArrowLeft } from 'lucide-vue-next'
const { data, me, query, filters, api, save, pending } = useCabinet()
const tabs = { pending: 'Ждут решения', revision: 'На доработке', history: 'История' }
const all = computed(() => data.value.versions.filter((v) => v.assignee))
const selected = computed(() => all.value.find((v) => String(v.id) === query.value.version))
const tab = computed(
  () =>
    query.value.tab ||
    (selected.value
      ? ['pending', 'revision'].includes(selected.value.status)
        ? selected.value.status
        : 'history'
      : 'pending'),
)
const queue = computed(() =>
  all.value.filter((v) => (tab.value === 'history' ? v.status !== 'pending' : v.status === tab.value)),
)
const item = computed(() => (query.value.version ? selected.value : queue.value[0]))
const comments = reactive({}),
  confirm = ref(null),
  busy = ref(false),
  error = ref(''),
  success = ref('')
const allowed = computed(
  () =>
    item.value?.status === 'pending' &&
    data.value.project.role === 'client' &&
    item.value.assignee === me.value.id,
)
const newer = computed(
  () => item.value && all.value.find((v) => v.file === item.value.file && v.id > item.value.id),
)
const uri = computed(() => '/api/cabinet' + api + '/versions/' + item.value?.id)
function select(v) {
  pick({ version: v.id, tab: null }, false)
}
function pick(changes, replace = true) {
  error.value = ''
  success.value = ''
  filters(changes, replace)
}
async function decide(status, vid) {
  if (busy.value) return
  if (status === 'revision' && (comments[vid] || '').trim().length < 5) {
    error.value = 'Опишите, что нужно изменить (от 5 символов).'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await save('/versions/' + vid + '/decision', { status, comment: comments[vid] || '' })
    success.value = status === 'approved' ? 'Версия согласована' : 'Комментарий передан команде'
    delete comments[vid]
    await filters({ version: vid, tab: status === 'approved' ? 'history' : 'revision' })
  } catch (e) {
    if (e.status === 409) await filters({ version: vid, tab: null })
    error.value = cabinetError(e)
  } finally {
    busy.value = false
    confirm.value = null
  }
}
</script>
<template>
  <div class="cb-heading"><h1>Согласования</h1></div>
  <div class="cb-tabs">
    <button
      v-for="(label, key) in tabs"
      :aria-pressed="tab === key"
      @click="pick({ tab: key, version: null })"
    >
      {{ label }} <b v-if="key === 'pending' && pending.length" class="cb-count">{{ pending.length }}</b>
    </button>
  </div>
  <div class="cb-approvals" :class="{ 'detail-open': query.version }">
    <div class="cb-queue">
      <button v-for="v in queue" :key="v.id" :aria-pressed="v.id === item?.id" @click="select(v)">
        <CabinetFileIcon :design="v.category === 'Дизайн'" /><span
          ><strong>{{ v.name }}</strong
          ><small>{{ v.label }} · До {{ cabinetDate(v.due, 'long') }}</small></span
        >
      </button>
      <p v-if="!queue.length">Материалов в этой очереди нет.</p>
    </div>
    <p v-if="query.version && !selected">
      Материал недоступен. <button @click="pick({ version: null })">К очереди</button>
    </p>
    <section v-if="item" class="cb-panel cb-detail">
      <button v-if="query.version" class="cb-mobile" @click="filters({ version: null })">
        <ArrowLeft />К очереди
      </button>
      <header>
        <h2>{{ item.name }}</h2>
        <i class="cb-tag">{{ item.label }}</i><a
          class="cb-btn cb-icon cb-right"
          :href="uri + '?download=true'"
          aria-label="Скачать версию"
          ><Download
        /></a>
      </header>
      <div class="cb-byline">
        <span class="cb-avatar">{{ initials(item.author) }}</span><strong>{{ item.author }}</strong
        ><span><Clock />До {{ cabinetDate(item.due, 'long') }}</span>
      </div>
      <CabinetMaterial :key="item.id" :src="uri" :material="item" />
      <p>{{ item.description }}</p>
      <template v-if="allowed">
        <textarea
          v-model="comments[item.id]"
          @focus="!query.version && filters({ version: item.id })"
          aria-label="Комментарий к макету"
          placeholder="Комментарий к макету"
          rows="1"
        />
        <div class="cb-actions">
          <button :disabled="busy" @click="decide('revision', item.id)">Нужны правки</button
          ><button
            class="cb-primary"
            :disabled="busy"
            @click="confirm = { id: item.id, name: item.name, label: item.label }"
          >
            <Check />Согласовать
          </button>
        </div></template
      >
      <div v-else class="cb-stack">
        <span class="cb-tag" :class="item.status">{{ fileStatus[item.status] }}</span><span
          v-if="item.actor"
          >{{ item.actor }} · {{ cabinetDate(item.decided, 'long', true) }}</span
        >
        <p v-if="item.comment">{{ item.comment }}</p>
        <p v-if="comments[item.id]">Черновик · {{ comments[item.id] }}</p>
        <button v-if="newer" @click="select(newer)">Открыть {{ newer.label }}</button>
      </div>
      <p role="alert" v-if="error">{{ error }}</p>
      <p role="status" v-if="success">{{ success }}</p>
    </section>
  </div>
  <CabinetModal v-if="confirm" title="Согласовать версию?" @close="confirm = null"
    ><p>{{ confirm.name }} · {{ confirm.label }}</p>
    <div class="cb-actions">
      <button @click="confirm = null">Отмена</button
      ><button class="cb-primary" :disabled="busy" @click="decide('approved', confirm.id)">
        Подтвердить
      </button>
    </div></CabinetModal
  >
</template>
