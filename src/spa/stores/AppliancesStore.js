/**
 * Pinia store for appliances
 * Manages family appliances and their state
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as appliancesAPI from '@/services/appliances.js'

export const useAppliancesStore = defineStore('appliances', () => {
  // State
  const appliances = ref([])
  const favorites = ref([])
  const loading = ref(false)
  const error = ref(null)

  // Computed
  const enabledAppliances = computed(() =>
    appliances.value.filter(app => app.enabled)
  )

  const disabledAppliances = computed(() =>
    appliances.value.filter(app => !app.enabled)
  )

  const appliancesByCategory = computed(() => {
    const grouped = {}
    appliances.value.forEach(app => {
      const category = app.category || 'Other'
      if (!grouped[category]) {
        grouped[category] = []
      }
      grouped[category].push(app)
    })
    return grouped
  })

  const favoriteAppliances = computed(() =>
    appliances.value.filter(app => favorites.value.includes(app.id))
  )

  // Actions
  async function loadAppliances(category = null, search = null) {
    loading.value = true
    error.value = null
    try {
      const data = await appliancesAPI.getAppliances(category, search)
      appliances.value = Array.isArray(data) ? data : []
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function loadFavorites() {
    loading.value = true
    error.value = null
    try {
      const data = await appliancesAPI.getFavoriteAppliances()
      favorites.value = Array.isArray(data) ? data.map(app => app.id) : []
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function toggleAppliance(applianceId, enabled) {
    loading.value = true
    error.value = null
    try {
      const result = await appliancesAPI.toggleAppliance(applianceId, enabled)
      const index = appliances.value.findIndex(app => app.id === applianceId)
      if (index !== -1) {
        appliances.value[index].enabled = enabled
      }
      return result
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function addFavorite(applianceId) {
    loading.value = true
    error.value = null
    try {
      await appliancesAPI.addFavoriteAppliance(applianceId)
      if (!favorites.value.includes(applianceId)) {
        favorites.value.push(applianceId)
      }
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function removeFavorite(applianceId) {
    loading.value = true
    error.value = null
    try {
      await appliancesAPI.removeFavoriteAppliance(applianceId)
      favorites.value = favorites.value.filter(id => id !== applianceId)
    } catch (err) {
      error.value = err.message
      throw err
    } finally {
      loading.value = false
    }
  }

  async function rateAppliance(applianceId, rating, comment = null) {
    loading.value = true
    error.value = null
    try {
      const result = await appliancesAPI.rateAppliance(applianceId, rating, comment)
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
    appliances,
    favorites,
    loading,
    error,
    // Computed
    enabledAppliances,
    disabledAppliances,
    appliancesByCategory,
    favoriteAppliances,
    // Actions
    loadAppliances,
    loadFavorites,
    toggleAppliance,
    addFavorite,
    removeFavorite,
    rateAppliance,
    clearError
  }
})
