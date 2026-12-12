import { defineStore } from 'pinia'
import { completePlannerItem } from '@/services/plannerItems.js'
import { runSync } from '@/services/plannerStatus.js'
import { useTodoListStore } from './TodoList.js'

// Every activity completed at least once, with how many times.
export const useCompletedListStore = defineStore('completedList', {
  state: () => ({
    items: []
  }),
  actions: {
    async completeItem(item) {
      const updated = await runSync(() => completePlannerItem(item.id))
      const entry = { id: updated.id, name: updated.description, count: updated.completionCount }
      const existing = this.items.find(other => other.id === entry.id)
      if (existing) existing.count = entry.count
      else this.items.push(entry)
      useTodoListStore().removeItemById(entry.id)
    }
  }
})
