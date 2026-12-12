import { defineStore } from 'pinia'
import { useCompletedListStore } from './CompletedList.js'
import { useSpinListStore } from './SpinList.js'

export const useTodoListStore = defineStore('todoList', {
  state: () => ({
    items: []
  }),
  actions: {
    addItem(name, count = 0) {
      const existingItem = this.items.find(item => item.name === name)
      if (existingItem) {
        existingItem.count = count
        return
      }
      this.items.push({ name, count })
    },
    renameItem(index, name) {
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
      if (completedListStore.items.some(other => other.name === newName)) {
        throw new Error('This activity already exists in the completed list.')
      }

      const completedItem = completedListStore.items.find(other => other.name === item.name)
      const spinListStore = useSpinListStore()
      const isSelected = spinListStore.selectedItem?.name === item.name

      item.name = newName
      if (completedItem) completedItem.name = newName
      if (isSelected) spinListStore.selectItem(item)
    },
    deleteItem(index) {
      this.items.splice(index, 1)
    },
    deleteItemByName(name) {
      const index = this.items.findIndex(item => item.name === name)
      if (index !== -1) {
        this.items.splice(index, 1)
      }
    },
    setItemCount(name, count) {
      const item = this.items.find(item => item.name === name)
      if (item) item.count = count
    },
    hasItem(name) {
      return this.items.some(item => item.name === name)
    }
  }
})     