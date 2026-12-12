import { defineStore } from 'pinia'

export const useCompletedListStore = defineStore('completedList', {
  state: () => ({
    items: []
  }),
  actions: {
    completeItem(name) {
      const existingItem = this.items.find(item => item.name === name)
      if (existingItem) {
        existingItem.count += 1
      } else {
        this.items.push({ name, count: 1 })
      }
    },
    getCount(name) {
      return this.items.find(item => item.name === name)?.count ?? 0
    }
  }
})
