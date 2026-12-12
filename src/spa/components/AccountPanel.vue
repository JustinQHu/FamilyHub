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
const creating = ref(false)
const familyName = ref('')
const createError = ref('')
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
    window.location.reload()
  } catch (problem) {
    event.target.value = props.account.activeFamily.id
    error.value = problem instanceof Error ? problem.message : 'Could not switch families.'
    working.value = false
  }
}

async function createFamily() {
  if (props.unsynced && !window.confirm('Some planner changes may not be synced. Switch families anyway?')) return
  working.value = true
  createError.value = ''
  try {
    await accountAction('create-family', { name: familyName.value.trim() })
    window.location.assign('/app')
  } catch (problem) {
    createError.value = problem instanceof Error ? problem.message : 'Could not create the family.'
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
    <button type="button" class="link" @click="creating = true">Create another family</button>
    <Teleport to="body">
      <div v-if="creating" class="backdrop" @click.self="creating = false" @keydown.esc="creating = false">
        <form class="modal" role="dialog" aria-modal="true" aria-labelledby="create-family-title" @submit.prevent="createFamily">
          <h2 id="create-family-title">Create another family</h2>
          <label for="new-family-name">Family name</label>
          <input id="new-family-name" v-model="familyName" maxlength="100" required autofocus>
          <p v-if="createError" class="error" role="alert">{{ createError }}</p>
          <div class="buttons">
            <button type="button" class="cancel" @click="creating = false">Cancel</button>
            <button type="submit" :disabled="working">Create family</button>
          </div>
        </form>
      </div>
    </Teleport>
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
button.link { width: auto; min-height: 0; margin: 0; padding: 0; border: 0; background: none; color: #bcecea; font-size: .8rem; font-weight: 400; text-align: left; text-decoration: underline; }
.backdrop { position: fixed; inset: 0; z-index: 50; display: grid; place-items: center; padding: 1rem; background: #0f172a99; }
.modal { width: min(100%, 24rem); padding: 1.75rem; border-radius: 18px; background: #fff; box-shadow: 0 24px 60px #0f172a55; }
.modal h2 { margin: 0; color: #17233c; font-size: 1.3rem; }
.modal label { margin: 1.2rem 0 .4rem; color: #29364e; font-size: .85rem; letter-spacing: 0; }
.modal input { border-color: #c4d0e1; background: #f5f7fc; color: #17233c; }
.modal .error { color: #a23550; }
.modal .buttons { display: flex; gap: .6rem; margin-top: 1rem; }
.modal .buttons button { margin: 0; border: 0; background: #4658cb; color: #fff; }
.modal .buttons button:hover:not(:disabled) { background: #3748b3; }
.modal .buttons .cancel { background: #edf1fa; color: #29364e; }
</style>
