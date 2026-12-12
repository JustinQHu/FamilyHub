<template>
  <div class="appliance-card">
    <div class="appliance-header">
      <div class="appliance-icon" :title="appliance.name">
        {{ appliance.icon }}
      </div>
      <div class="appliance-info">
        <h3>{{ appliance.name }}</h3>
        <p class="appliance-desc">{{ appliance.description }}</p>
      </div>
    </div>

    <div class="appliance-category">
      <span class="category-badge">{{ appliance.category }}</span>
    </div>

    <div class="appliance-actions">
      <button
        type="button"
        class="btn-toggle"
        :class="{ enabled: appliance.enabled }"
        @click="toggle"
        :disabled="actionLoading"
        :title="`${appliance.enabled ? 'Disable' : 'Enable'} ${appliance.name}`"
      >
        <span v-if="actionLoading" class="spinner"></span>
        <span v-else>
          {{ appliance.enabled ? '✓ On' : '○ Off' }}
        </span>
      </button>

      <button
        type="button"
        class="btn-favorite"
        :class="{ favorited: isFavorited }"
        @click="toggleFavorite"
        :disabled="actionLoading"
        :title="`${isFavorited ? 'Remove from' : 'Add to'} favorites`"
      >
        <span v-if="actionLoading" class="spinner"></span>
        <span v-else>
          {{ isFavorited ? '★' : '☆' }}
        </span>
      </button>
    </div>

    <p v-if="error" class="error-message" role="alert">{{ error }}</p>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useAppliancesStore } from '@/stores/AppliancesStore'
import { useSyncStore } from '@/stores/SyncStore'

const props = defineProps({
  appliance: {
    type: Object,
    required: true
  }
})

const appliancesStore = useAppliancesStore()
const syncStore = useSyncStore()

const actionLoading = ref(false)
const error = ref(null)

const isFavorited = computed(() => 
  appliancesStore.favorites.includes(props.appliance.id)
)

async function toggle() {
  actionLoading.value = true
  error.value = null
  try {
    await appliancesStore.toggleAppliance(
      props.appliance.id,
      !props.appliance.enabled
    )
    const action = props.appliance.enabled ? 'enabled' : 'disabled'
    syncStore.addToast(`${props.appliance.name} ${action}`, 'success')
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}

async function toggleFavorite() {
  actionLoading.value = true
  error.value = null
  try {
    if (isFavorited.value) {
      await appliancesStore.removeFavorite(props.appliance.id)
      syncStore.addToast(`Removed from favorites`, 'success')
    } else {
      await appliancesStore.addFavorite(props.appliance.id)
      syncStore.addToast(`Added to favorites`, 'success')
    }
  } catch (err) {
    error.value = err.message
    syncStore.addToast(error.value, 'error')
  } finally {
    actionLoading.value = false
  }
}
</script>

<style scoped>
.appliance-card {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.25rem;
  background: #fff;
  border: 1px solid #e9ecef;
  border-radius: 10px;
  transition: all 0.2s;
}

.appliance-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  border-color: #dee2e6;
}

.appliance-header {
  display: flex;
  gap: 1rem;
  align-items: flex-start;
}

.appliance-icon {
  font-size: 2.5rem;
  flex: 0 0 50px;
  text-align: center;
  line-height: 1;
}

.appliance-info {
  flex: 1;
  min-width: 0;
}

h3 {
  margin: 0 0 0.25rem 0;
  font-size: 1.1rem;
  color: #29364e;
  font-weight: 700;
}

.appliance-desc {
  margin: 0;
  font-size: 0.9rem;
  color: #6c757d;
  line-height: 1.4;
}

.appliance-category {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.category-badge {
  display: inline-block;
  padding: 0.3rem 0.8rem;
  background: #e9ecef;
  color: #495057;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
}

.appliance-actions {
  display: flex;
  gap: 0.75rem;
}

.btn-toggle,
.btn-favorite {
  flex: 1;
  padding: 0.65rem 1rem;
  border: 2px solid #e9ecef;
  border-radius: 8px;
  background: #fff;
  color: #6c757d;
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  min-height: 40px;
}

.btn-toggle:hover:not(:disabled),
.btn-favorite:hover:not(:disabled) {
  border-color: #85d9d8;
  color: #29364e;
}

.btn-toggle.enabled {
  background: #85d9d8;
  color: #fff;
  border-color: #85d9d8;
}

.btn-favorite.favorited {
  background: #ffc107;
  color: #fff;
  border-color: #ffc107;
}

.btn-toggle:disabled,
.btn-favorite:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  width: 14px;
  height: 14px;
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

@media (max-width: 650px) {
  .appliance-card {
    padding: 1rem;
  }

  .appliance-header {
    gap: 0.75rem;
  }

  .appliance-icon {
    font-size: 2rem;
    flex: 0 0 40px;
  }

  h3 {
    font-size: 1rem;
  }

  .appliance-desc {
    font-size: 0.85rem;
  }

  .btn-toggle,
  .btn-favorite {
    padding: 0.5rem 0.75rem;
    font-size: 0.85rem;
  }
}
</style>
