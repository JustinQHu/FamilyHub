/**
 * Base API client for FamilyHub
 * Provides centralized request/response handling, authentication, and error management
 */

const API_BASE = import.meta.env.VITE_API_URL || ''

/**
 * API request configuration
 */
class APIClient {
  constructor() {
    this.baseURL = API_BASE
  }

  /**
   * Parse response JSON safely
   */
  async parseResponse(response) {
    try {
      return await response.json()
    } catch {
      throw new Error('Invalid server response format')
    }
  }

  /**
   * Handle API response
   * Throws error if response is not ok
   */
  async handleResponse(response) {
    const data = await this.parseResponse(response)

    if (!response.ok) {
      const error = new Error(data.error || data.detail || `Request failed (${response.status})`)
      error.status = response.status
      error.data = data

      // Handle authentication failures
      if (response.status === 401) {
        error.isAuthError = true
      }

      // Handle validation errors
      if (response.status === 422) {
        error.isValidationError = true
        error.validationErrors = data.detail
      }

      throw error
    }

    return data
  }

  /**
   * Make a GET request
   */
  async get(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
        ...options.headers
      },
      ...options
    })
    return this.handleResponse(response)
  }

  /**
   * Make a POST request
   */
  async post(endpoint, body = {}, options = {}) {
    const url = `${this.baseURL}${endpoint}`
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        ...options.headers
      },
      body: JSON.stringify(body),
      ...options
    })
    return this.handleResponse(response)
  }

  /**
   * Make a PUT request
   */
  async put(endpoint, body = {}, options = {}) {
    const url = `${this.baseURL}${endpoint}`
    const response = await fetch(url, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        ...options.headers
      },
      body: JSON.stringify(body),
      ...options
    })
    return this.handleResponse(response)
  }

  /**
   * Make a DELETE request
   */
  async delete(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`
    const response = await fetch(url, {
      method: 'DELETE',
      headers: {
        'Accept': 'application/json',
        ...options.headers
      },
      ...options
    })

    // Handle 204 No Content response
    if (response.status === 204) {
      return { success: true }
    }

    return this.handleResponse(response)
  }
}

// Export singleton instance
export const apiClient = new APIClient()

/**
 * Format error message for user display
 */
export function formatErrorMessage(error) {
  if (error instanceof Error) {
    if (error.isAuthError) {
      return 'Your session has expired. Please sign in again.'
    }
    if (error.isValidationError) {
      return 'Please check your input and try again.'
    }
    return error.message
  }
  return 'An unexpected error occurred. Please try again.'
}

/**
 * Check if error is a network/connection error
 */
export function isNetworkError(error) {
  if (!error) return false
  if (error instanceof TypeError && error.message.includes('fetch')) return true
  return false
}

/**
 * Retry a failed request with exponential backoff
 */
export async function retryRequest(fn, maxRetries = 3, baseDelay = 1000) {
  let lastError
  for (let i = 0; i < maxRetries; i++) {
    try {
      return await fn()
    } catch (error) {
      lastError = error
      if (!isNetworkError(error) && error.status !== 503) {
        throw error
      }
      if (i < maxRetries - 1) {
        const delay = baseDelay * Math.pow(2, i)
        await new Promise(resolve => setTimeout(resolve, delay))
      }
    }
  }
  throw lastError
}
