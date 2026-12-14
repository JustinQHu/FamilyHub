<script setup>
import TodoList from './components/todo-list/TodoList.vue'
import Spinner from './components/Spinner.vue'
import CompletedList from './components/CompletedList.vue'
import PlannerStatistics from './components/PlannerStatistics.vue'
import { t } from '@/services/i18n.js'

const props = defineProps({
  sync: { type: Object, required: true },
  appName: { type: String, default: '' },
  canManage: { type: Boolean, default: true },
  showStats: { type: Boolean, default: false },
  appId: { type: String, default: '' }
})
const {
  isReady,
  status,
  errorMessage,
  loadPlannerData,
  reloadLatest
} = props.sync
const reloadPage = () => window.location.reload()
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <p class="welcome">{{ t('planner.welcome') }}</p>
      <h1>{{ appName || t('planner.title') }}</h1>
    </header>

    <div v-if="!isReady" class="load-state" role="status" aria-live="polite">
      <p v-if="status === 'loading'">{{ t('planner.loading') }}</p>
      <template v-else>
        <p class="error-title">{{ t('planner.loadFailed') }}</p>
        <p>{{ errorMessage }}</p>
        <button type="button" class="retry-button" @click="loadPlannerData">
          {{ t('planner.tryAgain') }}
        </button>
        <button
          v-if="errorMessage.includes('session has expired')"
          type="button"
          class="retry-button secondary"
          @click="reloadPage"
        >
          {{ t('planner.signInAgain') }}
        </button>
      </template>
    </div>

    <template v-else>
      <div v-if="status === 'error'" class="sync-error" role="alert">
        <div>
          <strong>{{ t('planner.syncFailed') }}</strong>
          <span>{{ errorMessage }}</span>
        </div>
        <div class="sync-actions">
          <button type="button" class="retry-button secondary" @click="reloadLatest">
            {{ t('planner.reload') }}
          </button>
        </div>
      </div>

      <main class="planner-grid">
        <TodoList :can-manage="canManage" />
        <Spinner />
        <CompletedList />
      </main>
      <PlannerStatistics v-if="showStats && appId" :app-id="appId" />
    </template>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  padding: 3rem 0;
}

.app-header {
  position: relative;
  margin-bottom: 2rem;
  text-align: left;
}

.welcome {
  margin-bottom: 0.15rem;
  color: var(--color-primary-hover);
  font-size: 0.74rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

h1 {
  color: var(--color-heading);
  font-size: clamp(2rem, 4vw, 2.75rem);
  font-weight: 850;
  letter-spacing: -0.04em;
}

.retry-button {
  min-height: 38px;
  padding: 0.5rem 0.8rem;
  border: 1px solid transparent;
  border-radius: 9px;
  background: var(--color-secondary-soft);
  color: var(--color-secondary);
  font-size: 0.85rem;
  font-weight: 800;
  cursor: pointer;
}

.local-mode-note {
  margin: 0 auto 1rem;
  color: var(--color-primary-ink);
  font-size: 0.9rem;
  text-align: center;
}

.load-state {
  display: grid;
  min-height: 240px;
  place-content: center;
  gap: 0.6rem;
  text-align: center;
  color: var(--color-text-muted);
}

.error-title,
.sync-error strong {
  color: var(--color-danger);
  font-weight: 800;
}

.load-state .retry-button {
  justify-self: center;
}

.sync-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  margin-bottom: 1rem;
  padding: 0.85rem 1rem;
  border: 1px solid var(--color-danger-border);
  border-radius: 12px;
  background: var(--color-danger-soft);
  color: var(--color-text);
}

.sync-error div:first-child {
  display: grid;
  gap: 0.2rem;
}

.sync-actions {
  display: flex;
  flex: 0 0 auto;
  gap: 0.5rem;
}

.retry-button.secondary {
  border-color: var(--color-border-strong);
  background: var(--color-surface);
  color: var(--color-text);
}

.planner-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(250px, 0.9fr) minmax(0, 1fr);
  gap: 1rem;
  align-items: start;
}

@media (max-width: 900px) {
  .planner-grid {
    grid-template-columns: 1fr;
  }

  .app-shell {
    max-width: 620px;
    margin: 0 auto;
  }
}

@media (max-width: 520px) {
  .app-shell {
    padding-top: 1.5rem;
  }

  .app-header {
    margin-bottom: 1rem;
  }

  .sync-error {
    align-items: stretch;
    flex-direction: column;
  }

  .sync-actions {
    flex-wrap: wrap;
  }

  h1 {
    font-size: 1.85rem;
  }

  .planner-grid {
    gap: 0.75rem;
  }
}
</style>
