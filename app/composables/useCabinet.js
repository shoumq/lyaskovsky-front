export const cabinetSections = {
  overview: 'Обзор',
  tasks: 'Задачи',
  approvals: 'Согласования',
  files: 'Файлы',
}
export const taskStatus = { plan: 'В плане', work: 'В работе', done: 'Готово', cancelled: 'Отменена' }
export const fileStatus = {
  ready: 'Готов',
  pending: 'На согласовании',
  approved: 'Согласовано',
  revision: 'На доработке',
  superseded: 'Заменена',
}
export const cabinetDate = (date, style = 'short', year = false) =>
  date
    ? new Intl.DateTimeFormat('ru-RU', {
        day: 'numeric',
        month: style,
        ...(year ? { year: 'numeric' } : {}),
        timeZone: 'UTC',
      })
        .format(new Date(date))
        .replace(/\s*г\.$/, '')
        .replaceAll('.', '')
        .trim()
    : '—'
export const initials = (name) =>
  (name || '')
    .split(' ')
    .slice(0, 2)
    .map((word) => word[0])
    .join('')
export const cabinetError = (error) =>
  typeof error.data?.detail === 'string'
    ? error.data.detail
    : error.status === 422
      ? 'Проверьте поля формы'
      : 'Не удалось загрузить данные. Повторите попытку.'
export function cabinetApi(path, options = {}) {
  return $fetch('/api/cabinet' + path, {
    retry: 0,
    ...options,
    headers: { 'X-Cabinet-Request': '1', ...options.headers },
  })
}
export const useCabinet = () => inject('cabinet')
