/**
 * Pinia store for planner items
 * Manages the list of planner items and their state
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as plannerItemsAPI from '@/services/plannerItems.js'

export const usePlannerItemsStore = defineStore('plannerItems', () => {
  // State
  const items = ref([])
  const loading = ref(false)
  const error = ref(null)
  const selectedItemId = ref(null)

  // Computed
  const pendingItems = computed(() => 
    items.value.filter(item => item.status === 'pending')
  )

  const completedItems = computed(() => 
    items.value.filter(item => item.status === 'completed')
  )

  const selectedItem = computed(() => 
    items.value.find(item => item.id === selectedItemId.value) || null
  )

  const itemCount = computed(() => ({
    total: items.value.length,
    pending: pendingItems.value.length,
    completed: completedItems.value.length
  }))

  // Actions
  async function loadItems(statusFilter = null) {
    loading.value = true
    error.value = null
    try {
      const data = await plannerItemsAPI.getPlannerItems(statusFilter)
      items.value = Array.isArray(data) ? data : []
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function createItem(description, category = null) {
    loading.value = true
    error.value = null
    try {
      const newItem = await plannerItemsAPI.createPlannerItem(description, category)
      items.value.unshift(newItem)
      return newItem
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function updateItem(itemId, updates) {
    loading.value = true
    error.value = null
    try {
      const updatedItem = await plannerItemsAPI.updatePlannerItem(itemId, updates)
      const index = items.value.findIndex(item => item.id === itemId)
      if (index !== -1) {
        items.value[index] = updatedItem
      }
      return updatedItem
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function completeItem(itemId) {
    loading.value = true
    error.value = null
    try {
      const updatedItem = await plannerItemsAPI.completePlannerItem(itemId)
      const index = items.value.findIndex(item => item.id === itemId)
      if (index !== -1) {
        items.value[index] = updatedItem
      }
      return updatedItem
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function resetItem(itemId) {
    loading.value = true
    error.value = null
    try {
      const updatedItem = await plannerItemsAPI.resetPlannerItem(itemId)
      const index = items.value.findIndex(item => item.id === itemId)
      if (index !== -1) {
        items.value[index] = updatedItem
      }
      return updatedItem
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function deleteItem(itemId) {
    loading.value = true
    error.value = null
    try {
      await plannerItemsAPI.deletePlannerItem(itemId)
      items.value = items.value.filter(item => item.id !== itemId)
      if (selectedItemId.value === itemId) {
        selectedItemId.value = null
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  function selectItem(itemId) {
    selectedItemId.value = itemId
  }

  function clearSelection() {
    selectedItemId.value = null
  }

  function clearError() {
    error.value = null
  }

  // Return public API
  return {
    // State
    items,
    loading,
    error,
    selectedItemId,
    // Computed
    pendingItems,
    completedItems,
    selectedItem,
    itemCount,
    // Actions
    loadItems,
    createItem,
    updateItem,
    completeItem,
    resetItem,
    deleteItem,
    selectItem,
    clearSelection,
    clearError
  }
})
