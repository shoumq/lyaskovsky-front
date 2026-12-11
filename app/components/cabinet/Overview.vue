<script setup>
import { Download, ClipboardCheck, ChartGantt, List, Check, ArrowUpRight } from 'lucide-vue-next'
const { data, stage, base, api, pending, query } = useCabinet()
const mobile = ref(false),
  mode = ref('')
onMounted(() => {
  mobile.value = matchMedia('(max-width:760px)').matches
})
const graph = computed(() => (mode.value ? mode.value === 'graph' : !mobile.value))
const g = computed(() => data.value.progress)
const day = (s) => Date.parse(s) / 86400000
const bounds = computed(() => {
  const a = data.value.stages
  const from = Math.min(...a.map((s) => day(s.start))),
    to = Math.max(...a.map((s) => day(s.end))) + 1
  return { from, span: Math.max(1, to - from) }
})
const pos = (date) => (100 * (day(date) - bounds.value.from)) / bounds.value.span
const ticks = computed(() => {
  if (!data.value.stages.length) return []
  const { from, span } = bounds.value,
    step = Math.max(7, Math.ceil(span / 10 / 7) * 7)
  const first = from + ((8 - new Date(from * 86400000).getUTCDay()) % 7)
  const result = []
  for (let i = first; i < from + span; i += step)
    result.push({ left: ((i - from) / span) * 100, label: cabinetDate(new Date(i * 86400000)) })
  return result
})
const status = computed(() =>
  g.value.percent === 100 ? 'Завершён' : data.value.risk ? 'Есть риск' : '',
)
const stageLink = (s) => ({
  path: base + 'tasks',
  query: { stage: s.id, status: s.percent === 100 ? 'all' : 'open' },
})
</script>
<template>
  <div class="cb-heading">
    <h1>Обзор проекта</h1>
    <span v-if="status" class="cb-status" :class="{ risk: status === 'Есть риск' }">{{ status }}</span
    ><a class="cb-btn cb-right" :href="'/api/cabinet' + api + '/report'" download
      ><Download />Скачать отчёт</a
    >
  </div>
  <div class="cb-overview-grid" :class="{ 'has-reviews': pending.length }">
    <section class="cb-panel cb-progress-card">
      <h2>Общий прогресс</h2>
      <div class="cb-progress-readout">
        <div class="cb-progress-ring" :style="{ '--completion': (g.percent ?? 0) + '%' }">
          <strong>{{ g.percent == null ? '—' : g.percent + '%' }}</strong>
        </div>
        <div class="cb-progress-caption">
          <strong>{{ g.total ? g.done + ' из ' + g.total + ' задач' : 'План формируется' }}</strong>
          <span v-if="g.total">выполнено</span>
        </div>
      </div>
    </section>
    <section class="cb-panel cb-schedule-card">
      <h2>Этап и релиз</h2>
      <dl>
        <div><dt>Текущий этап</dt><dd>{{ stage?.name || 'План формируется' }}</dd></div>
        <div><dt>Дата релиза</dt><dd>{{ cabinetDate(data.project.release, 'short', true) }}</dd></div>
      </dl>
      <p v-if="data.risk" class="cb-risk">
        {{ data.risk }} · Прогноз
        {{ data.project.forecast ? cabinetDate(data.project.forecast) : 'уточняется' }}
      </p>
    </section>
    <NuxtLink v-if="pending.length" class="cb-panel cb-review-card" :to="base + 'approvals'">
      <header><span class="cb-review-icon"><ClipboardCheck aria-hidden="true" /></span><ArrowUpRight aria-hidden="true" /></header>
      <div>
        <strong>{{ pending.length }}</strong>
        <span>На согласовании</span>
      </div>
    </NuxtLink>
  </div>
  <section class="cb-panel cb-timeline">
    <header>
      <h2>Этапы разработки</h2>
      <div class="cb-toggle">
        <button aria-label="График" :aria-pressed="graph" @click="mode = 'graph'"><ChartGantt aria-hidden="true" /><span>График</span></button
        ><button aria-label="Список" :aria-pressed="!graph" @click="mode = 'list'"><List aria-hidden="true" /><span>Список</span></button>
      </div>
    </header>
    <p v-if="!data.stages.length">План формируется</p>
    <div v-else class="cb-chart-scroll">
      <div :class="['cb-timeline-body', { graph }]">
        <div v-if="graph" class="cb-calendar">
          <span v-for="tick in ticks" :key="tick.left" :style="{ left: tick.left + '%' }">{{
            tick.label
          }}</span>
        </div>
        <NuxtLink
          v-for="s in data.stages"
          :key="s.id"
          class="cb-stage"
          :class="{ highlight: String(s.id) === query.stage }"
          :to="stageLink(s)"
        >
          <span class="cb-stage-label"
            ><i :class="{ complete: s.percent === 100, active: s.main }"
              ><Check v-if="s.percent === 100" /></i
            ><strong>{{ s.name }}</strong
            ><small>{{ s.percent === null ? '—' : s.percent + '%' }}</small></span
          >
          <div v-if="graph" class="cb-stage-area">
            <b v-for="tick in ticks" class="cb-grid-line" :style="{ left: tick.left + '%' }" />
            <div
              class="cb-stage-bar"
              :class="{ complete: s.percent === 100, active: s.main }"
              :style="{
                left: pos(s.start) + '%',
                width: ((day(s.end) - day(s.start) + 1) / bounds.span) * 100 + '%',
              }"
            >
              <i :style="{ width: (s.percent || 0) + '%' }" />
            </div>
            <i
              v-if="s.main && pos(data.today) >= 0 && pos(data.today) <= 100"
              class="cb-day-dot"
              :style="{ left: pos(data.today) + '%' }"
            />
          </div>
          <span v-else>{{ cabinetDate(s.start) }} — {{ cabinetDate(s.end) }}</span></NuxtLink
        >
        <div v-if="graph && pos(data.today) >= 0 && pos(data.today) <= 100" class="cb-today">
          <i :style="{ left: pos(data.today) + '%' }"><span>Сегодня</span></i>
        </div>
      </div>
    </div>
  </section>
</template>
