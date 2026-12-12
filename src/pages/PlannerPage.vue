<script setup>
import TodoList from '../components/TodoList.vue'
import Spinner from '../components/Spinner.vue'
import CompletedList from '../components/CompletedList.vue'
import { FEATURE_FLAGS } from '../../functions/_lib/feature-flags.js'

const props = defineProps({ sync: { type: Object, required: true } })
const {
  isReady,
  status,
  errorMessage,
  hasConflict,
  loadPlannerData,
  saveChanges,
  reloadLatest
} = props.sync
const reloadPage = () => window.location.reload()

const syncStatusText = {
  disabled: FEATURE_FLAGS.githubDiscussionPersistenceEnabled
    ? 'GitHub sync needs passcode protection'
    : 'GitHub persistence is off',
  loading: 'Loading shared planner…',
  pending: 'Changes waiting to sync…',
  saving: 'Saving to GitHub…',
  saved: 'Synced with GitHub'
}

</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <p class="welcome">Make a little memory today</p>
      <h1>Family Planner</h1>
      <div v-if="isReady && FEATURE_FLAGS.passcodeProtectionEnabled" class="header-tools">
        <span class="sync-status" role="status" aria-live="polite">
          {{ syncStatusText[status] || 'Planner sync needs attention' }}
        </span>
      </div>
    </header>

    <p v-if="status === 'disabled'" class="local-mode-note">
      {{ syncStatusText.disabled }}. Planner changes are not saved to GitHub.
    </p>

    <div v-if="!isReady" class="load-state" role="status" aria-live="polite">
      <p v-if="status === 'loading'">Loading the shared planner…</p>
      <template v-else>
        <p class="error-title">Could not load planner data</p>
        <p>{{ errorMessage }}</p>
        <button type="button" class="retry-button" @click="loadPlannerData">
          Try again
        </button>
        <button
          v-if="errorMessage.includes('session has expired')"
          type="button"
          class="retry-button secondary"
          @click="reloadPage"
        >
          Sign in again
        </button>
      </template>
    </div>

    <template v-else>
      <div v-if="status === 'error'" class="sync-error" role="alert">
        <div>
          <strong>Planner sync failed.</strong>
          <span>{{ errorMessage }}</span>
        </div>
        <div class="sync-actions">
          <button
            v-if="!hasConflict"
            type="button"
            class="retry-button"
            @click="saveChanges"
          >
            Retry save
          </button>
          <button type="button" class="retry-button secondary" @click="reloadLatest">
            Reload shared data
          </button>
        </div>
      </div>

      <main class="planner-grid">
        <TodoList />
        <Spinner />
        <CompletedList />
      </main>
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

.header-tools {
  display: flex;
  justify-content: flex-start;
  margin-top: 0.5rem;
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

.sync-status {
  padding: .3rem .65rem;
  border: 1px solid var(--color-border);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text-muted);
  font-size: 0.84rem;
  font-weight: 700;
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

  .header-tools {
    flex-wrap: wrap;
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
