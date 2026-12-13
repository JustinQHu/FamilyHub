import { apiClient } from './api.js'

export const getPreferences = () => apiClient.get('/api/settings/user')
export const savePreferences = (preferences) => apiClient.put('/api/settings/user', preferences)
export const getFamilySettings = () => apiClient.get('/api/family/settings')
export const saveFamilySettings = (settings) => apiClient.put('/api/family/settings', settings)
export const getAudit = (offset = 0) => apiClient.get(`/api/family/audit?limit=20&offset=${offset}`)
export const getNotifications = (offset = 0) => apiClient.get(`/api/family/notifications?limit=20&offset=${offset}`)
export const getUnreadCount = () => apiClient.get('/api/family/notifications/unread-count')
export const readNotification = (id) => apiClient.post(`/api/family/notifications/${encodeURIComponent(id)}/read`)
