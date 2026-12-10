export function useContactAvailability() {
  const apiReady = useState('contact-api-ready', () => false)

  async function checkAvailability() {
    try {
      const response = await fetch('/api/health', {
        cache: 'no-store',
        signal: AbortSignal.timeout(1700)
      })
      if (!response.ok) return
      const health = await response.json()
      apiReady.value = health.service === 'lyaskovsky-contact' && health.ready === true
    } catch {
      // Static hosting and connection failures both use the email workflow.
    }
  }

  return { apiReady, checkAvailability }
}
