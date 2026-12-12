<template>
  <div class="item-card" :class="[item.status, { editing }]">
    <div class="item-content">
      <div class="item-header">
        <h3>{{ item.description }}</h3>
        <span v-if="item.category" class="category-badge">{{ item.category }}</span>
      </div>

      <div class="item-meta">
        <span class="completion-count">
          <strong>{{ item.completionCount }}</strong> completion{{ item.completionCount !== 1 ? 's' : '' }}
        </span>
        <span v-if="item.lastCompletedAt" class="last-completed">
          Last: {{ formatDate(item.lastCompletedAt) }}
        </span>
      </div>

      <div v-if="showHistory && item.completions?.length" class="completion-history">
        <details>
          <summary>Completion history ({{ item.completions.length }})</summary>
          <ul>
            <li v-for="completion in item.completions" :key="completion.id">
              {{ formatDate(completion.completedAt) }} by {{ completion.completedByEmail }}
            </li>
          </ul>
        </details>
      </div>

      <p v-if="error" class="error-message" role="alert">{{ error }}</p>
    </div>

    <div class="item-actions">
      <button
        v-if="item.status === 'pending'"
        type="button"
        class="btn btn-success"
        @click="complete"
        :disabled="actionLoading"
        title="Mark as completed"
      >
        <span v-if="actionLoading" class="spinner"></span>
        {{ actionLoading ? '...' : '✓ Done' }}
      </button>

      <button
        v-else
        type="button"
        class="btn btn-warning"
        @click="reset"
        :disabled="actionLoading"
        title="Move back to pending"
      >
        <span v-if="actionLoading" class="spinner"></span>
        {{ actionLoading ? '...' : '↻ Undo' }}
      </button>

      <button
        type="button"
        class="btn btn-secondary btn-sm"
        @click="toggleEdit"
        :disabled="actionLoading"
        title="Edit item"
      >
        ✎
      </button>

      <button
        type="button"
        class="btn btn-danger btn-sm"
        @click="deleteItem"
        :disabled="actionLoading"
        title="Delete item"
      >
        🗑
      </button>
    </div>

    <div v-if="editing" class="edit-form">
      <input
        v-model="editData.description"
        type="text"
        placeholder="Description"
        maxlength="255"
        :disabled="actionLoading"
      />
      <input
        v-model="editData.category"
        type="text"
        placeholder="Category (optional)"
        maxlength="50"
        :disabled="actionLoading"
      />
      <div class="edit-actions">
        <button
          type="button"
          class="btn btn-primary"
          @click="saveEdit"
          :disabled="actionLoading"
        >
          Save
        </button>
        <button
          type="button"
          class="btn btn-secondary"
          @click="cancelEdit"
          :disabled="actionLoading"
        >
          Cancel
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { usePlannerItemsStore } from '@/stores/PlannerItemsStore'
import { useSyncStore } from '@/stores/SyncStore'

