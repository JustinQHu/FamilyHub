import { ref } from 'vue'
import { useCompletedListStore } from '@/stores/CompletedList'
import { useSpinListStore } from '@/stores/SpinList'
import { useTodoListStore } from '@/stores/TodoList'
import { FEATURE_FLAGS, isPlannerPersistenceEnabled } from '../../functions/_lib/feature-flags.js'

async function readResponse(response) {
  let result
  try {
    result = await response.json()
  } catch {
    throw new Error('The server returned an invalid response.')
  }

  if (!response.ok) {
    const error = new Error(result.error || `Request failed with status ${response.status}.`)
    error.status = response.status
    error.conflict = result.conflict === true
    if (response.status === 401) window.location.replace('/planner/')
    throw error
  }
  return result
}

export function usePlannerSync(options = {}) {
  const todoListStore = useTodoListStore()
  const completedListStore = useCompletedListStore()
  const spinListStore = useSpinListStore()
  const isReady = ref(false)
  const status = ref('loading')
  const errorMessage = ref('')
  const hasConflict = ref(false)
  const revision = ref(null)
  const persistenceEnabled = isPlannerPersistenceEnabled()
  const familyHeaders = () => options.familyId?.() ? { 'X-Family-ID': options.familyId() } : {}

  let saveTimer
  let isSaving = false
  let saveAgain = false
  let isSubscribed = false

  const setError = (error) => {
    status.value = 'error'
    errorMessage.value = error instanceof Error ? error.message : 'Could not sync planner data.'
    hasConflict.value = error?.conflict === true
  }

  const applyState = (state) => {
    if (!Array.isArray(state?.pendingItems) || !Array.isArray(state?.completedItems)) {
      throw new Error('The server returned planner data in an unsupported format.')
    }

    todoListStore.$patch({
      items: state.pendingItems.map(({ name, count }) => ({ name, count }))
    })
    completedListStore.$patch({
      items: state.completedItems.map(({ name, count }) => ({ name, count }))
    })
    spinListStore.selectItem(
      state.selectedItem
        ? todoListStore.items.find(({ name }) => name === state.selectedItem) ?? null
        : null
    )
    revision.value = state.updatedAt ?? null
  }

  async function loadPlannerData() {
    if (!persistenceEnabled) {
      isReady.value = true
      status.value = 'disabled'
      return
    }

    if (saveTimer) window.clearTimeout(saveTimer)
    isReady.value = false
    status.value = 'loading'
    errorMessage.value = ''
    hasConflict.value = false

    try {
      const response = await fetch('/api/planner', {
        headers: { Accept: 'application/json', ...familyHeaders() }
      })
      const result = await readResponse(response)
      applyState(result.state)
      isReady.value = true
      status.value = 'saved'

      if (!isSubscribed) {
        todoListStore.$subscribe(scheduleSave, { detached: true })
        completedListStore.$subscribe(scheduleSave, { detached: true })
        spinListStore.$subscribe(scheduleSave, { detached: true })
        isSubscribed = true
      }
    } catch (error) {
      setError(error)
    }
  }

  function snapshot() {
    return {
      pendingItems: todoListStore.items.map(({ name, count }) => ({ name, count })),
      completedItems: completedListStore.items.map(({ name, count }) => ({ name, count })),
      selectedItem: spinListStore.selectedItem?.name ?? null,
      expectedUpdatedAt: revision.value
    }
  }

  async function saveChanges() {
    if (!isReady.value) return
    if (isSaving) {
      saveAgain = true
      return
    }

    isSaving = true
    status.value = 'saving'
    errorMessage.value = ''
    hasConflict.value = false

    try {
      do {
        saveAgain = false
        const response = await fetch('/api/planner', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json', ...familyHeaders() },
          body: JSON.stringify(snapshot())
        })
        const result = await readResponse(response)
        revision.value = result.state.updatedAt
      } while (saveAgain)

      status.value = 'saved'
    } catch (error) {
      setError(error)
    } finally {
      isSaving = false
    }
  }

  function scheduleSave() {
    if (!isReady.value) return
    status.value = 'pending'
    if (saveTimer) window.clearTimeout(saveTimer)
    saveTimer = window.setTimeout(() => {
      saveTimer = undefined
      void saveChanges()
    }, 500)
  }

  async function reloadLatest() {
    if (isReady.value && !window.confirm('Reload the shared planner data? Any unsynced local changes will be discarded.')) {
      return
    }
    await loadPlannerData()
  }

  async function logoutPlanner() {
    if (!FEATURE_FLAGS.passcodeProtectionEnabled) return

    if (
      status.value === 'error'
      && !window.confirm('Some planner changes may not be synced. Lock the planner anyway?')
    ) {
      return
    }

    try {
      const response = await fetch('/api/auth/logout', { method: 'POST' })
      await readResponse(response)
      window.location.replace('/')
    } catch (error) {
      setError(error)
    }
  }

  return {
    isReady,
    status,
    errorMessage,
    hasConflict,
    loadPlannerData,
    saveChanges,
    reloadLatest,
    logoutPlanner
  }
}
