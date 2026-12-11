<script setup>
import { Calendar, Search, ChevronRight, SlidersHorizontal, MessageCircle } from 'lucide-vue-next'
const { data, query, filters, stage, latest, base, chat } = useCabinet()
const person = (task) => task.tracker_assignee || data.value.team.find(p => p.id === task.person)?.name || 'Не назначен'
const assignees = computed(() => [...new Set(data.value.tasks.filter(t => t.tracker_assignee).map(t => t.tracker_assignee))].sort())
function matchesPerson(task) {
  const filter = query.value.person
  return !filter || String(task.person) === filter || (task.tracker_assignee && 'tracker:' + task.tracker_assignee === filter)
}
const stageFilter = computed(() => query.value.stage ?? String(stage.value?.id || 'all'))
const status = computed(() => query.value.status || 'open')
const filtered = computed(() =>
  data.value.tasks.filter(
    (t) =>
      (stageFilter.value === 'all' || String(t.stage) === stageFilter.value) &&
      (status.value === 'all' ||
        (status.value === 'open' ? t.status !== 'done' : t.status === status.value)) &&
      matchesPerson(t) &&
      [t.title, t.tracker_key].some(value => value?.toLowerCase().includes((query.value.q || '').toLowerCase())),
  ),
)
const selected = computed(() => data.value.tasks.find((t) => String(t.id) === query.value.task))
const related = computed(() => latest.value.filter((v) => v.task === selected.value?.id))
const extra = ref(Boolean(query.value.person))
function reset() {
  filters({ q: null, stage: 'all', status: 'all', person: null })
}
</script>
<template>
  <div class="cb-heading">
    <h1>Задачи</h1>
    <span class="cb-total">{{ data.progress.total }}</span>
  </div>
  <section v-if="stage" class="cb-stage-summary cb-panel">
    <div>
      <small>ТЕКУЩИЙ ЭТАП</small>
      <h2>{{ stage.name }}</h2>
    </div>
    <div class="cb-stage-progress">
      <span>{{ stage.total ? stage.done + ' из ' + stage.total + ' задач' : 'План формируется' }}</span>
      <div v-if="stage.total">
        <div class="cb-track"><i :style="{ width: stage.percent + '%' }" /></div>
        {{ stage.percent ?? '—' }}%
      </div>
    </div>
    <span><Calendar /> До {{ cabinetDate(stage.end, 'long') }}</span>
  </section>
  <section class="cb-panel cb-tasks">
    <div class="cb-filters">
      <label class="cb-search"
        ><Search /><input
          aria-label="Поиск задач"
          placeholder="Поиск задач"
          :value="query.q"
          @input="filters({ q: $event.target.value })"
      /></label>
      <select aria-label="Этап" :value="stageFilter" @change="filters({ stage: $event.target.value })">
        <option value="all">Все этапы</option>
        <option v-for="s in data.stages" :key="s.id" :value="s.id">{{ s.name }}</option>
      </select>
      <select aria-label="Статус" :value="status" @change="filters({ status: $event.target.value })">
        <option value="open">Открытые</option>
        <option value="all">Все статусы</option>
        <option v-for="(label, key) in taskStatus" v-show="key !== 'cancelled'" :value="key">
          {{ label }}
        </option></select
      ><button class="cb-icon" aria-label="Фильтр по исполнителю" @click="extra = !extra">
        <SlidersHorizontal /></button
      ><button class="cb-link" @click="reset">Сбросить</button>
    </div>
    <select
      v-if="extra"
      aria-label="Исполнитель"
      :value="query.person || ''"
      @change="filters({ person: $event.target.value })"
    >
      <option value="">Все исполнители</option>
      <option v-for="p in data.team" :key="p.id" :value="p.id">{{ p.name }}</option>
      <option v-for="name in assignees" :key="name" :value="'tracker:' + name">{{ name }} · Яндекс Трекер</option>
    </select>
    <div class="cb-task-row cb-colhead">
      <span>Задача</span><span>Статус</span><span>Исполнитель</span><span>Срок</span>
    </div>
    <button
      v-for="t in filtered"
      :key="t.id"
      class="cb-task-row"
      @click="filters({ task: t.id }, false)"
    >
      <strong>{{ t.title }}</strong><span
        ><i class="cb-tag" :class="t.status">{{ taskStatus[t.status] }}</i></span
      ><span class="cb-person"
        ><i class="cb-avatar">{{ initials(person(t)) }}</i
        >{{ person(t) }}</span
      ><span :class="{ 'cb-risk': t.late }"
        >{{ cabinetDate(t.due) }}<small v-if="t.late">Просрочена</small></span
      ><ChevronRight />
    </button>
    <p v-if="!filtered.length" class="cb-empty">Задач по выбранным условиям нет.</p>
  </section>
  <CabinetModal v-if="selected" :title="selected.title" drawer @close="filters({ task: null })"
    ><div class="cb-stack">
      <i class="cb-tag" :class="selected.status">{{ taskStatus[selected.status] }}</i>
      <p v-if="selected.tracker_key">Яндекс Трекер · {{ selected.tracker_key }}</p>
      <template v-if="selected.result">
        <h3>Ожидаемый результат</h3>
        <p>{{ selected.result }}</p>
      </template>
      <p>Исполнитель · {{ person(selected) }}</p>
      <p>Срок · {{ cabinetDate(selected.due, 'long') }}</p>
      <NuxtLink
        v-for="v in related"
        class="cb-link"
        :to="{ path: base + (v.assignee ? 'approvals' : 'files'), query: { version: v.id } }"
        >{{ v.name }} {{ v.label }}</NuxtLink
      ><button v-if="data.project.role === 'client' && data.managers.length" @click="chat(selected)">
        <MessageCircle />Задать вопрос менеджеру
      </button>
    </div></CabinetModal
  >
</template>
