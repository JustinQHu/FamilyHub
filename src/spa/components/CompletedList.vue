<script setup>
import { useCompletedListStore } from '@/stores/CompletedList'
import { useTodoListStore } from '@/stores/TodoList'
import { t } from '../services/i18n.js'

const completedListStore = useCompletedListStore()
const todoListStore = useTodoListStore()

const moveBack = async (item) => {
  try {
    await todoListStore.moveBack(item)
  } catch {
    // The sync banner shows the error.
  }
}
</script>

<template>
  <section class="panel completed-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">{{ t('done.eyebrow') }}</p>
        <h2>{{ t('done.title') }}</h2>
      </div>
      <span class="count" :aria-label="t('done.aria', { count: completedListStore.items.length })">
        {{ completedListStore.items.length }}
      </span>
    </div>

    <div v-if="completedListStore.items.length" class="item-list">
      <div v-for="(item, index) in completedListStore.items" :key="`${item.name}-${index}`" class="completed-item">
        <span class="check" aria-hidden="true">✓</span>
        <div class="completed-details">
          <span class="completed-name">{{ item.name }}</span>
          <span class="completed-count">{{ t(item.count === 1 ? 'done.one' : 'done.other', { count: item.count }) }}</span>
        </div>
        <button
          type="button"
          class="move-back-button"
          :disabled="todoListStore.hasItem(item.id)"
          @click="moveBack(item)">
          {{ todoListStore.hasItem(item.id) ? t('done.alreadyPending') : t('done.moveBack') }}
        </button>
      </div>
    </div>

    <div v-else class="empty-state">
      <span aria-hidden="true">⭐</span>
      <p>{{ t('done.empty') }}</p>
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
    linear-gradient(90deg, var(--color-secondary), var(--color-berry)) top / 100% 5px no-repeat,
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
  color: var(--color-berry-ink);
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
  background: var(--color-secondary-soft);
  color: var(--color-secondary);
  font-weight: 800;
}

.item-list {
  display: grid;
  align-content: start;
  gap: 0.65rem;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding-right: 0.25rem;
}

.completed-item {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-height: 52px;
  padding: 0.75rem 1rem;
  border: 1px solid var(--color-secondary-border);
  border-radius: 12px;
  background: var(--color-secondary-soft);
  color: var(--color-secondary);
  font-weight: 700;
}

.completed-details {
  display: grid;
  min-width: 0;
  flex: 1;
  gap: 0.15rem;
}

.completed-name {
  overflow-wrap: anywhere;
}

.completed-count {
  color: var(--color-text-muted);
  font-size: 0.78rem;
}

.check {
  display: grid;
  width: 28px;
  height: 28px;
  flex: 0 0 28px;
  place-items: center;
  border-radius: 50%;
  background: var(--color-secondary);
  color: white;
  font-size: 0.85rem;
}

.move-back-button {
  min-height: 44px;
  padding: 0.6rem 0.65rem;
  border: 1px solid var(--color-secondary-border);
  border-radius: 9px;
  background: var(--color-surface);
  color: var(--color-secondary);
  font-size: 0.82rem;
  font-weight: 800;
  cursor: pointer;
}

.move-back-button:hover:not(:disabled) {
  background: var(--color-secondary-soft);
}

.move-back-button:disabled {
  cursor: not-allowed;
  opacity: 0.58;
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
