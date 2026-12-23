import { apiClient } from './api.js'

export const getAdminOverview = (days = 30) => apiClient.get(`/api/admin/metrics/overview?days=${days}`)
export const getAdminTrends = (days = 30) => apiClient.get(`/api/admin/metrics/trends?days=${days}`)
export const getAdminUsers = ({ limit = 50, offset = 0 } = {}) =>
  apiClient.get(`/api/admin/metrics/users?limit=${limit}&offset=${offset}`)
export const getAdminFamilies = ({ limit = 50, offset = 0 } = {}) =>
  apiClient.get(`/api/admin/metrics/families?limit=${limit}&offset=${offset}`)
export const getAdminPlanner = (days = 30) => apiClient.get(`/api/admin/metrics/planner?days=${days}`)
export const getAdminActivity = ({ limit = 50, offset = 0, action = '' } = {}) =>
  apiClient.get(`/api/admin/metrics/activity?limit=${limit}&offset=${offset}${action ? `&action=${encodeURIComponent(action)}` : ''}`)
export const getAdminHealth = () => apiClient.get('/api/admin/metrics/health')
