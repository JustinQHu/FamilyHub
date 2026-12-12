import { ref } from 'vue'
import { formatErrorMessage } from './api.js'

export const status = ref('loading')
export const errorMessage = ref('')

// Runs a planner API call and reflects its progress in the shared sync status.
export async function runSync(task) {
  status.value = 'saving'
  errorMessage.value = ''
  try {
    const result = await task()
    status.value = 'saved'
    return result
  } catch (error) {
    status.value = 'error'
    errorMessage.value = formatErrorMessage(error)
    throw error
  }
}
