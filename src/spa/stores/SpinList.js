import { defineStore } from 'pinia'

export const useSpinListStore = defineStore('spinList', {
  state: () => ({
    selectedItem: null
  }),
  actions: {
    selectItem(item) {
      this.selectedItem = item
    },
    clearSelection() {
      this.selectedItem = null
    }
  }
})
