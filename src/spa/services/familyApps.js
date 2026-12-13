import { apiClient } from './api.js'

export const getAppCatalog = () => apiClient.get('/api/app-catalog')
export const getFamilyApps = () => apiClient.get('/api/family/apps')
export const getFamilyMembers = () => apiClient.get('/api/family/members')
export const addFamilyApp = (template, name, access) => apiClient.post('/api/family/apps', { template, name, ...access })
export const updateAppAccess = (id, access) => apiClient.put(`/api/family/apps/${encodeURIComponent(id)}/access`, access)
