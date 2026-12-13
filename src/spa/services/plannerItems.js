/**
 * Planner Items API service
 * Handles all planner item CRUD operations
 */

import { apiClient } from './api.js'

let plannerAppId = null

export function setPlannerAppId(id) {
  plannerAppId = id
}

function plannerUrl(path = '') {
  const query = plannerAppId ? `?app_id=${encodeURIComponent(plannerAppId)}` : ''
  return `/api/planner/items${path}${query}`
}

/**
 * Create a new planner item
 * @param {string} description - Item description
 * @param {string} [category] - Optional category name
 * @returns {Promise<Object>} Created item details
 */
export async function createPlannerItem(description, category = null) {
  return apiClient.post(plannerUrl(), {
    description,
    category
  })
}

/**
 * Get all planner items for authenticated user's family
 * @param {string} [status] - Optional filter: 'pending' or 'completed'
 * @returns {Promise<Array>} List of planner items
 */
export async function getPlannerItems(status = null) {
  const params = new URLSearchParams()
  if (plannerAppId) params.append('app_id', plannerAppId)
  if (status) {
    params.append('status', status)
  }
  const query = params.toString()
  const endpoint = query ? `/api/planner/items?${query}` : '/api/planner/items'
  return apiClient.get(endpoint)
}

/**
 * Get a single planner item with completion history
 * @param {string} itemId - Item ID
 * @returns {Promise<Object>} Item details with completion history
 */
export async function getPlannerItem(itemId) {
  return apiClient.get(plannerUrl(`/${encodeURIComponent(itemId)}`))
}

/**
 * Update a planner item
 * @param {string} itemId - Item ID
 * @param {Object} updates - Updates to apply (description, category)
 * @returns {Promise<Object>} Updated item details
 */
export async function updatePlannerItem(itemId, updates) {
  return apiClient.put(plannerUrl(`/${encodeURIComponent(itemId)}`), updates)
}

/**
 * Mark a planner item as completed
 * @param {string} itemId - Item ID
 * @returns {Promise<Object>} Updated item details
 */
export async function completePlannerItem(itemId) {
  return apiClient.post(plannerUrl(`/${encodeURIComponent(itemId)}/complete`), {})
}

/**
 * Reset a completed planner item back to pending
 * @param {string} itemId - Item ID
 * @returns {Promise<Object>} Updated item details
 */
export async function resetPlannerItem(itemId) {
  return apiClient.post(plannerUrl(`/${encodeURIComponent(itemId)}/reset`), {})
}

/**
 * Delete a planner item
 * @param {string} itemId - Item ID
 * @returns {Promise<Object>} Success response
 */
export async function deletePlannerItem(itemId) {
  return apiClient.delete(plannerUrl(`/${encodeURIComponent(itemId)}`))
}

/**
 * Get planner statistics summary
 * @returns {Promise<Object>} Statistics including completion rate, popular items, etc.
 */
export async function getPlannerStatsSummary() {
  const query = plannerAppId ? `?app_id=${encodeURIComponent(plannerAppId)}` : ''
  return apiClient.get(`/api/planner/stats/summary${query}`)
}

/**
 * Get planner activity trends
 * @param {number} [days=7] - Number of days to analyze (1-90)
 * @returns {Promise<Object>} Trend data including daily/weekly breakdown
 */
export async function getPlannerTrends(days = 7) {
  return apiClient.get(`/api/planner/stats/trends?days=${days}`)
}

/**
 * Get member contribution statistics
 * @returns {Promise<Array>} Stats for each family member
 */
export async function getMemberStats() {
  return apiClient.get('/api/planner/stats/member')
}

/**
 * Get activity history with pagination
 * @param {number} [limit=50] - Number of records to return
 * @param {number} [offset=0] - Number of records to skip
 * @param {string} [statusFilter] - Optional status filter
 * @returns {Promise<Array>} Activity history records
 */
export async function getActivityHistory(limit = 50, offset = 0, statusFilter = null) {
  const params = new URLSearchParams()
  if (plannerAppId) params.append('app_id', plannerAppId)
  params.append('limit', limit)
  params.append('offset', offset)
  if (statusFilter) {
    params.append('status_filter', statusFilter)
  }
  return apiClient.get(`/api/planner/history?${params.toString()}`)
}

/**
 * Get today's activities
 * @returns {Promise<Array>} Today's completions
 */
export async function getTodayActivity() {
  return apiClient.get('/api/planner/history/today')
}
