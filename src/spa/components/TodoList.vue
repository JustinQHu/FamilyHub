<script setup>
import TodoListInput from './TodoListInput.vue'
import TodoListItem from './TodoListItem.vue'

import { useTodoListStore } from '@/stores/TodoList'
import { t } from '../services/i18n.js'
const todoListStore = useTodoListStore()
defineProps({ canManage: { type: Boolean, default: true } })
</script>

<template>
  <section class="panel todo-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">{{ t('todo.eyebrow') }}</p>
        <h2>{{ t('todo.title') }}</h2>
      </div>
      <span class="count" :aria-label="t('todo.pendingAria', { count: todoListStore.items.length })">
        {{ todoListStore.items.length }}
      </span>
    </div>

    <TodoListInput />

    <div v-if="todoListStore.items.length" class="item-list">
      <TodoListItem
        v-for="(item, index) in todoListStore.items"
        :key="`${item.name}-${index}`"
        :name="item.name"
        :count="item.count ?? 0"
        :index="index"
        :can-manage="canManage"
      />
    </div>

    <div v-else class="empty-state">
      <span aria-hidden="true">🌱</span>
      <p>{{ t('todo.empty') }}</p>
    </div>
  </section>
</template>

<style scoped>
.panel {
  display: flex;
  height: clamp(520px, calc(100vh - 170px), 720px);
  padding: 1.25rem;
  flex-direction: column;
  border: 1px solid var(--color-border);
  border-radius: 20px;
  background:
    linear-gradient(90deg, var(--color-primary), var(--color-sun)) top / 100% 5px no-repeat,
    var(--color-surface);
  box-shadow: var(--shadow-panel);
  overflow: hidden;
}

.panel-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 1rem;
}

.eyebrow {
  margin-bottom: 0.15rem;
  color: var(--color-primary-hover);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

h2 {
  color: var(--color-heading);
  font-size: 1.35rem;
  font-weight: 800;
}

.count {
  display: grid;
  width: 38px;
  height: 38px;
  place-items: center;
  border-radius: 50%;
  background: var(--color-primary-soft);
  color: var(--color-primary-ink);
  font-weight: 800;
}

.item-list {
  display: grid;
  align-content: start;
  gap: 0.65rem;
  margin-top: 1rem;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding-right: 0.25rem;
}

.empty-state {
  display: grid;
  flex: 1;
  min-height: 220px;
  place-content: center;
  text-align: center;
  color: var(--color-text-muted);
}

.empty-state span {
  margin-bottom: 0.35rem;
  font-size: 2rem;
}
</style>
