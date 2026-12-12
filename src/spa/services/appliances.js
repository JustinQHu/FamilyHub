/**
 * Appliances API service
 * Handles appliance management and toggling
 */

import { apiClient } from './api.js'

/**
 * Get all appliances for the authenticated user's family
 * @param {string} [category] - Optional category filter
 * @param {string} [search] - Optional search term
 * @returns {Promise<Array>} List of appliances with their current status
 */
export async function getAppliances(category = null, search = null) {
  const params = new URLSearchParams()
  if (category) {
    params.append('category', category)
  }
  if (search) {
    params.append('search', search)
  }
  const query = params.toString()
  const endpoint = query ? `/api/family/appliances?${query}` : '/api/family/appliances'
  return apiClient.get(endpoint)
}

/**
 * Toggle an appliance on/off
 * @param {string} applianceId - Appliance ID
 * @param {boolean} enabled - Whether to enable or disable
 * @returns {Promise<Object>} Updated appliance status
 */
export async function toggleAppliance(applianceId, enabled) {
  return apiClient.put(`/api/family/appliances/${applianceId}`, {
    enabled
  })
}

/**
 * Add an appliance to favorites
 * @param {string} applianceId - Appliance ID
 * @returns {Promise<Object>} Success response
 */
export async function addFavoriteAppliance(applianceId) {
  return apiClient.post(`/api/family/appliances/favorite/${applianceId}`, {})
}

/**
 * Remove an appliance from favorites
 * @param {string} applianceId - Appliance ID
 * @returns {Promise<Object>} Success response
 */
export async function removeFavoriteAppliance(applianceId) {
  return apiClient.delete(`/api/family/appliances/favorite/${applianceId}`)
}

/**
 * Get favorite appliances
 * @returns {Promise<Array>} List of favorited appliances
 */
export async function getFavoriteAppliances() {
  return apiClient.get('/api/family/appliances/favorites')
}

/**
 * Rate an appliance
 * @param {string} applianceId - Appliance ID
 * @param {number} rating - Rating from 1-5
 * @param {string} [comment] - Optional comment
 * @returns {Promise<Object>} Rating details
 */
export async function rateAppliance(applianceId, rating, comment = null) {
  return apiClient.post(`/api/family/appliances/${applianceId}/rate`, {
    rating,
    comment
  })
}

/**
 * Get appliance usage statistics
 * @param {string} applianceId - Appliance ID
 * @returns {Promise<Object>} Usage statistics
 */
export async function getApplianceStats(applianceId) {
  return apiClient.get(`/api/family/appliances/${applianceId}/stats`)
}
