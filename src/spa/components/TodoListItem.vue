<script setup>
import { nextTick, ref } from 'vue'
import { useSpinListStore } from '@/stores/SpinList'
import { useTodoListStore } from '@/stores/TodoList'
import { t } from '../services/i18n.js'

const spinListStore = useSpinListStore()
const todoListStore = useTodoListStore()

const props = defineProps({
  name: {
    type: String,
    required: true
  },
  index: {
    type: Number,
    required: true
  },
  count: {
    type: Number,
    default: 0
  },
  canManage: { type: Boolean, default: true }
})

const isEditing = ref(false)
const editedName = ref('')
const editError = ref('')
const editInput = ref(null)

const startEditing = async () => {
  editedName.value = props.name
  editError.value = ''
  isEditing.value = true
  await nextTick()
  editInput.value?.focus()
}

const saveEdit = async () => {
  try {
    await todoListStore.renameItem(props.index, editedName.value)
    isEditing.value = false
  } catch (error) {
    editError.value = error instanceof Error ? error.message : t('todo.editFailed')
  }
}

const handleDelete = async () => {
  try {
    await todoListStore.deleteItem(props.index)
  } catch {
    // The sync banner shows the error.
  }
}
</script>

<template>
  <div class="todo-item">
    <form v-if="isEditing" class="edit-form" @submit.prevent="saveEdit" @keydown.esc.prevent="isEditing = false">
      <input
        ref="editInput"
        v-model="editedName"
        class="edit-input"
        :aria-label="t('todo.edit', { name })"
        :aria-invalid="!!editError"
        maxlength="200"
        @input="editError = ''"
      />
      <p v-if="editError" class="edit-error" role="alert">{{ editError }}</p>
      <div class="edit-actions">
        <button type="submit" class="edit-button">{{ t('todo.save') }}</button>
        <button type="button" class="edit-button" @click="isEditing = false">{{ t('todo.cancel') }}</button>
      </div>
    </form>
    <template v-else>
      <div class="item-details">
        <span class="item-name">{{ name }}</span>
        <span class="count-badge">{{ t('todo.done', { count }) }}</span>
      </div>
      <div v-if="canManage" class="item-actions">
        <button
          type="button"
          class="edit-button edit-icon-button"
          :aria-label="t('todo.edit', { name })"
          :title="t('todo.edit', { name })"
          @click="startEditing"
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M4 20h4L19 9l-4-4L4 16v4z" />
            <path d="M13 7l4 4" />
          </svg>
        </button>
        <button
          type="button"
          class="remove-button"
          :aria-label="t('todo.remove', { name })"
          @click="handleDelete"
        >
          ×
        </button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.todo-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  min-height: 52px;
  padding: 0.75rem 0.75rem 0.75rem 1rem;
  border: 1px solid var(--color-border);
  border-radius: 12px;
  background: var(--color-surface);
}

.item-details {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 0.25rem;
}

.item-actions,
.edit-actions {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.edit-form {
  display: grid;
  width: 100%;
  min-width: 0;
  gap: 0.5rem;
}

.edit-input {
  width: 100%;
  min-width: 0;
  padding: 0.55rem;
  border: 1px solid var(--color-border-strong);
  border-radius: 8px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
}

.edit-error {
  color: var(--color-danger);
  font-size: 0.82rem;
}

.edit-button {
  min-height: 34px;
  padding: 0.4rem 0.6rem;
  border: 0;
  border-radius: 8px;
  background: var(--color-secondary-soft);
  color: var(--color-secondary);
  font-weight: 800;
  cursor: pointer;
}

.edit-button:hover {
  background: var(--color-secondary-border);
}

.edit-icon-button {
  display: grid;
  width: 34px;
  height: 34px;
  padding: 0;
  place-items: center;
  border-radius: 50%;
}

.item-name {
  color: var(--color-text);
  font-weight: 700;
  overflow-wrap: anywhere;
}

.count-badge {
  color: var(--color-text-muted);
  font-size: 0.78rem;
  font-weight: 800;
}

.remove-button {
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  border: 0;
  border-radius: 50%;
  background: var(--color-berry-soft);
  color: var(--color-berry-ink);
  font-size: 1.35rem;
  line-height: 1;
  cursor: pointer;
}

.remove-button:hover {
  background: var(--color-berry-border);
}
</style>
    