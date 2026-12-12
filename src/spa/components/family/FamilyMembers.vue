<template>
  <div class="family-members">
    <div class="members-header">
      <h2>Family Members</h2>
      <p v-if="currentFamily" class="family-name">{{ currentFamily.name }}</p>
    </div>

    <div v-if="loading" class="members-loading" role="status">
      <div class="spinner"></div>
      <p>Loading family information...</p>
    </div>

    <div v-else-if="error" class="members-error" role="alert">
      <p>{{ error }}</p>
    </div>

    <div v-else>
      <div v-if="members.length > 0" class="members-list">
        <div
          v-for="member in members"
          :key="member.id"
          class="member-card"
        >
          <div class="member-info">
            <div class="member-email">{{ member.email }}</div>
            <div v-if="member.role" class="member-role" :class="member.role">
              {{ member.role.charAt(0).toUpperCase() + member.role.slice(1) }}
            </div>
          </div>
          <div v-if="member.joinedAt" class="member-joined">
            Joined {{ formatDate(member.joinedAt) }}
          </div>
        </div>
      </div>

      <div v-else class="members-empty">
        <p>No family members yet. Invite someone to join!</p>
      </div>

      <div v-if="isFamilyOwner" class="invite-section">
        <h3>Invite New Member</h3>
        <InviteForm />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useFamilyStore } from '@/stores/FamilyStore'
import InviteForm from './InviteForm.vue'

const familyStore = useFamilyStore()

const loading = ref(false)
const error = ref(null)

const currentFamily = computed(() => familyStore.currentFamily)
const members = computed(() => familyStore.members)
const isFamilyOwner = computed(() => familyStore.isFamilyOwner)

function formatDate(dateStr) {
  const date = new Date(dateStr)
  return date.toLocaleDateString('en-US', { 
    year: 'numeric',
    month: 'short', 
    day: 'numeric' 
  })
}

async function loadMembers() {
  loading.value = true
  error.value = null
  try {
    // Members data would be loaded from family store
    // For now, we just load the family info
    if (!currentFamily.value) {
      await familyStore.loadFamily()
    }
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

// Load on mount
await loadMembers()
</script>

<style scoped>
.family-members {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.members-header {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

h2 {
  margin: 0;
  font-size: 1.5rem;
  color: #29364e;
  font-weight: 700;
}

.family-name {
  margin: 0;
  font-size: 1rem;
  color: #6c757d;
}

h3 {
  margin: 0 0 1rem 0;
  font-size: 1.15rem;
  color: #29364e;
  font-weight: 700;
}

.members-loading {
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

.members-error {
  padding: 1.5rem;
  background: #fff3cd;
  border: 1px solid #ffc107;
  border-radius: 8px;
  color: #856404;
}

.members-error p {
  margin: 0;
}

.members-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 1rem;
  background: #f8f9fa;
  border-radius: 10px;
  border: 1px solid #e9ecef;
}

.member-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #e9ecef;
}

.member-info {
  display: flex;
  align-items: center;
  gap: 1rem;
  min-width: 0;
}

.member-email {
  font-weight: 600;
  color: #29364e;
  word-break: break-word;
}

.member-role {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.5px;
  white-space: nowrap;
}

.member-role.owner {
  background: #85d9d8;
  color: #fff;
}

.member-role.member {
  background: #e9ecef;
  color: #495057;
}

.member-joined {
  font-size: 0.85rem;
  color: #6c757d;
  white-space: nowrap;
}

.members-empty {
  padding: 2rem 1rem;
  text-align: center;
  color: #6c757d;
}

.members-empty p {
  margin: 0;
}

.invite-section {
  padding: 2rem;
  background: #f8f9fa;
  border-radius: 10px;
  border: 1px solid #e9ecef;
}

@media (max-width: 650px) {
  .member-card {
    flex-direction: column;
    align-items: flex-start;
    gap: 0.75rem;
  }

  .member-info {
    flex-direction: column;
    gap: 0.5rem;
  }

  .member-role {
    align-self: flex-start;
  }

  .member-joined {
    width: 100%;
  }

  .invite-section {
    padding: 1.5rem;
  }

  h2 {
    font-size: 1.3rem;
  }

  h3 {
    font-size: 1rem;
  }
}
</style>
