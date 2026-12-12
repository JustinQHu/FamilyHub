<template>
  <div class="planner-items-list">
    <div class="list-header">
      <h2>{{ title }}</h2>
      <div class="list-controls">
        <button
          type="button"
          class="filter-btn"
          :class="{ active: statusFilter === null }"
          @click="statusFilter = null"
        >
          All ({{ itemCount.total }})
        </button>
        <button
          type="button"
          class="filter-btn"
          :class="{ active: statusFilter === 'pending' }"
          @click="statusFilter = 'pending'"
        >
          Pending ({{ itemCount.pending }})
        </button>
        <button
          type="button"
          class="filter-btn"
          :class="{ active: statusFilter === 'completed' }"
          @click="statusFilter = 'completed'"
        >
          Completed ({{ itemCount.completed }})
        </button>
      </div>
    </div>

    <div v-if="loading" class="list-loading" role="status">
      <div class="spinner"></div>
      <p>Loading items...</p>
    </div>

    <div v-else-if="error" class="list-error" role="alert">
      <p>{{ error }}</p>
      <button type="button" class="btn btn-secondary" @click="reload">
        Try again
      </button>
    </div>

    <div v-else-if="filteredItems.length === 0" class="list-empty">
      <p v-if="statusFilter === 'pending'">
        No pending items. Add one to get started! 🎉
      </p>
      <p v-else-if="statusFilter === 'completed'">
        No completed items yet. Keep going! 💪
      </p>
      <p v-else>
        No items yet. Create your first one! 🚀
      </p>
    </div>

    <div v-else class="items-container">
      <PlannerItemCard
        v-for="item in filteredItems"
        :key="item.id"
        :item="item"
        :show-history="showHistory"
        @item-updated="handleItemUpdate"
        @item-deleted="handleItemDelete"
      />
    </div>

    <div v-if="itemCount.total > 0 && !loading" class="list-footer">
      <p class="stats">
        {{ statusFilter === 'pending' ? itemCount.pending : statusFilter === 'completed' ? itemCount.completed : itemCount.total }}
        item{{ itemCount.total !== 1 ? 's' : '' }}
        <span v-if="itemCount.completed > 0" class="completion-rate">
          • {{ Math.round((itemCount.completed / itemCount.total) * 100) }}% completed
        </span>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { usePlannerItemsStore } from '@/stores/PlannerItemsStore'
import { useSyncStore } from '@/stores/SyncStore'
import PlannerItemCard from './PlannerItemCard.vue'

const props = defineProps({
  title: {
    type: String,
    default: 'Activity Items'
  },
  showHistory: {
    type: Boolean,
    default: false
  }
})

const plannerStore = usePlannerItemsStore()
const syncStore = useSyncStore()

const statusFilter = ref(null)
const loading = ref(false)
const error = ref(null)

const filteredItems = computed(() => {
  if (statusFilter.value === null) {
    return plannerStore.items
  }
  return plannerStore.items.filter(item => item.status === statusFilter.value)
})

const itemCount = computed(() => plannerStore.itemCount)

async function loadItems() {
  loading.value = true
  error.value = null
  try {
    await plannerStore.loadItems(statusFilter.value)
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function handleItemUpdate(itemId) {
  // Items are automatically updated in the store
  syncStore.addToast('Item updated', 'success')
}

function handleItemDelete(itemId) {
  // Item is automatically removed from store
  if (filteredItems.value.length === 0) {
    statusFilter.value = null
  }
}

async function reload() {
  await loadItems()
}

// Load items on mount
await loadItems()
</script>

<style scoped>
.planner-items-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.list-header {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

h2 {
  margin: 0;
  font-size: 1.5rem;
  color: #29364e;
  font-weight: 700;
}

.list-controls {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.filter-btn {
  padding: 0.65rem 1.25rem;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  background: #fff;
  color: #6c757d;
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
  transition: all 0.2s;
}

.filter-btn:hover {
  border-color: #85d9d8;
  color: #29364e;
}

.filter-btn.active {
  background: #85d9d8;
  color: #fff;
  border-color: #85d9d8;
}

.list-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
  padding: 3rem 1rem;
  color: #6c757d;
}

.spinner {
  display: inline-block;
  width: 32px;
  height: 32px;
  border: 3px solid #e9ecef;
  border-top-color: #85d9d8;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.list-error {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  align-items: center;
  padding: 2rem 1rem;
  background: #fff3cd;
  border: 1px solid #ffc107;
  border-radius: 8px;
  color: #856404;
  text-align: center;
}

.list-error p {
  margin: 0;
}

.btn-secondary {
  padding: 0.65rem 1.5rem;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  background: #fff;
  color: #6c757d;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-secondary:hover {
  background: #e9ecef;
  border-color: #adb5bd;
}

.list-empty {
  padding: 3rem 1rem;
  text-align: center;
  color: #6c757d;
  font-size: 1.1rem;
}

.list-empty p {
  margin: 0;
}

.items-container {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.list-footer {
  padding-top: 1rem;
  border-top: 1px solid #e9ecef;
  text-align: center;
}

.stats {
  margin: 0;
  font-size: 0.95rem;
  color: #6c757d;
}

.completion-rate {
  font-weight: 600;
  color: #28a745;
}

@media (max-width: 650px) {
  .list-controls {
    gap: 0.5rem;
  }

  .filter-btn {
    flex: 1;
    min-width: 100px;
    padding: 0.5rem 0.75rem;
    font-size: 0.85rem;
  }

  h2 {
    font-size: 1.3rem;
  }
}
</style>
