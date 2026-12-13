<template>
  <transition-group name="toast" tag="div" class="toast-container">
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="toast"
      :class="toast.type"
      role="alert"
      aria-live="polite"
    >
      <span class="toast-icon">
        {{ iconForType(toast.type) }}
      </span>
      <span class="toast-message">{{ toast.message }}</span>
      <button
        type="button"
        class="toast-close"
        @click="syncStore.removeToast(toast.id)"
        :aria-label="t('toast.close')"
      >
        ×
      </button>
    </div>
  </transition-group>
</template>

<script setup>
import { computed } from 'vue'
import { useSyncStore } from '@/stores/SyncStore'
import { t } from '../services/i18n.js'

const syncStore = useSyncStore()

const toasts = computed(() => syncStore.toastMessages)

function iconForType(type) {
  const icons = {
    success: '✓',
    error: '✕',
    info: 'ℹ',
    warning: '!'
  }
  return icons[type] || 'ℹ'
}
</script>

<style scoped>
.toast-container {
  position: fixed;
  bottom: 1.5rem;
  right: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  z-index: 10000;
  max-width: 400px;
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.25rem;
  background: var(--color-surface);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  border-left: 4px solid var(--color-border);
  font-weight: 500;
  font-size: 0.95rem;
  color: var(--color-text);
  pointer-events: auto;
  animation: slideIn 0.3s ease-out;
}

@keyframes slideIn {
  from {
    transform: translateX(400px);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.toast.success {
  border-left-color: #28a745;
  background: var(--color-surface-soft);
}

.toast.success .toast-icon {
  color: #28a745;
}

.toast.error {
  border-left-color: #dc3545;
  background: var(--color-danger-soft);
}

.toast.error .toast-icon {
  color: #dc3545;
}

.toast.info {
  border-left-color: #85d9d8;
  background: var(--color-surface-soft);
}

.toast.info .toast-icon {
  color: #85d9d8;
}

.toast.warning {
  border-left-color: #ffc107;
  background: var(--color-surface-soft);
}

.toast.warning .toast-icon {
  color: #ffc107;
}

.toast-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  font-weight: 700;
  font-size: 1.1rem;
  flex: 0 0 auto;
}

.toast-message {
  flex: 1;
  line-height: 1.4;
}

.toast-close {
  flex: 0 0 auto;
  width: 32px;
  height: 32px;
  padding: 0;
  margin-left: 1rem;
  border: none;
  background: transparent;
  color: var(--color-text-muted);
  font-size: 1.5rem;
  line-height: 1;
  cursor: pointer;
  transition: color 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
}

.toast-close:hover {
  color: var(--color-text);
}

.toast-enter-active,
.toast-leave-active {
  transition: all 0.3s ease;
}

.toast-enter-from {
  transform: translateX(400px);
  opacity: 0;
}

.toast-leave-to {
  transform: translateX(400px);
  opacity: 0;
}

@media (max-width: 650px) {
  .toast-container {
    left: 1rem;
    right: 1rem;
    max-width: none;
    bottom: 1rem;
  }

  .toast {
    gap: 0.75rem;
    padding: 0.9rem 1rem;
    font-size: 0.9rem;
  }

  .toast-close {
    width: 28px;
    height: 28px;
    margin-left: 0.75rem;
    font-size: 1.3rem;
  }
}
</style>
