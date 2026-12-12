<script setup>
import { ref } from 'vue'
import { useTodoListStore } from '@/stores/TodoList'
import { useSpinListStore } from '@/stores/SpinList'
import { useCompletedListStore } from '@/stores/CompletedList'

const todoListStore = useTodoListStore()
const spinListStore = useSpinListStore()
const completedListStore = useCompletedListStore()
const isSpinning = ref(false)

const weightedRandomItem = () => {
  const weights = todoListStore.items.map(item => 1 / (item.count + 1))
  const totalWeight = weights.reduce((total, weight) => total + weight, 0)
  let randomPoint = Math.random() * totalWeight

  for (let index = 0; index < todoListStore.items.length; index += 1) {
    randomPoint -= weights[index]
    if (randomPoint <= 0) return todoListStore.items[index]
  }

  return todoListStore.items[todoListStore.items.length - 1]
}

const spin = () => {
  if (!todoListStore.items.length || isSpinning.value) return

  isSpinning.value = true
  spinListStore.clearSelection()

  const finalItem = weightedRandomItem()
  let ticks = 0
  const interval = window.setInterval(() => {
    if (ticks < 11) {
      const randomIndex = Math.floor(Math.random() * todoListStore.items.length)
      spinListStore.selectItem(todoListStore.items[randomIndex])
    } else {
      spinListStore.selectItem(finalItem)
      window.clearInterval(interval)
      isSpinning.value = false
    }
    ticks += 1
  }, 70)
}

const completeSelected = () => {
  if (!spinListStore.selectedItem) return

  completedListStore.completeItem(spinListStore.selectedItem.name)
  const completedCount = completedListStore.getCount(spinListStore.selectedItem.name)
  todoListStore.setItemCount(spinListStore.selectedItem.name, completedCount)
  todoListStore.deleteItemByName(spinListStore.selectedItem.name)
  spinListStore.clearSelection()
}
</script>

<template>
  <section class="panel spinner-panel">
    <div class="panel-heading">
      <div>
        <p class="eyebrow">Family choice</p>
        <h2>What should we do?</h2>
      </div>
    </div>

    <div
      v-if="spinListStore.selectedItem"
      class="next-todo-banner"
      role="status"
      aria-live="polite"
    >
      <span class="next-todo-label">Next adventure</span>
      <strong>{{ spinListStore.selectedItem.name }}</strong>
    </div>

    <div class="spinner-stage" :class="{ spinning: isSpinning }">
      <div class="ring" aria-hidden="true">
        <span class="ring-dot ring-dot-one"></span>
        <span class="ring-dot ring-dot-two"></span>
        <span class="ring-dot ring-dot-three"></span>
      </div>
      <div class="selection" :class="{ 'selection-picked': spinListStore.selectedItem }" aria-live="polite">
        <span v-if="spinListStore.selectedItem" class="selected-name">
          {{ spinListStore.selectedItem.name }}
        </span>
        <span v-else class="placeholder">
          {{ todoListStore.items.length ? 'Ready to choose' : 'Add an activity first' }}
        </span>
      </div>
    </div>

    <button
      type="button"
      class="spin-button"
      :disabled="!todoListStore.items.length || isSpinning"
      @click="spin"
    >
      {{ isSpinning ? 'Choosing...' : 'Spin the wheel' }}
    </button>

    <p class="probability-note">Less-completed activities have a bigger chance.</p>

    <button
      type="button"
      class="complete-button"
      :disabled="!spinListStore.selectedItem || isSpinning"
      @click="completeSelected"
    >
      ✓ Mark as completed
    </button>
  </section>
</template>

<style scoped>
.panel {
  height: clamp(520px, calc(100vh - 170px), 720px);
  padding: 1.25rem;
  border: 1px solid var(--color-border);
  border-radius: 20px;
  background:
    linear-gradient(90deg, var(--color-sun), var(--color-secondary)) top / 100% 5px no-repeat,
    var(--color-surface);
  box-shadow: var(--shadow-panel);
  overflow: hidden;
}

.panel-heading {
  margin-bottom: 1rem;
}

.eyebrow {
  margin-bottom: 0.15rem;
  color: var(--color-secondary);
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

.next-todo-banner {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  align-items: center;
  gap: 0.65rem;
  min-height: 42px;
  margin-bottom: 0.75rem;
  padding: 0.55rem 0.75rem;
  border: 1px solid var(--color-sun-border);
  border-radius: 11px;
  background: var(--color-sun-soft);
  color: var(--color-sun-ink);
}

.next-todo-label {
  font-size: 0.72rem;
  font-weight: 850;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.next-todo-banner strong {
  min-width: 0;
  color: var(--color-heading);
  overflow: hidden;
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.spinner-stage {
  position: relative;
  display: grid;
  min-height: 245px;
  margin-bottom: 1rem;
  place-items: center;
  border-radius: 50%;
}

.ring {
  position: absolute;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  box-shadow: 0 8px 20px rgba(34, 52, 88, 0.1);
}

.ring::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(
    from 0deg,
    var(--color-primary),
    var(--color-sun),
    var(--color-secondary),
    var(--color-sky),
    var(--color-berry),
    var(--color-primary)
  );
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
}

.ring-dot {
  position: absolute;
  width: 18px;
  height: 18px;
  border: 4px solid var(--color-surface);
  border-radius: 50%;
}

.ring-dot-one {
  top: 12px;
  left: 50%;
  background: var(--color-primary);
}

.ring-dot-two {
  right: 18px;
  bottom: 38px;
  background: var(--color-sun);
}

.ring-dot-three {
  left: 18px;
  bottom: 38px;
  background: var(--color-secondary);
}

.spinning .ring {
  animation: spin 0.7s linear infinite;
}

.selection {
  position: relative;
  z-index: 1;
  display: grid;
  width: 164px;
  height: 164px;
  padding: 1.25rem;
  place-items: center;
  border-radius: 50%;
  background: var(--color-surface);
  box-shadow: 0 6px 18px rgba(34, 52, 88, 0.08);
  text-align: center;
  transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s;
}

.selection-picked {
  border: 3px solid var(--color-primary);
  box-shadow: 0 0 0 8px rgba(105, 191, 200, 0.2), 0 12px 24px rgba(34, 52, 88, 0.15);
  transform: scale(1.06);
}

.selected-name {
  color: var(--color-secondary);
  font-size: 1.2rem;
  font-weight: 850;
  overflow-wrap: anywhere;
}

.placeholder {
  color: var(--color-text-muted);
  font-size: 0.9rem;
}

.spin-button,
.complete-button {
  width: 100%;
  min-height: 48px;
  border-radius: 12px;
  font-weight: 800;
  cursor: pointer;
}

.spin-button {
  border: 0;
  background: var(--color-primary);
  color: white;
  box-shadow: var(--shadow-button);
}

.spin-button:hover:not(:disabled) {
  background: var(--color-primary-hover);
}

.complete-button {
  margin-top: 0.65rem;
  border: 1px solid transparent;
  background: var(--color-secondary-soft);
  color: var(--color-secondary);
}

.probability-note {
  margin-top: 0.65rem;
  color: var(--color-text-muted);
  font-size: 0.82rem;
  text-align: center;
}

button:disabled {
  cursor: not-allowed;
  opacity: 0.48;
  box-shadow: none;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
