import { ref } from 'vue'

export const playbackDiagnosticsKey = 'familyhub-playback-diagnostics-enabled'

export function createPlaybackDiagnosticsPreference(getStorage, events) {
  const enabled = ref(false)
  const storageError = ref(false)

  function refresh() {
    try {
      enabled.value = getStorage().getItem(playbackDiagnosticsKey) === 'true'
      storageError.value = false
    } catch (cause) {
      enabled.value = false
      storageError.value = true
      console.warn('Could not load playback diagnostics preference.', cause)
    }
  }

  function setEnabled(value) {
    try {
      getStorage().setItem(playbackDiagnosticsKey, value ? 'true' : 'false')
      enabled.value = value
      storageError.value = false
    } catch (cause) {
      enabled.value = false
      storageError.value = true
      console.warn('Could not save playback diagnostics preference.', cause)
    }
  }

  refresh()
  events.addEventListener('storage', event => {
    if (event.key === playbackDiagnosticsKey || event.key === null) refresh()
  })
  return { enabled, storageError, setEnabled }
}

export const playbackDiagnostics = createPlaybackDiagnosticsPreference(() => window.localStorage, window)
