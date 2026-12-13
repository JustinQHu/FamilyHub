<script setup>
import { computed, ref } from 'vue'
import { t } from '../services/i18n.js'
import { login, registerAccount, registerStart, registerVerify } from '../services/account.js'

const props = defineProps({ mode: { type: String, required: true } }) // login | register

const step = ref('email') // register only: email | code | profile
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const code = ref('')
const name = ref('')
const working = ref(false)
const message = ref('')
const error = ref('')

const isLogin = computed(() => props.mode === 'login')

function goStep(next) {
  step.value = next
  password.value = confirmPassword.value = ''
  if (next !== 'code') code.value = ''
  message.value = error.value = ''
}

async function run(task) {
  working.value = true
  message.value = error.value = ''
  try {
    await task()
  } catch (problem) {
    error.value = problem instanceof Error ? problem.message : t('common.somethingWrong')
  } finally {
    working.value = false
  }
}

const goToApp = () => window.location.assign('/app')

const submitLogin = () => run(async () => {
  await login({ email: email.value.trim(), password: password.value })
  goToApp()
})

const submitEmail = () => run(async () => {
  const result = await registerStart(email.value.trim())
  email.value = result.email
  step.value = 'code'
  message.value = t('auth.codeSent', { minutes: Math.round(result.expires_in / 60) })
})

const submitCode = () => run(async () => {
  await registerVerify({ email: email.value, code: code.value.trim() })
  step.value = 'profile'
})

const submitProfile = () => run(async () => {
  if (password.value !== confirmPassword.value) throw new Error(t('auth.mismatch'))
  await registerAccount({ email: email.value, code: code.value.trim(), name: name.value.trim(), password: password.value })
  goToApp()
})
</script>

<template>
  <div class="auth">
    <a class="brand" href="/"><span>F</span> FamilyHub</a>
    <main class="card" aria-labelledby="auth-heading">
      <template v-if="isLogin">
        <h1 id="auth-heading">{{ t('auth.welcomeBack') }}</h1>
        <form @submit.prevent="submitLogin">
          <label for="login-email">{{ t('auth.email') }}</label>
          <input id="login-email" v-model="email" type="email" autocomplete="email" maxlength="254" required>
          <label for="login-password">{{ t('auth.password') }}</label>
          <input id="login-password" v-model="password" type="password" autocomplete="current-password" maxlength="72" required>
          <button type="submit" :disabled="working">{{ t('auth.login') }}</button>
        </form>
        <p class="switch">{{ t('auth.newHere') }} <a href="/register">{{ t('auth.createLink') }}</a></p>
      </template>

      <template v-else>
        <template v-if="step === 'email'">
          <h1 id="auth-heading">{{ t('auth.createTitle') }}</h1>
          <p>{{ t('auth.createIntro') }}</p>
          <form @submit.prevent="submitEmail">
            <label for="register-email">{{ t('auth.email') }}</label>
            <input id="register-email" v-model="email" type="email" autocomplete="email" maxlength="254" required>
            <button type="submit" :disabled="working">{{ t('auth.sendCode') }}</button>
          </form>
        </template>
        <template v-else-if="step === 'code'">
          <h1 id="auth-heading">{{ t('auth.checkEmail') }}</h1>
          <p>{{ t('auth.codeIntro', { email }) }} <a href="#" @click.prevent="goStep('email')">{{ t('auth.change') }}</a></p>
          <form @submit.prevent="submitCode">
            <label for="register-code">{{ t('auth.code') }}</label>
            <input id="register-code" v-model="code" inputmode="numeric" pattern="[0-9]{6}" maxlength="6"
              autocomplete="one-time-code" required>
            <button type="submit" :disabled="working">{{ t('auth.verify') }}</button>
            <button type="button" class="secondary" :disabled="working" @click="submitEmail">{{ t('auth.resend') }}</button>
          </form>
        </template>
        <template v-else>
          <h1 id="auth-heading">{{ t('auth.profileTitle') }}</h1>
          <p>{{ t('auth.profileIntro', { email }) }}</p>
          <form @submit.prevent="submitProfile">
            <label for="profile-name">{{ t('auth.yourName') }}</label>
            <input id="profile-name" v-model="name" autocomplete="name" maxlength="100" required>
            <label for="profile-password">{{ t('auth.password') }}</label>
            <input id="profile-password" v-model="password" type="password" minlength="8" maxlength="72"
              autocomplete="new-password" required>
            <label for="profile-confirm">{{ t('auth.confirm') }}</label>
            <input id="profile-confirm" v-model="confirmPassword" type="password" minlength="8" maxlength="72"
              autocomplete="new-password" required>
            <button type="submit" :disabled="working">{{ t('auth.createAccount') }}</button>
          </form>
        </template>
        <p class="switch">{{ t('auth.haveAccount') }} <a href="/login">{{ t('auth.loginLink') }}</a></p>
      </template>

      <p v-if="message" class="message" role="status">{{ message }}</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
    </main>
  </div>
</template>

<style scoped>
.auth { display: grid; justify-items: center; align-content: start; gap: 2rem; min-height: 100vh; padding: 2rem 1.25rem 4rem; background: radial-gradient(circle at 85% 0%, var(--color-glow), transparent 32rem), var(--color-background); }
.brand { display: flex; align-items: center; gap: .65rem; color: var(--color-heading); font-size: 1.25rem; font-weight: 850; text-decoration: none; }
.brand span { display: grid; width: 40px; height: 40px; place-items: center; border-radius: 12px; background: linear-gradient(135deg, #85d9d8, #a9a7f5); }
.card { width: min(100%, 430px); padding: clamp(1.5rem, 4vw, 2.25rem); border: 1px solid var(--color-border); border-radius: 22px; background: var(--color-surface); box-shadow: 0 18px 48px #22345814; }
h1 { margin: 0; color: var(--color-heading); font-size: 1.65rem; letter-spacing: -.04em; }
.card p { color: var(--color-text-muted); }
label { display: block; margin: 1.4rem 0 .4rem; color: var(--color-text); font-weight: 700; }
input, button { width: 100%; min-height: 48px; border-radius: 10px; font: inherit; }
input { padding: .7rem .8rem; border: 1px solid var(--color-border-strong); background: var(--color-surface-soft); color: var(--color-heading); }
button { display: block; margin-top: .8rem; padding: .7rem; border: 0; background: #4658cb; color: #fff; font-weight: 800; cursor: pointer; }
button:hover:not(:disabled) { background: #3748b3; } button:disabled { opacity: .6; cursor: wait; }
button.secondary { background: var(--color-surface-mute); color: var(--color-text); } button.secondary:hover:not(:disabled) { background: var(--color-surface-mute); }
a { color: #3849b5; }
.switch { margin-top: 1.5rem; text-align: center; }
.card .message { color: #236a59; } .card .error { color: #a23550; }
:focus-visible { outline: 3px solid #7485ed; outline-offset: 3px; }
</style>
