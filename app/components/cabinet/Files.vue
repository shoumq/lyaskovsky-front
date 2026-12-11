<script setup>
import { Search, ChevronRight, Download, Ellipsis, List, LayoutGrid } from 'lucide-vue-next'
const { data, latest, base, api, query, filters } = useCabinet()
const categories = ['Дизайн', 'Документы', 'Отчёты']
const filtered = computed(() =>
  latest.value.filter(
    (v) =>
      (!query.value.category || v.category === query.value.category) &&
      v.name.toLowerCase().includes((query.value.q || '').toLowerCase()),
  ),
)
const selected = computed(() => data.value.versions.find((v) => String(v.id) === query.value.version))
const uri = (v) => '/api/cabinet' + api + '/versions/' + v.id
const history = computed(() => data.value.versions.filter((v) => v.file === selected.value?.file))
</script>
<template>
  <div class="cb-heading">
    <h1>Файлы</h1>
    <label class="cb-search cb-file-search cb-right"
      ><Search /><input
        aria-label="Поиск файлов"
        placeholder="Поиск файлов"
        :value="query.q"
        @input="filters({ q: $event.target.value })"
    /></label>
  </div>
  <div class="cb-folders">
    <button
      v-for="cat in categories"
      :aria-pressed="query.category === cat"
      @click="filters({ category: query.category === cat ? null : cat })"
    >
      <span class="cb-folder" aria-hidden="true"><i /></span><strong>{{ cat }}</strong
      ><ChevronRight />
    </button>
  </div>
  <section class="cb-panel cb-files">
    <header>
      <h2>{{ query.category || 'Все файлы' }}</h2>
      <div class="cb-toggle">
        <button
          aria-label="Список"
          :aria-pressed="query.view !== 'grid'"
          @click="filters({ view: null })"
        >
          <List /></button
        ><button
          aria-label="Сетка"
          :aria-pressed="query.view === 'grid'"
          @click="filters({ view: 'grid' })"
        >
          <LayoutGrid />
        </button>
      </div>
    </header>
    <div v-if="query.view !== 'grid'" class="cb-file-row cb-colhead">
      <span>Название</span><span>Версия</span><span>Статус</span><span>Обновлено</span>
    </div>
    <div :class="{ 'cb-file-grid': query.view === 'grid' }">
      <div v-for="v in filtered" class="cb-file-row">
        <button class="cb-file-name" @click="filters({ version: v.id }, false)">
          <CabinetFileIcon :design="v.category === 'Дизайн'" />{{ v.name }}</button
        ><span>{{ v.label }}</span>
        <div>
          <NuxtLink
            v-if="v.status === 'pending'"
            class="cb-tag pending"
            :to="{ path: base + 'approvals', query: { version: v.id } }"
            >{{ fileStatus[v.status] }}</NuxtLink><span v-else class="cb-tag" :class="v.status">{{
            fileStatus[v.status]
          }}</span>
        </div>
        <span>{{ cabinetDate(v.updated, 'short', true) }}</span><a
          class="cb-icon"
          :href="uri(v) + '?download=true'"
          :aria-label="'Скачать ' + v.name"
          ><Download /></a
        ><button
          class="cb-icon"
          :aria-label="'История версий · ' + v.name"
          @click="filters({ version: v.id, history: '1' }, false)"
        >
          <Ellipsis />
        </button>
      </div>
    </div>
    <p v-if="!filtered.length" class="cb-empty">Файлы не найдены.</p>
  </section>
  <p v-if="query.version && !selected" role="status">
    Материал недоступен. <button @click="filters({ version: null, history: null })">К файлам</button>
  </p>
  <CabinetModal v-if="selected" :title="selected.name" @close="filters({ version: null, history: null })"
    ><div class="cb-stack">
      <p>{{ selected.label }} · {{ fileStatus[selected.status] }}</p>
      <template v-if="!query.history"
        ><CabinetMaterial :key="selected.id" :src="uri(selected)" :material="selected" />
        <p>{{ selected.description }}</p>
        <NuxtLink
          v-if="selected.assignee"
          class="cb-link"
          :to="{ path: base + 'approvals', query: { version: selected.id } }"
          >Перейти к согласованию</NuxtLink
        ><a class="cb-btn" :href="uri(selected) + '?download=true'"
          ><Download />Скачать версию</a
        ></template
      >
      <h3>История версий</h3>
      <button v-for="v in history" @click="filters({ version: v.id, history: null })">
        {{ v.label }} · {{ cabinetDate(v.updated) }} · {{ fileStatus[v.status] }}
      </button>
    </div></CabinetModal
  >
</template>
