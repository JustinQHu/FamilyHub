<template>
  <div class="appliances-list">
    <div class="list-header">
      <h2>Appliances</h2>
      <div class="list-controls">
        <input
          type="text"
          v-model="searchQuery"
          placeholder="Search appliances..."
          class="search-input"
        />
        <select v-model="categoryFilter" class="category-select">
          <option value="">All Categories</option>
          <option v-for="category in categories" :key="category" :value="category">
            {{ category }}
          </option>
        </select>
      </div>
    </div>

    <div v-if="showFavoritesFirst && favoriteAppliances.length > 0" class="favorites-section">
      <h3>Your Favorites</h3>
      <div class="appliances-grid">
        <ApplianceCard
          v-for="appliance in favoriteAppliances"
          :key="appliance.id"
          :appliance="appliance"
        />
      </div>
    </div>

    <div v-if="loading" class="list-loading" role="status">
      <div class="spinner"></div>
      <p>Loading appliances...</p>
    </div>

    <div v-else-if="error" class="list-error" role="alert">
      <p>{{ error }}</p>
      <button type="button" class="btn btn-secondary" @click="reload">
        Try again
      </button>
    </div>

    <div v-else-if="filteredAppliances.length === 0" class="list-empty">
      <p v-if="searchQuery || categoryFilter">
        No appliances match your filters.
      </p>
      <p v-else>
        No appliances available.
      </p>
    </div>

    <div v-else>
      <div
        v-for="(applianceGroup, groupName) in groupedAppliances"
        :key="groupName"
        class="category-group"
      >
        <h3>{{ groupName }}</h3>
        <div class="appliances-grid">
          <ApplianceCard
            v-for="appliance in applianceGroup"
            :key="appliance.id"
            :appliance="appliance"
          />
        </div>
      </div>
    </div>

    <div v-if="appliances.length > 0 && !loading" class="list-footer">
      <p class="stats">
        {{ filteredAppliances.length }} of {{ appliances.length }} appliances
        <span v-if="enabledCount > 0" class="enabled-count">
          • {{ enabledCount }} enabled
        </span>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useAppliancesStore } from '@/stores/AppliancesStore'
import { useSyncStore } from '@/stores/SyncStore'
import ApplianceCard from './ApplianceCard.vue'

const props = defineProps({
  showFavoritesFirst: {
    type: Boolean,
    default: true
  }
})

const appliancesStore = useAppliancesStore()
const syncStore = useSyncStore()

const searchQuery = ref('')
const categoryFilter = ref('')
const loading = ref(false)
const error = ref(null)

const appliances = computed(() => appliancesStore.appliances)
const favoriteAppliances = computed(() => appliancesStore.favoriteAppliances)

const categories = computed(() => {
  const cats = new Set()
  appliances.value.forEach(app => {
    if (app.category) cats.add(app.category)
  })
  return Array.from(cats).sort()
})

const filteredAppliances = computed(() => {
  let filtered = appliances.value

  if (categoryFilter.value) {
    filtered = filtered.filter(app => app.category === categoryFilter.value)
  }

  if (searchQuery.value) {
    const query = searchQuery.value.toLowerCase()
    filtered = filtered.filter(app => 
      app.name.toLowerCase().includes(query) ||
      app.description.toLowerCase().includes(query)
    )
  }

  return filtered
})

const groupedAppliances = computed(() => {
  const grouped = {}
  filteredAppliances.value.forEach(app => {
    const category = app.category || 'Other'
    if (!grouped[category]) {
      grouped[category] = []
    }
    grouped[category].push(app)
  })
  
  // Sort categories alphabetically
  const sorted = {}
  Object.keys(grouped).sort().forEach(key => {
    sorted[key] = grouped[key]
  })
  
  return sorted
})

const enabledCount = computed(() => 
  appliances.value.filter(app => app.enabled).length
)

async function loadAppliances() {
  loading.value = true
  error.value = null
  try {
    await appliancesStore.loadAppliances(categoryFilter.value || null, searchQuery.value || null)
    await appliancesStore.loadFavorites()
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function reload() {
  await loadAppliances()
}

// Load on mount
await loadAppliances()
</script>

<style scoped>
.appliances-list {
  display: flex;
  flex-direction: column;
  gap: 2rem;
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

.search-input,
.category-select {
  padding: 0.65rem 1rem;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  font-size: 0.95rem;
  font-family: inherit;
  transition: all 0.2s;
}

.search-input {
  flex: 1;
  min-width: 200px;
}

.search-input:focus,
.category-select:focus {
  outline: none;
  border-color: #85d9d8;
  box-shadow: 0 0 0 3px rgba(133, 217, 216, 0.1);
}

h3 {
  margin: 0 0 1rem 0;
  font-size: 1.15rem;
  color: #29364e;
  font-weight: 700;
}

.favorites-section {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.5rem;
  background: #fffbf0;
  border: 1px solid #ffe0b2;
  border-radius: 10px;
}

.category-group {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.appliances-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 1rem;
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

.enabled-count {
  font-weight: 600;
  color: #85d9d8;
}

@media (max-width: 1024px) {
  .appliances-grid {
    grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  }
}

@media (max-width: 650px) {
  .appliances-grid {
    grid-template-columns: 1fr;
  }

  .list-controls {
    flex-direction: column;
  }

  .search-input,
  .category-select {
    width: 100%;
  }

  .favorites-section {
    padding: 1rem;
  }

  h2 {
    font-size: 1.3rem;
  }

  h3 {
    font-size: 1rem;
  }
}
</style>
