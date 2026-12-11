<script setup>
const { data, api, me, save, refresh } = useCabinet()
const tab = ref('Сроки'),
  tabs = computed(() => [
    'Сроки',
    'Этапы',
    'Задачи',
    'Яндекс Трекер',
    'Команда',
    'Материалы',
    ...(me.value.admin ? ['Доступ', 'Проекты'] : []),
  ])
const form = ref({}),
  members = ref([]),
  error = ref(''),
  notice = ref(''),
  busy = ref(false),
  upload = ref(null)
const selectId = ref('')
const options = computed(
  () =>
    ({
      Этапы: data.value.stages,
      Задачи: data.value.tasks,
      Материалы: data.value.versions.filter((v, i, a) => a.findIndex((x) => x.file === v.file) === i),
    })[tab.value] || [],
)
async function loadMembers() {
  members.value = await cabinetApi(api + '/members')
}
function reset() {
  error.value = ''
  notice.value = ''
  upload.value = null
  const selected = options.value.find((o) => String(o.id) === selectId.value)
  const project = data.value.project
  const defaults = {
    Сроки: { release: project.release, forecast: project.forecast || '' },
    Этапы: { name: '', start: data.value.today, end: data.value.today, main: false },
    Задачи: {
      title: '',
      result: '',
      stage: data.value.stages[0]?.id,
      person: null,
      due: data.value.today,
      status: 'plan',
      critical: false,
    },
    Материалы: {
      file: selected?.file || null,
      name: selected?.name || '',
      category: selected?.category || 'Дизайн',
      task: selected?.task || null,
      label: '',
      description: '',
      assignee: null,
      due: '',
    },
    Доступ: { email: '', name: '', role: 'client' },
    Проекты: { name: '', release: project.release },
    Команда: { name: '', title: '', area: '' },
  }
  form.value = { ...defaults[tab.value], ...(selected && tab.value !== 'Материалы' ? selected : {}) }
}
watch(
  tab,
  () => {
    selectId.value = ''
    reset()
  },
  { immediate: true },
)
watch(selectId, reset)
onMounted(() => loadMembers().catch((e) => (error.value = cabinetError(e))))
async function submit() {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const f = { ...form.value }
    if (tab.value === 'Материалы') {
      if (!upload.value || upload.value.size > 5 * 1024 * 1024)
        throw new Error('Выберите PDF или PNG до 5 МБ')
      f.content = await new Promise((resolve, reject) => {
        const reader = new FileReader()
        reader.onload = () => resolve(reader.result.split(',')[1])
        reader.onerror = reject
        reader.readAsDataURL(upload.value)
      })
      f.due = f.due || null
    }
    if (tab.value === 'Задачи' && f.tracker_key) f.due = f.due || null
    if (tab.value === 'Сроки') f.forecast = f.forecast || null
    if (tab.value === 'Проекты') {
      const project = await cabinetApi('/projects', {
        method: 'POST',
        headers: { 'X-CSRF-Token': me.value.csrf },
        body: f,
      })
      await navigateTo('/cabinet/projects/' + project.id + '/manage')
      return
    }
    const path = {
      Сроки: 'schedule',
      Этапы: 'stages',
      Задачи: 'tasks',
      Материалы: 'versions',
      Доступ: 'members',
      Команда: 'people',
    }[tab.value]
    await save('/' + path, f)
    if (tab.value === 'Доступ') await loadMembers()
    notice.value = 'Изменения сохранены'
  } catch (e) {
    error.value = e.data ? cabinetError(e) : e.message
  } finally {
    busy.value = false
  }
}
</script>
<template>
  <div class="cb-heading"><h1>Управление проектом</h1></div>
  <div class="cb-tabs">
    <button v-for="t in tabs" :aria-pressed="tab === t" @click="tab = t">{{ t }}</button>
  </div>
  <CabinetTracker v-if="tab === 'Яндекс Трекер'" />
  <section v-else class="cb-panel cb-editor">
    <form :key="tab" @submit.prevent="submit">
      <label v-if="['Этапы', 'Задачи', 'Материалы'].includes(tab)"
        >Запись<select v-model="selectId">
          <option value="">Создать новую</option>
          <option v-for="o in options" :value="String(o.id)">
            {{ o.title || o.name }} {{ o.label || '' }}
          </option>
        </select></label
      >
      <label v-if="'name' in form"
        >{{ ['Доступ', 'Команда'].includes(tab) ? 'Имя' : 'Название'
        }}<input v-model="form.name" :readonly="tab === 'Материалы' && !!form.file" required
      /></label>
      <label v-if="'title' in form"
        >{{ tab === 'Команда' ? 'Роль специалиста' : 'Задача' }}<input v-model="form.title" :readonly="!!form.tracker_key" required
      /></label>
      <label v-if="'area' in form">Зона ответственности<input v-model="form.area" required /></label>
      <label v-if="'result' in form"
        >Ожидаемый результат<textarea v-model="form.result" :required="!form.tracker_key" />
      </label>
      <label v-if="'release' in form"
        >Согласованный релиз<input v-model="form.release" type="date" required
      /></label>
      <label v-if="'forecast' in form"
        >Прогноз релиза<input v-model="form.forecast" type="date"
      /></label>
      <template v-if="tab === 'Этапы'"
        ><label>Начало<input v-model="form.start" type="date" required /></label
        ><label>Окончание<input v-model="form.end" type="date" required /></label
        ><label><input v-model="form.main" type="checkbox" /> Основной этап</label></template
      >
      <template v-if="tab === 'Задачи'"
        ><label
          >Этап<select v-model="form.stage" required>
            <option v-for="s in data.stages" :value="s.id">{{ s.name }}</option>
          </select></label
        ><p v-if="form.tracker_key">Трекер · {{ form.tracker_key }} · {{ form.tracker_assignee || 'Исполнитель не назначен' }}</p><label v-else
          >Исполнитель<select v-model="form.person">
            <option :value="null">Не назначен</option>
            <option v-for="p in data.team" :value="p.id">{{ p.name }}</option>
          </select></label
        ><label
          >Статус<select v-model="form.status" aria-label="Статус" :disabled="!!form.tracker_key">
            <option v-for="(s, k) in taskStatus" :value="k">{{ s }}</option>
          </select></label
        ><label><input v-model="form.critical" type="checkbox" /> Критическая задача</label></template
      >
      <template v-if="tab === 'Материалы'"
        ><label
          >Категория<select v-model="form.category" :disabled="!!form.file">
            <option v-for="c in ['Дизайн', 'Документы', 'Отчёты']">{{ c }}</option>
          </select></label
        ><label
          >Связанная задача<select v-model="form.task" :disabled="!!form.file">
            <option :value="null">Без задачи</option>
            <option v-for="t in data.tasks" :value="t.id">{{ t.title }}</option>
          </select></label
        ><label>Версия<input v-model="form.label" required /></label
        ><label>Что изменилось<textarea v-model="form.description" required /></label
        ><label
          >Экспорт PDF или PNG<input
            type="file"
            accept="application/pdf,image/png"
            required
            @change="upload = $event.target.files[0]" /></label
        ><label
          >Запросить решение<select v-model="form.assignee">
            <option :value="null">Без согласования</option>
            <option v-for="m in members.filter((m) => m.role === 'client')" :value="m.id">
              {{ m.name }}
            </option>
          </select></label
        ></template
      >
      <label v-if="tab === 'Задачи' || (tab === 'Материалы' && form.assignee)"
        >Срок<input v-model="form.due" type="date" :readonly="!!form.tracker_key" :required="!form.tracker_key"
      /></label>
      <template v-if="tab === 'Доступ'"
        ><label>Почта<input v-model="form.email" type="email" required /></label
        ><label
          >Права<select v-model="form.role">
            <option value="client">Представитель</option>
            <option value="viewer">Наблюдатель</option>
            <option value="manager">Менеджер</option>
            <option value="revoke">Отозвать доступ</option>
          </select></label
        >
        <div v-for="m in members">{{ m.name }} · {{ m.email }} · {{ m.role }}</div></template
      >
      <button class="cb-primary" :disabled="busy">
        {{ tab === 'Материалы' ? 'Опубликовать' : 'Сохранить' }}
      </button>
      <p v-if="notice" role="status">{{ notice }}</p>
      <p v-if="error" role="alert">{{ error }}</p>
    </form>
  </section>
</template>
