import { defineStore } from 'pinia'
import {
  createPlannerItem,
  deletePlannerItem,
  resetPlannerItem,
  updatePlannerItem
} from '@/services/plannerItems.js'
import { runSync } from '@/services/plannerStatus.js'
import { useCompletedListStore } from './CompletedList.js'
import { useSpinListStore } from './SpinList.js'

export const useTodoListStore = defineStore('todoList', {
  state: () => ({
    items: []
  }),
  actions: {
    async addItem(name) {
      const created = await runSync(() => createPlannerItem(name))
      this.items.push({ id: created.id, name: created.description, count: created.completionCount })
    },
    async moveBack(item) {
      const updated = await runSync(() => resetPlannerItem(item.id))
      this.items.push({ id: updated.id, name: updated.description, count: updated.completionCount })
    },
    async renameItem(index, name) {
      const item = this.items[index]
      if (!item) throw new Error('This activity no longer exists.')

      const newName = name.trim()
      if (!newName) throw new Error('Enter an activity name.')
      if (newName.length > 200) throw new Error('Activity names must be 200 characters or fewer.')
      if (newName === item.name) return
      if (this.items.some((other, otherIndex) => otherIndex !== index && other.name === newName)) {
        throw new Error('This activity already exists in the pending list.')
      }

      const completedListStore = useCompletedListStore()
      if (completedListStore.items.some(other => other.id !== item.id && other.name === newName)) {
        throw new Error('This activity already exists in the completed list.')
      }

      await runSync(() => updatePlannerItem(item.id, { description: newName }))

      const completedItem = completedListStore.items.find(other => other.id === item.id)
      item.name = newName
      if (completedItem) completedItem.name = newName
    },
    async deleteItem(index) {
      const item = this.items[index]
      if (!item) return
      await runSync(() => deletePlannerItem(item.id))
      this.removeItemById(item.id)
      const completedListStore = useCompletedListStore()
      completedListStore.items = completedListStore.items.filter(other => other.id !== item.id)
      const spinListStore = useSpinListStore()
      if (spinListStore.selectedItem?.id === item.id) spinListStore.clearSelection()
    },
    removeItemById(id) {
      this.items = this.items.filter(item => item.id !== id)
    },
    hasItem(id) {
      return this.items.some(item => item.id === id)
    }
  }
})