const props = defineProps({
  item: {
    type: Object,
    required: true
  },
  showHistory: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['item-updated', 'item-deleted'])

const plannerStore = usePlannerItemsStore()
const syncStore = useSyncStore()

const actionLoading = ref(false)
const error = ref(null)
const editing = ref(false)
const editData = reactive({
  description: props.item.description,
  category: props.item.category || ''
})

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

async function complete() {
  actionLoading.value = true
  error.value = null
  try {
    await plannerStore.completeItem(props.item.id)
    syncStore.addToast('Item completed!', 'success')
    emit('item-updated', props.item.id)
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}

async function reset() {
  actionLoading.value = true
  error.value = null
  try {
    await plannerStore.resetItem(props.item.id)
    syncStore.addToast('Item reset to pending', 'success')
    emit('item-updated', props.item.id)
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}

function toggleEdit() {
  editing.value = !editing.value
  if (editing.value) {
    editData.description = props.item.description
    editData.category = props.item.category || ''
  }
}

function cancelEdit() {
  editing.value = false
  error.value = null
}

async function saveEdit() {
  if (!editData.description.trim()) {
    error.value = 'Description cannot be empty'
    return
  }

  actionLoading.value = true
  error.value = null
  try {
    await plannerStore.updateItem(props.item.id, {
      description: editData.description.trim(),
      category: editData.category.trim() || null
    })
    syncStore.addToast('Item updated!', 'success')
    editing.value = false
    emit('item-updated', props.item.id)
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}

async function deleteItem() {
  if (!window.confirm('Delete this item? This cannot be undone.')) {
    return
  }

  actionLoading.value = true
  error.value = null
  try {
    await plannerStore.deleteItem(props.item.id)
    syncStore.addToast('Item deleted', 'info')
    emit('item-deleted', props.item.id)
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}
</script>

<style scoped>
.item-card {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1rem;
  background: #fff;
  border: 1px solid #e9ecef;
  border-left: 4px solid #dee2e6;
  border-radius: 8px;
  transition: all 0.2s;
}

.item-card.pending {
  border-left-color: #ffc107;
}

.item-card.completed {
  border-left-color: #28a745;
  opacity: 0.75;
}

.item-card.editing {
  background: #f8f9fa;
  border-color: #85d9d8;
}

.item-card:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.item-content {
  flex: 1;
}

.item-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 0.5rem;
}

h3 {
  margin: 0;
  font-size: 1.1rem;
  color: #29364e;
  word-break: break-word;
}

.category-badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  background: #e9ecef;
  color: #495057;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
}

.item-meta {
  display: flex;
  gap: 1.5rem;
  font-size: 0.9rem;
  color: #6c757d;
  margin-bottom: 0.5rem;
}

.completion-count strong {
  color: #29364e;
  font-size: 1.1rem;
}

.completion-history {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid #e9ecef;
}

details summary {
  cursor: pointer;
  font-size: 0.9rem;
  color: #6c757d;
  user-select: none;
}

details summary:hover {
  color: #495057;
}

details ul {
  margin-top: 0.5rem;
  padding-left: 1.5rem;
  font-size: 0.85rem;
  color: #6c757d;
}

details li {
  margin: 0.25rem 0;
}

.item-actions {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 6px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.4rem;
  white-space: nowrap;
}

.btn-sm {
  padding: 0.4rem 0.6rem;
  font-size: 0.85rem;
}

.btn-success {
  background: #28a745;
  color: #fff;
}

.btn-success:hover:not(:disabled) {
  background: #218838;
}

.btn-warning {
  background: #ffc107;
  color: #000;
}

.btn-warning:hover:not(:disabled) {
  background: #e0a800;
}

.btn-secondary {
  background: #e9ecef;
  color: #495057;
}

.btn-secondary:hover:not(:disabled) {
  background: #dee2e6;
}

.btn-danger {
  background: #dc3545;
  color: #fff;
}

.btn-danger:hover:not(:disabled) {
  background: #c82333;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  width: 12px;
  height: 12px;
  border: 2px solid currentColor;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.error-message {
  color: #dc3545;
  font-size: 0.85rem;
  margin: 0;
}

.edit-form {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 6px;
  margin-top: 0.5rem;
}

.edit-form input {
  padding: 0.65rem;
  border: 1px solid #dee2e6;
  border-radius: 6px;
  font-size: 0.95rem;
  font-family: inherit;
}

.edit-form input:focus {
  outline: none;
  border-color: #85d9d8;
  box-shadow: 0 0 0 3px rgba(133, 217, 216, 0.1);
}

.edit-actions {
  display: flex;
  gap: 0.5rem;
}

.btn-primary {
  background: #85d9d8;
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  background: #6bbcba;
}

@media (max-width: 650px) {
  .item-actions {
    justify-content: space-between;
  }

  .btn {
    flex: 1;
    justify-content: center;
  }

  .btn-sm {
    flex: 0;
  }

  .item-meta {
    flex-direction: column;
    gap: 0.25rem;
  }
}
</style>
