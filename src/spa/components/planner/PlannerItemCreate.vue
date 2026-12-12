<template>
  <div class="planner-item-create">
    <form @submit.prevent="submitForm">
      <div class="form-group">
        <label for="description">What should you plan next?</label>
        <input
          id="description"
          v-model="formData.description"
          type="text"
          placeholder="Enter activity or task..."
          required
          :disabled="submitting"
          maxlength="255"
        />
      </div>

      <div class="form-group">
        <label for="category">Category (optional)</label>
        <input
          id="category"
          v-model="formData.category"
          type="text"
          placeholder="Indoor, Outdoor, Family time, etc."
          :disabled="submitting"
          maxlength="50"
        />
      </div>

      <div class="form-actions">
        <button
          type="submit"
          class="btn btn-primary"
          :disabled="submitting || !formData.description.trim()"
        >
          <span v-if="submitting" class="spinner"></span>
          {{ submitting ? 'Creating...' : 'Add Item' }}
        </button>
        <button
          type="button"
          class="btn btn-secondary"
          @click="resetForm"
          :disabled="submitting"
        >
          Cancel
        </button>
      </div>

      <p v-if="error" class="error-message" role="alert">{{ error }}</p>
    </form>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { usePlannerItemsStore } from '@/stores/PlannerItemsStore'
import { useSyncStore } from '@/stores/SyncStore'

const emit = defineEmits(['item-created'])

const plannerStore = usePlannerItemsStore()
const syncStore = useSyncStore()

const formData = reactive({
  description: '',
  category: ''
})

const submitting = ref(false)
const error = ref(null)

async function submitForm() {
  if (!formData.description.trim()) return

  submitting.value = true
  error.value = null

  try {
    const newItem = await plannerStore.createItem(
      formData.description.trim(),
      formData.category.trim() || null
    )
    syncStore.addToast(`Added: "${newItem.description}"`, 'success')
    resetForm()
    emit('item-created', newItem)
  } catch (err) {
    error.value = err.message || 'Failed to create item'
    syncStore.addToast(error.value, 'error')
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  formData.description = ''
  formData.category = ''
  error.value = null
}
</script>

<style scoped>
.planner-item-create {
  margin-bottom: 2rem;
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 11px;
  border: 1px solid #e9ecef;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

label {
  font-weight: 600;
  font-size: 0.95rem;
  color: #29364e;
}

input {
  padding: 0.75rem;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  font-size: 1rem;
  font-family: inherit;
  transition: border-color 0.2s, box-shadow 0.2s;
}

input:focus {
  outline: none;
  border-color: #85d9d8;
  box-shadow: 0 0 0 3px rgba(133, 217, 216, 0.1);
}

input:disabled {
  background: #e9ecef;
  color: #6c757d;
  cursor: not-allowed;
}

.form-actions {
  display: flex;
  gap: 0.75rem;
  margin-top: 1rem;
}

.btn {
  padding: 0.65rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.btn-primary {
  background: #85d9d8;
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  background: #6bbcba;
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-secondary {
  background: transparent;
  color: #6c757d;
  border: 1px solid #dee2e6;
}

.btn-secondary:hover:not(:disabled) {
  background: #e9ecef;
  border-color: #adb5bd;
}

.btn-secondary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  width: 14px;
  height: 14px;
  border: 2px solid #fff;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.error-message {
  color: #dc3545;
  font-size: 0.9rem;
  margin-top: 0.75rem;
}

@media (max-width: 650px) {
  .planner-item-create {
    padding: 1rem;
  }

  .form-actions {
    flex-direction: column;
  }

  .btn {
    width: 100%;
    justify-content: center;
  }
}
</style>
