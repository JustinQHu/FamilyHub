import { ref } from 'vue'
import { useCompletedListStore } from '@/stores/CompletedList'
import { useSpinListStore } from '@/stores/SpinList'
import { useTodoListStore } from '@/stores/TodoList'
import { getPlannerItems } from './plannerItems.js'
import { errorMessage, status } from './plannerStatus.js'
import { formatErrorMessage } from './api.js'
import { accountAction } from './account.js'

export function usePlannerSync() {
  const todoListStore = useTodoListStore()
  const completedListStore = useCompletedListStore()
  const spinListStore = useSpinListStore()
  const isReady = ref(false)

  async function loadPlannerData() {
    isReady.value = false
    status.value = 'loading'
    errorMessage.value = ''

    try {
      const items = await getPlannerItems()
      const toEntry = ({ id, description, completionCount }) => ({ id, name: description, count: completionCount })

      // Pending activities, plus every activity completed at least once (with its count).
      todoListStore.$patch({ items: items.filter(item => item.status === 'pending').map(toEntry) })
      completedListStore.$patch({ items: items.filter(item => item.completionCount > 0).map(toEntry) })

      const selectedId = spinListStore.selectedItem?.id
      spinListStore.selectItem(todoListStore.items.find(item => item.id === selectedId) ?? null)

      isReady.value = true
      status.value = 'saved'
    } catch (error) {
      status.value = 'error'
      errorMessage.value = formatErrorMessage(error)
    }
  }

  async function reloadLatest() {
    await loadPlannerData()
  }

  async function logoutPlanner() {
    if (
      status.value === 'error'
      && !window.confirm('Some planner changes may not be synced. Sign out anyway?')
    ) {
      return
    }

    try {
      await accountAction('logout')
      window.location.replace('/')
    } catch (error) {
      status.value = 'error'
      errorMessage.value = formatErrorMessage(error)
    }
  }

  return { isReady, status, errorMessage, loadPlannerData, reloadLatest, logoutPlanner }
}
