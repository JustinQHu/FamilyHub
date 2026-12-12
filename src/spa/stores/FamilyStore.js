/**
 * Pinia store for family information
 * Manages active family, members, and settings
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getAccount, accountAction } from '@/services/account.js'

export const useFamilyStore = defineStore('family', () => {
  // State
  const currentFamily = ref(null)
  const members = ref([])
  const loading = ref(false)
  const error = ref(null)

  // Computed
  const isFamilyOwner = computed(() => currentFamily.value?.role === 'owner')

  const memberCount = computed(() => members.value.length)

  // Actions
  async function loadFamily() {
    loading.value = true
    error.value = null
    try {
      const account = await getAccount()
      currentFamily.value = account.activeFamily || null
      // Note: members list would need to be loaded via a separate API endpoint
      // For now, we just set the current family
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function switchFamily(familyId) {
    loading.value = true
    error.value = null
    try {
      await accountAction('switch-family', { familyId })
      await loadFamily()
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function createFamily(name) {
    loading.value = true
    error.value = null
    try {
      const result = await accountAction('create-family', { name })
      currentFamily.value = result.activeFamily || null
      return result
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function inviteMember(email) {
    loading.value = true
    error.value = null
    try {
      const result = await accountAction('invite-member', { email })
      return result
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  function clearError() {
    error.value = null
  }

  // Return public API
  return {
    // State
    currentFamily,
    members,
    loading,
    error,
    // Computed
    isFamilyOwner,
    memberCount,
    // Actions
    loadFamily,
    switchFamily,
    createFamily,
    inviteMember,
    clearError
  }
})
