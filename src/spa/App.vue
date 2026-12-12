<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import PlannerPage from './pages/PlannerPage.vue'
import SleepPage from './pages/SleepPage.vue'
import LandingPage from './pages/LandingPage.vue'
import AuthPage from './pages/AuthPage.vue'
import AppHome from './pages/AppHome.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ToastNotifications from './components/ToastNotifications.vue'
import { accountAction, getAccount } from './services/account.js'
import { usePlannerSync } from './services/plannerSync'
import { useFamilyStore } from './stores/FamilyStore'
import { useSyncStore } from './stores/SyncStore'

const familyStore = useFamilyStore()
const syncStore = useSyncStore()

const mode = ref('loading')
const account = ref(null)
const accountError = ref('')
const sync = usePlannerSync()
const { status, errorMessage, logoutPlanner, loadPlannerData } = sync
const currentPage = ref('landing') // landing | login | register | app | planner | sleep
const hasFamily = computed(() => mode.value === 'legacy' || Boolean(account.value?.activeFamily))
const showShell = computed(() => ['app', 'planner', 'sleep'].includes(currentPage.value) && hasFamily.value)
const busy = computed(() => status.value === 'pending' || status.value === 'saving')

const titles = {
  landing: 'FamilyHub | Make room for what matters',
  login: 'Log in | FamilyHub',
  register: 'Create account | FamilyHub',
  app: 'Home | FamilyHub',
  planner: 'Activity Planner | FamilyHub',
  sleep: 'Sound Space | FamilyHub'
}

function pageForPath(path) {
  if (path.startsWith('/sleep')) return 'sleep'
  if (path.startsWith('/planner')) return 'planner'
  if (path.startsWith('/login')) return 'login'
  if (path.startsWith('/register')) return 'register'
  if (path.startsWith('/app')) return 'app'
  return mode.value === 'legacy' ? 'planner' : 'landing'
}

function updatePage() {
  let page = pageForPath(window.location.pathname)
  let target = null
  if (mode.value === 'accounts') {
    if (!account.value && ['app', 'planner', 'sleep'].includes(page)) target = '/login'
    else if (account.value && ['login', 'register'].includes(page)) target = '/app'
    else if (account.value && !hasFamily.value && ['planner', 'sleep'].includes(page)) target = '/app'
  }
  if (target) {
    window.history.replaceState(null, '', target)
    page = pageForPath(target)
  }
  currentPage.value = page
  document.title = titles[page]
}

function navigate(event, path) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  if (window.location.pathname !== path) window.history.pushState(null, '', path)
  updatePage()
}

async function logout() {
  if (mode.value !== 'accounts') return logoutPlanner()
  if (status.value === 'error' && !window.confirm('Some planner changes may not be synced. Sign out anyway?')) return
  try {
    await accountAction('logout')
    window.location.replace('/')
  } catch (error) {
    accountError.value = error instanceof Error ? error.message : 'Could not sign out.'
  }
}

async function initializeStores() {
  try {
    await familyStore.loadFamily()
  } catch (err) {
    syncStore.setError(err)
  }
}

onMounted(async () => {
  window.addEventListener('popstate', updatePage)
  try {
    const result = await getAccount()
    mode.value = result.mode
    account.value = result.account ?? null
    updatePage()
    if (hasFamily.value) {
      await initializeStores()
      void loadPlannerData()
    }
  } catch (error) {
    accountError.value = error instanceof Error ? error.message : 'Could not load FamilyHub.'
    mode.value = 'error'
  }
})
onUnmounted(() => window.removeEventListener('popstate', updatePage))
</script>

<template>
  <p v-if="mode === 'loading'" class="startup" role="status">Loading FamilyHub…</p>
  <p v-else-if="mode === 'error'" class="startup" role="alert">{{ accountError }}</p>
  <LandingPage v-else-if="currentPage === 'landing'" :account="account" />
  <AuthPage v-else-if="currentPage === 'login' || currentPage === 'register'" :key="currentPage" :mode="currentPage" />
  <div v-else-if="currentPage === 'app' && !hasFamily" class="solo">
    <ProfileMenu class="top-profile" :account="account" :busy="busy" :unsynced="status === 'error'" @logout="logout" />
    <AppHome :account="account" :busy="busy" :unsynced="status === 'error'" />
  </div>
  <div v-if="showShell" class="layout">
    <div class="rail">
    <aside class="sidebar">
      <a class="brand" :href="mode === 'accounts' ? '/app' : '/planner/'" @click="navigate($event, mode === 'accounts' ? '/app' : '/planner/')">
        <span class="brand-mark" aria-hidden="true">F</span><span class="label">FamilyHub</span>
      </a>
      <p class="nav-label label">YOUR SPACE</p>
      <nav aria-label="Main navigation">
        <a v-if="mode === 'accounts'" href="/app" :aria-current="currentPage === 'app' ? 'page' : undefined"
          @click="navigate($event, '/app')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/></svg>
          <span class="label">{{ account?.activeFamily?.name || 'Home' }}</span>
        </a>
        <a v-if="mode !== 'accounts'" href="/planner/" :aria-current="currentPage === 'planner' ? 'page' : undefined"
          @click="navigate($event, '/planner/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h3m-3 3h7"/></svg>
          <span class="label">Activity Planner</span>
        </a>
        <a v-if="mode !== 'accounts'" href="/sleep/" :aria-current="currentPage === 'sleep' ? 'page' : undefined"
          @click="navigate($event, '/sleep/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z"/></svg>
          <span class="label">Sound Space</span>
        </a>
      </nav>
      <button v-if="mode !== 'accounts'" type="button" class="logout"
        :disabled="busy" @click="logout">
        Log out
      </button>
      <p v-if="accountError" class="sidebar-error" role="alert">{{ accountError }}</p>
      <p v-if="currentPage === 'sleep' && status === 'error'" class="sidebar-error" role="alert">
        Planner sync needs attention: {{ errorMessage }}
      </p>
    </aside>
    </div>
    <div class="content">
      <ProfileMenu v-if="mode === 'accounts'" class="top-profile" :account="account" :busy="busy" :unsynced="status === 'error'" @logout="logout" />
      <AppHome v-if="currentPage === 'app' && mode === 'accounts'" :account="account"
        :busy="busy" :unsynced="status === 'error'" @navigate="navigate" />
      <PlannerPage v-show="currentPage === 'planner'" :sync="sync" />
      <SleepPage v-show="currentPage === 'sleep'" />
    </div>
  </div>

  <!-- Global toast notifications -->
  <ToastNotifications />
