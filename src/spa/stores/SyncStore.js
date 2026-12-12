/**
 * Pinia store for sync status and global app state
 * Manages loading states, errors, and pending operations
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useSyncStore = defineStore('sync', () => {
  // State
  const globalLoading = ref(false)
  const globalError = ref(null)
  const syncStatus = ref('idle') // idle, syncing, success, error
  const pendingOperations = ref(new Set())
  const toastMessages = ref([])

  // Computed
  const isLoading = computed(() => globalLoading.value || pendingOperations.value.size > 0)

  const hasError = computed(() => globalError.value !== null)

  // Actions
  function startOperation(operationId) {
    pendingOperations.value.add(operationId)
  }

  function endOperation(operationId) {
    pendingOperations.value.delete(operationId)
  }

  function setSyncStatus(status) {
    syncStatus.value = status
  }

  function setError(error) {
    globalError.value = error instanceof Error ? error.message : error
    syncStatus.value = 'error'
  }

  function clearError() {
    globalError.value = null
  }

  function addToast(message, type = 'info', duration = 3000) {
    const id = Date.now() + Math.random()
    const toast = { id, message, type }
    toastMessages.value.push(toast)

    if (duration > 0) {
      setTimeout(() => removeToast(id), duration)
    }

    return id
  }

  function removeToast(id) {
    toastMessages.value = toastMessages.value.filter(t => t.id !== id)
  }

  function clearToasts() {
    toastMessages.value = []
  }

  // Helper methods for common operations
  async function withLoading(operationId, asyncFn) {
    startOperation(operationId)
    try {
      return await asyncFn()
    } catch (err) {
      setError(err)
      throw err
    } finally {
      endOperation(operationId)
    }
  }

  // Return public API
  return {
    // State
    globalLoading,
    globalError,
    syncStatus,
    pendingOperations,
    toastMessages,
    // Computed
    isLoading,
    hasError,
    // Actions
    startOperation,
    endOperation,
    setSyncStatus,
    setError,
    clearError,
    addToast,
    removeToast,
    clearToasts,
    withLoading
  }
})
