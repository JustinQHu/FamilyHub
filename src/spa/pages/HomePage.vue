<script setup>
import { ref } from 'vue'
import { accountAction, login, registerAccount, registerStart, registerVerify } from '../services/account.js'

const props = defineProps({
  account: { type: Object, default: null },
  busy: { type: Boolean, default: false },
  unsynced: { type: Boolean, default: false }
})

const view = ref('login') // login | register-email | register-code | register-profile
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const code = ref('')
const name = ref('')
const familyName = ref('')
const working = ref(false)
const message = ref('')
const error = ref('')

function show(next) {
  view.value = next
  password.value = confirmPassword.value = ''
  if (next !== 'register-code') code.value = ''
  message.value = error.value = ''
}

async function run(task) {
  working.value = true
  message.value = error.value = ''
  try {
    await task()
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : 'Something went wrong.'
  } finally {
    working.value = false
  }
}

const submitLogin = () => run(async () => {
  await login({ email: email.value.trim(), password: password.value })
  window.location.assign('/planner/')
})

const submitRegisterEmail = () => run(async () => {
  const result = await registerStart(email.value.trim())
  email.value = result.email
  view.value = 'register-code'
  message.value = `Code sent. It expires in ${Math.round(result.expires_in / 60)} minutes.`
})

const submitRegisterCode = () => run(async () => {
  await registerVerify({ email: email.value, code: code.value.trim() })
  view.value = 'register-profile'
})

const submitProfile = () => run(async () => {
  if (password.value !== confirmPassword.value) throw new Error('Passwords do not match.')
  await registerAccount({ email: email.value, code: code.value.trim(), name: name.value.trim(), password: password.value })
  window.location.assign('/planner/')
})

async function submit(action, values) {
  working.value = true
  message.value = ''
  error.value = ''
  try {
    await accountAction(action, values)
    if (action === 'logout') {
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
        <template v-if="!account">
          <div class="tabs" role="tablist">
            <button type="button" role="tab" :aria-selected="view === 'login'" :class="{ active: view === 'login' }" @click="show('login')">Log in</button>
            <button type="button" role="tab" :aria-selected="view !== 'login'" :class="{ active: view !== 'login' }" @click="show('register-email')">Register</button>
          </div>
          <template v-if="view === 'login'">
            <h2 id="account-heading">Welcome back</h2>
            <form @submit.prevent="submitLogin">
              <label for="login-email">Email address</label>
              <input id="login-email" v-model="email" type="email" autocomplete="email" maxlength="254" required>
              <label for="login-password">Password</label>
              <input id="login-password" v-model="password" type="password" autocomplete="current-password" maxlength="72" required>
              <button type="submit" :disabled="working">Log in</button>
            </form>
          </template>
          <template v-else-if="view === 'register-email'">
            <h2 id="account-heading">Create your account</h2>
            <p>Enter your email and we'll send you a verification code.</p>
            <form @submit.prevent="submitRegisterEmail">
              <label for="register-email">Email address</label>
              <input id="register-email" v-model="email" type="email" autocomplete="email" maxlength="254" required>
              <button type="submit" :disabled="working">Send code</button>
            </form>
          </template>
          <template v-else-if="view === 'register-code'">
            <h2 id="account-heading">Check your email</h2>
            <p>Enter the 6-digit code sent to {{ email }}. <a class="back" href="#" @click.prevent="show('register-email')">Change</a></p>
            <form @submit.prevent="submitRegisterCode">
              <label for="register-code">Verification code</label>
              <input id="register-code" v-model="code" inputmode="numeric" pattern="[0-9]{6}" maxlength="6"
                autocomplete="one-time-code" required>
              <button type="submit" :disabled="working">Verify</button>
              <button type="button" class="secondary" :disabled="working" @click="submitRegisterEmail">Resend code</button>
            </form>
          </template>
          <template v-else>
            <h2 id="account-heading">Set up your profile</h2>
            <p>{{ email }} is verified. Tell us your name and choose a password.</p>
            <form @submit.prevent="submitProfile">
              <label for="profile-name">Name</label>
              <input id="profile-name" v-model="name" autocomplete="name" maxlength="100" required>
              <label for="profile-password">Password</label>
              <input id="profile-password" v-model="password" type="password" minlength="8" maxlength="72"
                autocomplete="new-password" required>
              <label for="profile-confirm">Confirm password</label>
              <input id="profile-confirm" v-model="confirmPassword" type="password" minlength="8" maxlength="72"
                autocomplete="new-password" required>
              <button type="submit" :disabled="working">Create account</button>
            </form>
          </template>
        </template>
        <template v-else>
          <h2 id="account-heading">Your family space</h2>
          <p>Signed in as {{ account.name ? `${account.name} (${account.email})` : account.email }}.</p>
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
.card p .back { margin: 0 0 0 .5rem; }
.card .message { color: #236a59; } .card .error { color: #a23550; }
.tabs { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin-bottom: 1.2rem; }
.tabs button { margin: 0; background: #edf1fa; color: #29364e; }
.tabs button.active { background: #4658cb; color: #fff; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
@media (max-width: 760px) { main { grid-template-columns: 1fr; margin-top: 3rem; } .features { grid-template-columns: 1fr; } }
</style>
