import { apiClient } from './api.js'

export const getAppCatalog = () => apiClient.get('/api/app-catalog')
export const getFamilyApps = () => apiClient.get('/api/family/apps')
export const addFamilyApp = (template, name) => apiClient.post('/api/family/apps', { template, name })
