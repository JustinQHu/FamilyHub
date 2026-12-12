<script setup>
import { ref } from 'vue'
import { accountAction } from '../services/account.js'

const props = defineProps({
  account: { type: Object, required: true },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})
defineEmits(['navigate'])

const familyName = ref('')
const showForm = ref(false)
const working = ref(false)
const error = ref('')

async function submit(action, values) {
  working.value = true
  error.value = ''
  try {
    await accountAction(action, values)
    window.location.assign(action === 'logout' ? '/' : '/app')
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : 'Something went wrong.'
    working.value = false
  }
}

function createFamily() {
  if (props.unsynced && !window.confirm('Some planner changes may not be synced. Switch families anyway?')) return
  void submit('create-family', { name: familyName.value })
}

function signOut() {
  if (props.unsynced && !window.confirm('Some planner changes may not be synced. Sign out anyway?')) return
  void submit('logout')
}
</script>

<template>
  <div class="app-home">
    <header>
      <p class="eyebrow">A LITTLE MORE TOGETHER</p>
      <h1>Hello{{ account.name ? `, ${account.name}` : '' }}</h1>
      <p v-if="account.activeFamily">Welcome to the {{ account.activeFamily.name }} space.</p>
    </header>

    <section v-if="account.activeFamily" class="tiles" aria-label="Your tools">
      <a class="tile" href="/planner/" @click="$emit('navigate', $event, '/planner/')">
        <strong>Activity Planner</strong>
        <span>Keep ideas together and choose your next adventure.</span>
      </a>
      <a class="tile" href="/sleep/" @click="$emit('navigate', $event, '/sleep/')">
        <strong>Sound Space</strong>
        <span>Find a little focus, rest, or calm whenever you need it.</span>
      </a>
    </section>

    <section v-if="account.invitations?.length" class="card invites" aria-labelledby="invites-heading">
      <h2 id="invites-heading">Pending invitations</h2>
      <ul>
        <li v-for="invite in account.invitations" :key="invite.id">
          <span><strong>{{ invite.familyName }}</strong><small>Invited by {{ invite.invitedBy }}</small></span>
          <button type="button" :disabled="working || busy" @click="submit('join-family', { invitationId: invite.id })">Join</button>
        </li>
      </ul>
    </section>

    <section v-if="!account.activeFamily" class="card" aria-labelledby="setup-heading">
      <h2 id="setup-heading">Start with a family</h2>
      <p v-if="!account.activeFamily">
        Create a family of your own, or wait for an invitation sent to {{ account.email }} and accept it to join.
      </p>
      <button v-if="!showForm" type="button" :disabled="working || busy" @click="showForm = true">Create a family</button>
      <form v-else @submit.prevent="createFamily">
        <label for="family-name">Family name</label>
        <input id="family-name" v-model="familyName" maxlength="100" placeholder="Family name" required autofocus>
        <button type="submit" :disabled="working || busy">Create family</button>
        <button type="button" class="secondary" @click="showForm = false">Cancel</button>
      </form>
      <button v-if="!account.activeFamily" type="button" class="secondary" :disabled="working || busy" @click="signOut">Sign out</button>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </section>
  </div>
</template>

<style scoped>
.invites ul { display: grid; gap: .75rem; margin: 1rem 0 0; padding: 0; list-style: none; }
.invites li { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.invites li span { display: grid; } .invites small { color: var(--color-text-muted); }
.invites li button { width: auto; margin: 0; padding: 0 1.2rem; }
.app-home { max-width: 900px; margin: 0 auto; padding: 2.5rem 0 4rem; }
.eyebrow { color: var(--color-primary-ink); font-size: .75rem; font-weight: 850; letter-spacing: .14em; }
h1 { margin: .4rem 0; color: var(--color-heading); font-size: clamp(2rem, 4vw, 3rem); letter-spacing: -.045em; }
header > p:not(.eyebrow) { color: var(--color-text-muted); font-size: 1.1rem; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1rem; margin-top: 2rem; }
.tile { display: grid; gap: .5rem; padding: 1.5rem; border: 1px solid var(--color-border); border-radius: 18px; background: var(--color-surface); box-shadow: 0 12px 32px #22345810; text-decoration: none; }
.tile:hover { border-color: var(--color-border-strong); }
.tile strong { color: var(--color-heading); font-size: 1.2rem; } .tile span { color: var(--color-text-muted); }
.card { max-width: 430px; margin-top: 2rem; padding: 1.75rem; border: 1px solid var(--color-border); border-radius: 22px; background: var(--color-surface); }
h2 { margin: 0; color: var(--color-heading); } .card p { color: var(--color-text-muted); }
label { display: block; margin: 1.2rem 0 .4rem; color: var(--color-text); font-weight: 700; }
input, button { width: 100%; min-height: 48px; border-radius: 10px; font: inherit; }
input { padding: .7rem .8rem; border: 1px solid var(--color-border-strong); background: var(--color-surface-soft); }
button { margin-top: .8rem; border: 0; background: #4658cb; color: #fff; font-weight: 800; cursor: pointer; }
button.secondary { background: var(--color-surface-mute); color: var(--color-text); }
button:disabled { opacity: .6; cursor: wait; }
.error { color: #a23550; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
</style>
