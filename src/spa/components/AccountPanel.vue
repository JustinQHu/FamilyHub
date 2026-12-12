<script setup>
import { ref } from 'vue'
import { accountAction } from '../services/account.js'

const props = defineProps({
  account: { type: Object, required: true },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})
const email = ref('')
const working = ref(false)
const message = ref('')
const error = ref('')

async function switchFamily(event) {
  const familyId = event.target.value
  if (props.unsynced && !window.confirm('Some planner changes may not be synced. Switch families anyway?')) {
    event.target.value = props.account.activeFamily.id
    return
  }
  working.value = true
  error.value = ''
  try {
    await accountAction('switch-family', { familyId })
    window.location.assign('/planner/')
  } catch (problem) {
    event.target.value = props.account.activeFamily.id
    error.value = problem instanceof Error ? problem.message : 'Could not switch families.'
    working.value = false
  }
}

async function invite() {
  working.value = true
  message.value = ''
  error.value = ''
  try {
    await accountAction('invite', { email: email.value, familyId: props.account.activeFamily.id })
    message.value = 'Invitation sent.'
    email.value = ''
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : 'Could not send the invitation.'
  } finally {
    working.value = false
  }
}
</script>

<template>
  <div class="account">
    <label for="active-family">FAMILY</label>
    <select id="active-family" :value="account.activeFamily.id" :disabled="working || busy" @change="switchFamily">
      <option v-for="family in account.families" :key="family.id" :value="family.id">{{ family.name }}</option>
    </select>
    <a href="/app">Create another family</a>
    <form v-if="account.activeFamily.role === 'owner'" @submit.prevent="invite">
      <label for="invite-email">INVITE BY EMAIL</label>
      <input id="invite-email" v-model="email" type="email" maxlength="254" autocomplete="email" placeholder="name@example.com" required>
      <button type="submit" :disabled="working">Send invitation</button>
    </form>
    <p v-if="message" role="status">{{ message }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.account { display: grid; gap: .45rem; padding: .25rem .25rem 0; }
label { display: block; margin: .5rem 0 .35rem; color: #adbbd1; font-size: .68rem; font-weight: 800; letter-spacing: .1em; }
input, select, button { width: 100%; min-height: 40px; padding: .55rem; border: 1px solid #53627a; border-radius: 8px; background: #243552; color: #fff; font: inherit; }
input::placeholder { color: #b7c4d6; }
button { margin-top: .4rem; cursor: pointer; font-weight: 700; }
button:hover:not(:disabled) { background: #344667; } button:disabled, select:disabled { opacity: .6; cursor: wait; }
a { color: #bcecea; font-size: .8rem; } p { margin: .2rem 0; color: #bcecea; font-size: .8rem; overflow-wrap: anywhere; } .error { color: #ffd1d8; }
:focus-visible { outline: 3px solid #85d9d8; outline-offset: 2px; }
</style>
