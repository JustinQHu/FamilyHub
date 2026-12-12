<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="header-content">
        <div class="header-text">
          <p class="welcome">Make a little memory today</p>
          <h1>Activity Planner</h1>
        </div>
        <div class="header-tabs">
          <button
            v-for="tab in tabs"
            :key="tab"
            type="button"
            class="tab-btn"
            :class="{ active: activeTab === tab }"
            @click="activeTab = tab"
          >
            {{ tab === 'items' ? '📋 Items' : '🔌 Appliances' }}
          </button>
        </div>
      </div>
    </header>

    <main class="planner-main">
      <!-- Planner Items Tab -->
      <section v-show="activeTab === 'items'" class="tab-content">
        <div class="planner-section">
          <PlannerItemCreate @item-created="handleItemCreated" />
          <PlannerItemList
            title="Activity Items"
            :show-history="showItemHistory"
          />
        </div>
      </section>

      <!-- Appliances Tab -->
      <section v-show="activeTab === 'appliances'" class="tab-content">
        <div class="appliances-section">
          <AppliancesList :show-favorites-first="true" />
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import PlannerItemCreate from '@/components/planner/PlannerItemCreate.vue'
import PlannerItemList from '@/components/planner/PlannerItemList.vue'
import AppliancesList from '@/components/appliances/AppliancesList.vue'

const activeTab = ref('items')
const showItemHistory = ref(false)
const tabs = ['items', 'appliances']

function handleItemCreated(item) {
  // Item is automatically added to store
  // This can be used for additional actions if needed
}
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
  padding: 2rem 0;
}

.app-header {
  margin-bottom: 2rem;
  padding: 0 clamp(1.25rem, 3vw, 2.5rem);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 2rem;
}

.header-text {
  flex: 1;
  min-width: 0;
}

.welcome {
  margin: 0 0 0.5rem 0;
  font-size: 0.95rem;
  font-weight: 600;
  color: #6c757d;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

h1 {
  margin: 0;
  font-size: clamp(1.75rem, 5vw, 2.5rem);
  font-weight: 800;
  color: #29364e;
}

.header-tabs {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.tab-btn {
  padding: 0.65rem 1.25rem;
  border: 2px solid #e9ecef;
  border-radius: 8px;
  background: #fff;
  color: #6c757d;
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.tab-btn:hover {
  border-color: #85d9d8;
  color: #29364e;
}

.tab-btn.active {
  background: #85d9d8;
  color: #fff;
  border-color: #85d9d8;
}

.planner-main {
  padding: 0 clamp(1.25rem, 3vw, 2.5rem);
}

.tab-content {
  animation: fadeIn 0.3s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.planner-section,
.appliances-section {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

@media (max-width: 1024px) {
  .header-content {
    flex-direction: column;
    gap: 1.5rem;
  }

  .header-tabs {
    justify-content: flex-start;
  }

  .tab-btn {
    padding: 0.6rem 1rem;
    font-size: 0.9rem;
  }
}

@media (max-width: 650px) {
  .app-shell {
    padding: 1.5rem 0;
  }

  .app-header {
    margin-bottom: 1.5rem;
    padding: 0 1rem;
  }

  .header-content {
    gap: 1rem;
  }

  .welcome {
    font-size: 0.85rem;
  }

  h1 {
    font-size: 1.5rem;
  }

  .header-tabs {
    gap: 0.4rem;
  }

  .tab-btn {
    flex: 1;
    padding: 0.5rem 0.8rem;
    font-size: 0.85rem;
  }

  .planner-main {
    padding: 0 1rem;
  }

  .planner-section,
  .appliances-section {
    gap: 1.5rem;
  }
}
</style>
