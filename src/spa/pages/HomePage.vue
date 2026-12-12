<script setup>
import { onMounted, ref } from 'vue'
import { accountAction } from '../services/account.js'

const props = defineProps({
  account: { type: Object, default: null },
  verificationToken: { type: String, default: '' },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})

const email = ref('')
const familyName = ref('')
const working = ref(false)
const message = ref('')
const error = ref('')
const linkInfo = ref(null)

onMounted(async () => {
  if (!props.verificationToken) return
  working.value = true
  try {
    linkInfo.value = (await accountAction('inspect-link', { token: props.verificationToken })).link
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : 'Could not verify this link.'
  } finally {
    working.value = false
  }
})

async function submit(action, values) {
  working.value = true
  message.value = ''
  error.value = ''
  try {
    await accountAction(action, values)
    if (action === 'request-link') {
      message.value = 'Check your email for a secure sign-in link. It expires in 15 minutes.'
    } else if (action === 'logout') {
      window.location.assign('/')
    } else {
      window.location.assign('/planner/')
    }
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : 'Something went wrong.'
  } finally {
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
  <div class="home">
    <header>
      <a class="brand" href="/"><span>F</span> FamilyHub</a>
      <a v-if="account?.activeFamily" class="header-link" href="/planner/">Open your space →</a>
    </header>
    <main>
      <section class="intro">
        <p class="eyebrow">A LITTLE MORE TOGETHER</p>
        <h1>Make room for what matters.</h1>
        <p>Bring your family together with simple tools for shared plans and quieter moments.</p>
        <div class="features">
          <article><strong>Activity Planner</strong><span>Keep ideas together and choose your next adventure.</span></article>
          <article><strong>Sound Space</strong><span>Find a little focus, rest, or calm whenever you need it.</span></article>
        </div>
      </section>
      <section class="card" aria-labelledby="account-heading">
        <template v-if="verificationToken">
          <h2 id="account-heading">Finish signing in</h2>
          <p v-if="linkInfo">Continue as <strong>{{ linkInfo.email }}</strong><template v-if="linkInfo.familyName"> and join {{ linkInfo.familyName }}</template>.</p>
          <p v-else-if="working">Checking your link…</p>
          <button type="button" :disabled="working || !linkInfo" @click="submit('confirm-link', { token: verificationToken })">Confirm and continue</button>
          <a class="back" href="/">Back to sign in</a>
        </template>
        <template v-else-if="!account">
          <h2 id="account-heading">Welcome to FamilyHub</h2>
          <p>Sign in or create an account with a secure link sent to your email. No password needed.</p>
          <form @submit.prevent="submit('request-link', { email })">
            <label for="account-email">Email address</label>
            <input id="account-email" v-model="email" type="email" autocomplete="email" maxlength="254" required>
            <button type="submit" :disabled="working">Email me a sign-in link</button>
          </form>
        </template>
        <template v-else>
          <h2 id="account-heading">Your family space</h2>
          <p>Signed in as {{ account.email }}.</p>
          <a v-if="account.activeFamily" class="button" href="/planner/">Open {{ account.activeFamily.name }}</a>
          <p v-else-if="account.families.length">Choose a family below to open your space.</p>
          <p v-else>Create a family, or open an invitation sent to your email.</p>
          <form v-if="account.families.length && !account.activeFamily" @submit.prevent="submit('switch-family', { familyId: $event.target.elements.family.value })">
            <label for="choose-family">Family</label>
            <select id="choose-family" name="family" required>
              <option v-for="family in account.families" :key="family.id" :value="family.id">{{ family.name }}</option>
            </select>
            <button type="submit" :disabled="working || busy">Open family</button>
          </form>
          <form @submit.prevent="createFamily">
            <label for="family-name">Create a family</label>
            <input id="family-name" v-model="familyName" maxlength="100" placeholder="Family name" required>
            <button type="submit" :disabled="working || busy">Create family</button>
          </form>
          <button type="button" class="secondary" :disabled="working || busy" @click="signOut">Sign out</button>
        </template>
        <p v-if="message" class="message" role="status">{{ message }}</p>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
      </section>
    </main>
  </div>
</template>

<style scoped>
.home { min-height: 100vh; padding: 1.5rem clamp(1.25rem, 5vw, 5rem) 4rem; background: radial-gradient(circle at 85% 0%, #e1e6fd, transparent 32rem), #f5f8fc; }
header { display: flex; justify-content: space-between; align-items: center; gap: 1rem; max-width: 1200px; margin: auto; }
.brand { display: flex; align-items: center; gap: .65rem; color: #17233c; font-size: 1.25rem; font-weight: 850; text-decoration: none; }
.brand span { display: grid; width: 40px; height: 40px; place-items: center; border-radius: 12px; background: linear-gradient(135deg, #85d9d8, #a9a7f5); }
.header-link { color: #3849b5; font-weight: 750; text-decoration: none; }
main { display: grid; grid-template-columns: minmax(0, 1fr) minmax(280px, 430px); gap: clamp(2rem, 8vw, 7rem); align-items: center; max-width: 1200px; margin: clamp(3rem, 10vh, 7rem) auto 0; }
.eyebrow { color: #5263c8; font-size: .75rem; font-weight: 850; letter-spacing: .14em; }
h1 { max-width: 12ch; margin: .5rem 0 1.25rem; color: #17233c; font-size: clamp(2.7rem, 6vw, 5rem); line-height: 1.04; letter-spacing: -.055em; }
.intro > p:not(.eyebrow) { max-width: 35rem; color: #52627c; font-size: 1.15rem; }
.features { display: grid; grid-template-columns: repeat(2, 1fr); gap: 1rem; margin-top: 2rem; }
article { display: grid; gap: .45rem; padding: 1rem; border: 1px solid #dfe7f3; border-radius: 14px; background: #ffffffa8; }
article strong { color: #25365a; } article span { color: #66758a; font-size: .9rem; }
.card { padding: clamp(1.5rem, 4vw, 2.25rem); border: 1px solid #dce4f0; border-radius: 22px; background: #fff; box-shadow: 0 18px 48px #22345814; }
h2 { margin: 0; color: #17233c; font-size: 1.65rem; letter-spacing: -.04em; }
.card p { color: #5b6980; }
label { display: block; margin: 1.4rem 0 .4rem; color: #29364e; font-weight: 700; }
input, select, button, .button { width: 100%; min-height: 48px; border-radius: 10px; font: inherit; }
input, select { padding: .7rem .8rem; border: 1px solid #c4d0e1; background: #f5f7fc; color: #17233c; }
button, .button { display: block; margin-top: .8rem; padding: .7rem; border: 0; background: #4658cb; color: #fff; text-align: center; text-decoration: none; font-weight: 800; cursor: pointer; }
button:hover:not(:disabled), .button:hover { background: #3748b3; } button:disabled { opacity: .6; cursor: wait; }
button.secondary { background: #edf1fa; color: #29364e; } button.secondary:hover:not(:disabled) { background: #dfe6f5; }
.back { display: inline-block; margin-top: 1rem; color: #3849b5; }
.card .message { color: #236a59; } .card .error { color: #a23550; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
@media (max-width: 760px) { main { grid-template-columns: 1fr; margin-top: 3rem; } .features { grid-template-columns: 1fr; } }
</style>
