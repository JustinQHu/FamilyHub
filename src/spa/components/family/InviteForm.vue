<template>
  <div class="invite-form">
    <form @submit.prevent="submitForm">
      <div class="form-group">
        <label for="email">Invite by email</label>
        <div class="email-input-group">
          <input
            id="email"
            v-model="formData.email"
            type="email"
            placeholder="friend@example.com"
            required
            :disabled="submitting"
            maxlength="255"
          />
          <button
            type="submit"
            class="btn btn-primary"
            :disabled="submitting || !formData.email.trim()"
          >
            <span v-if="submitting" class="spinner"></span>
            {{ submitting ? 'Sending...' : 'Invite' }}
          </button>
        </div>
      </div>

      <p v-if="error" class="error-message" role="alert">{{ error }}</p>
      <p v-if="success" class="success-message" role="status">
        Invitation sent to {{ formData.email }}!
      </p>
    </form>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useFamilyStore } from '@/stores/FamilyStore'
import { useSyncStore } from '@/stores/SyncStore'

const familyStore = useFamilyStore()
const syncStore = useSyncStore()

const formData = reactive({
  email: ''
})

const submitting = ref(false)
const error = ref(null)
const success = ref(false)

async function submitForm() {
  if (!formData.email.trim()) return

  submitting.value = true
  error.value = null
  success.value = false

  try {
    await familyStore.inviteMember(formData.email.trim())
    success.value = true
    formData.email = ''
    syncStore.addToast(`Invitation sent to ${formData.email}`, 'success')
    
    // Clear success message after 3 seconds
    setTimeout(() => {
      success.value = false
    }, 3000)
  } catch (err) {
    error.value = err.message || 'Failed to send invitation'
    syncStore.addToast(error.value, 'error')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.invite-form {
  padding: 1.5rem;
  background: #f8f9fa;
  border-radius: 10px;
  border: 1px solid #e9ecef;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

label {
  font-weight: 600;
  font-size: 0.95rem;
  color: #29364e;
}

.email-input-group {
  display: flex;
  gap: 0.75rem;
}

input {
  flex: 1;
  padding: 0.75rem;
  border: 1px solid #dee2e6;
  border-radius: 8px;
  font-size: 1rem;
  font-family: inherit;
  transition: border-color 0.2s, box-shadow 0.2s;
}

input:focus {
  outline: none;
  border-color: #85d9d8;
  box-shadow: 0 0 0 3px rgba(133, 217, 216, 0.1);
}

input:disabled {
  background: #e9ecef;
  color: #6c757d;
  cursor: not-allowed;
}

.btn {
  padding: 0.75rem 1.5rem;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  font-size: 0.95rem;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  white-space: nowrap;
}

.btn-primary {
  background: #85d9d8;
  color: #fff;
}

.btn-primary:hover:not(:disabled) {
  background: #6bbcba;
  transform: translateY(-1px);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.spinner {
  display: inline-block;
  width: 14px;
  height: 14px;
  border: 2px solid #fff;
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.error-message {
  color: #dc3545;
  font-size: 0.9rem;
  margin: 0.75rem 0 0 0;
}

.success-message {
  color: #28a745;
  font-size: 0.9rem;
  margin: 0.75rem 0 0 0;
}

@media (max-width: 650px) {
  .invite-form {
    padding: 1rem;
  }

  .email-input-group {
    flex-direction: column;
  }

  .btn {
    width: 100%;
    justify-content: center;
  }
}
</style>