</template>

<style scoped>
.top-profile { margin-top: 1.25rem; }
.solo { padding-left: 1.25rem; padding-right: 1.25rem; }
.startup { margin: 3rem auto; max-width: 32rem; padding: 1rem; color: var(--color-text); }
.layout { display: flex; min-height: 100vh; }
/* The rail reserves the collapsed width; the sidebar expands over the content on hover or focus */
.rail { position: relative; flex: 0 0 72px; }
.sidebar {
  position: fixed;
  top: 0;
  bottom: 0;
  left: 0;
  z-index: 30;
  display: flex;
  width: 72px;
  flex-direction: column;
  gap: 1rem;
  padding: 2rem .9rem;
  overflow: hidden;
  background: #182440;
  transition: width .2s ease, box-shadow .2s ease;
}
.sidebar:hover, .sidebar:focus-within { width: 240px; box-shadow: 8px 0 32px #0f172a40; }
.label { font-weight: inherit; white-space: nowrap; transition: opacity .15s; }
.sidebar:not(:hover):not(:focus-within) .label,
.sidebar:not(:hover):not(:focus-within) .logout,
.sidebar:not(:hover):not(:focus-within) .sidebar-error { opacity: 0; pointer-events: none; }
nav a { overflow: hidden; }
.brand { display: flex; align-items: center; gap: .7rem; color: #fff; font-size: 1.25rem; font-weight: 850; letter-spacing: -.03em; text-decoration: none; }
.brand-mark { flex: none; display: grid; width: 36px; height: 36px; place-items: center; border-radius: 11px; background: linear-gradient(135deg, #85d9d8, #a9a7f5); color: #182440; font-size: 1.1rem; font-weight: 900; }
.nav-label { margin: 1.6rem .8rem 0; color: #adbbd1; font-size: .68rem; font-weight: 800; letter-spacing: .12em; }
nav { display: grid; gap: .4rem; }
nav a { display: flex; align-items: center; gap: .75rem; min-height: 46px; padding: .7rem .8rem; border-radius: 11px; color: #d2dced; font-size: .92rem; font-weight: 700; text-decoration: none; transition: background .15s, color .15s; }
nav svg { width: 19px; height: 19px; flex: 0 0 auto; }
nav a:hover, nav a[aria-current="page"] { color: #fff; background: #344667; }
nav a[aria-current="page"] { box-shadow: inset 3px 0 #83d6d5; }
.logout {
  align-self: flex-start;
  margin-top: auto;
  padding: .65rem .9rem;
  border: 1px solid #53627a;
  border-radius: 10px;
  color: #e7eefb;
  background: transparent;
  font-weight: 800;
  cursor: pointer;
}
.logout:hover:not(:disabled) { background: #344667; }
.logout:disabled { cursor: wait; opacity: .55; }
.sidebar a:focus-visible, .logout:focus-visible { outline: 3px solid #85d9d8; outline-offset: 3px; }
.sidebar-error { color: #ffd1d8; font-size: .85rem; overflow-wrap: anywhere; }
.content { min-width: 0; width: min(100%, 1400px); margin: 0 auto; padding: 0 clamp(1.25rem, 3vw, 2.5rem); }
@media (max-width: 650px) {
  .layout { flex-direction: column; }
  .rail { flex: 0 0 auto; }
  .sidebar, .sidebar:hover, .sidebar:focus-within { position: static; width: auto; display: grid; grid-template-columns: 1fr auto; gap: .75rem; padding: 1rem; box-shadow: none; }
  .sidebar:not(:hover):not(:focus-within) .label,
  .sidebar:not(:hover):not(:focus-within) .logout,
  .sidebar:not(:hover):not(:focus-within) .sidebar-error { opacity: 1; pointer-events: auto; }
  .nav-label { display: none; }
  nav { grid-column: 1 / -1; grid-row: 2; display: flex; flex-wrap: wrap; }
  nav a { min-height: 42px; }
  .logout { grid-column: 2; grid-row: 1; margin-top: 0; }
  .sidebar-error { grid-column: 1 / -1; }
  .content { padding: 0 1rem; }
}
</style>
