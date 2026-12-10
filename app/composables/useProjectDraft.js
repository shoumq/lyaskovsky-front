export const projectMessageLimit = 1500

export function useProjectDraft() {
  const message = useState('project-message', () => '')
  const transfer = useState('project-message-transfer', () => 0)

  async function openContact(text) {
    if (text !== undefined) {
      message.value = text
      transfer.value += 1
    }
    await navigateTo('/#contact')
    await nextTick()
    const field = document.getElementById('contact-message')
    field?.scrollIntoView({ block: 'center' })
    field?.focus({ preventScroll: true })
  }

  return { message, transfer, openContact }
}
