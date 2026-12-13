<script setup>
import { ref } from 'vue'
import { useTodoListStore } from '@/stores/TodoList'
import { t } from '../services/i18n.js'

const todoListStore = useTodoListStore()
const newItem = ref('')

const handleAdd = async () => {
    const trimmedItem = newItem.value.trim()
    if (trimmedItem !== '') {
        // Check for duplicates before adding
        if (todoListStore.items.some(item => item.name === trimmedItem) ) {
            alert(t('todo.duplicate'))
            return
        }   

        // Add new item to the Todo List
        try {
            await todoListStore.addItem(trimmedItem)
            newItem.value = ''  //clear input after adding
        } catch {
            // The sync banner shows the error; keep the text so it can be retried.
        }
    }
}

</script>


<template>
  <form class="input-container" @submit.prevent="handleAdd">
    <label class="sr-only" for="activity-name">{{ t('todo.activityName') }}</label>
    <input
      id="activity-name"
      v-model="newItem"
      :placeholder="t('todo.placeholder')"
      class="todo-input"
    />
    <button type="submit" class="add-button">{{ t('todo.add') }}</button>
  </form>
</template>

<style scoped>
.input-container {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.45rem;
  border: 1px solid var(--color-border);
  border-radius: 13px;
  background: var(--color-surface-soft);
}

.todo-input {
  min-width: 0;
  flex: 1;
  padding: 0.65rem 0.65rem;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--color-text);
  font-size: 0.95rem;
}

.todo-input::placeholder {
  color: var(--color-text-muted);
  opacity: 1;
}

.todo-input:focus {
  border-radius: 8px;
  box-shadow: 0 0 0 3px var(--color-focus-ring);
}

.add-button {
  padding: 0.65rem 0.85rem;
  border: 0;
  border-radius: 9px;
  background: var(--color-secondary);
  color: white;
  font-weight: 800;
  cursor: pointer;
}

.add-button:hover {
  background: var(--color-secondary-hover);
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}
</style>