export function useContactAvailability() {
  const apiStatus = useState('contact-api-status', () => 'checking')
  const apiReady = computed(() => apiStatus.value === 'ready')

  async function checkAvailability() {
    try {
      const response = await fetch('/api/health', {
        cache: 'no-store',
        signal: AbortSignal.timeout(1700)
      })
      const health = response.ok ? await response.json() : null
      apiStatus.value = health?.service === 'lyaskovsky-contact' && health.ready === true
        ? 'ready'
        : 'unavailable'
    } catch {
      apiStatus.value = 'unavailable'
    }
  }

  return { apiReady, apiStatus, checkAvailability }
}
