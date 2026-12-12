<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import PlannerPageNew from './pages/PlannerPageNew.vue'
import SleepPage from './pages/SleepPage.vue'
import HomePage from './pages/HomePage.vue'
import AccountPanel from './components/AccountPanel.vue'
import ToastNotifications from './components/ToastNotifications.vue'
import { accountAction, getAccount } from './services/account.js'
import { usePlannerSync } from './services/plannerSync'
import { useFamilyStore } from './stores/FamilyStore'
import { usePlannerItemsStore } from './stores/PlannerItemsStore'
import { useAppliancesStore } from './stores/AppliancesStore'
import { useSyncStore } from './stores/SyncStore'

// Initialize stores
const familyStore = useFamilyStore()
const plannerItemsStore = usePlannerItemsStore()
const appliancesStore = useAppliancesStore()
const syncStore = useSyncStore()

const mode = ref('loading')
const account = ref(null)
const accountError = ref('')
const verificationToken = ref('')
const sync = usePlannerSync({ familyId: () => mode.value === 'accounts' ? account.value?.activeFamily?.id : null })
const { status, errorMessage, logoutPlanner, loadPlannerData } = sync
const currentPage = ref(window.location.pathname.startsWith('/sleep') ? 'sleep' : 'planner')
const appReady = computed(() => mode.value === 'legacy' || (mode.value === 'accounts' && account.value?.activeFamily))
const showHome = computed(() => mode.value === 'accounts' && (
  verificationToken.value || !account.value?.activeFamily || currentPage.value === 'home'
))
const busy = computed(() => status.value === 'pending' || status.value === 'saving')

function updatePage() {
  currentPage.value = mode.value === 'accounts' && window.location.pathname === '/'
    ? 'home'
    : window.location.pathname.startsWith('/sleep') ? 'sleep' : 'planner'
  document.title = showHome.value ? 'FamilyHub | Make room for what matters'
    : currentPage.value === 'sleep' ? 'Sound Space | FamilyHub' : 'Activity Planner | FamilyHub'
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
    // Load family information
    await familyStore.loadFamily()
    
    // Load planner items for the active family
    if (familyStore.currentFamily) {
      await plannerItemsStore.loadItems()
      await appliancesStore.loadAppliances()
      await appliancesStore.loadFavorites()
    }
  } catch (err) {
    syncStore.setError(err)
  }
}

onMounted(async () => {
  window.addEventListener('popstate', updatePage)
  const fragment = new URLSearchParams(window.location.hash.slice(1))
  if (fragment.has('verify')) {
    verificationToken.value = fragment.get('verify') ?? ''
    window.history.replaceState(null, '', `${window.location.pathname}${window.location.search}`)
  }
  try {
    const result = await getAccount()
    mode.value = result.mode
    account.value = result.account ?? null
    updatePage()
    
    // Initialize stores after account is loaded
    if (appReady.value) {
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
  <HomePage v-if="mode === 'accounts'" v-show="showHome" :account="account" :verification-token="verificationToken"
    :busy="busy" :unsynced="status === 'error'" />
  <div v-if="appReady" v-show="!showHome" class="layout">
    <aside class="sidebar">
      <a class="brand" :href="mode === 'accounts' ? '/' : '/planner/'" @click="navigate($event, mode === 'accounts' ? '/' : '/planner/')">
        <span class="brand-mark" aria-hidden="true">F</span> FamilyHub
      </a>
      <p class="nav-label">YOUR SPACE</p>
      <nav aria-label="Main navigation">
        <a href="/planner/" :aria-current="currentPage === 'planner' ? 'page' : undefined"
          @click="navigate($event, '/planner/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h3m-3 3h7"/></svg>
          Activity Planner
        </a>
        <a href="/sleep/" :aria-current="currentPage === 'sleep' ? 'page' : undefined"
          @click="navigate($event, '/sleep/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z"/></svg>
          Sound Space
        </a>
      </nav>
      <AccountPanel v-if="mode === 'accounts'" :account="account" :busy="busy" :unsynced="status === 'error'" />
      <button type="button" class="logout"
        :disabled="busy" @click="logout">
        Log out
      </button>
      <p v-if="accountError" class="sidebar-error" role="alert">{{ accountError }}</p>
      <p v-if="currentPage === 'sleep' && status === 'error'" class="sidebar-error" role="alert">
        Planner sync needs attention: {{ errorMessage }}
      </p>
    </aside>
    <div class="content">
      <PlannerPageNew v-show="currentPage === 'planner'" :sync="sync" />
      <SleepPage v-show="currentPage === 'sleep'" />
    </div>
  </div>

  <!-- Global toast notifications -->
  <ToastNotifications />
</template>

<style scoped>
.startup { margin: 3rem auto; max-width: 32rem; padding: 1rem; color: #29364e; }
.layout { display: flex; min-height: 100vh; }
.sidebar {
  display: flex;
  flex: 0 0 240px;
  flex-direction: column;
  gap: 1rem;
  padding: 2rem 1.15rem;
  background: #182440;
}
.brand { display: flex; align-items: center; gap: .7rem; color: #fff; font-size: 1.25rem; font-weight: 850; letter-spacing: -.03em; text-decoration: none; }
.brand-mark { display: grid; width: 36px; height: 36px; place-items: center; border-radius: 11px; background: linear-gradient(135deg, #85d9d8, #a9a7f5); color: #182440; font-size: 1.1rem; font-weight: 900; }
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
  .sidebar { flex: 0 0 auto; display: grid; grid-template-columns: 1fr auto; gap: .75rem; padding: 1rem; }
  .nav-label { display: none; }
  nav { grid-column: 1 / -1; grid-row: 2; display: flex; flex-wrap: wrap; }
  nav a { min-height: 42px; }
  .logout { grid-column: 2; grid-row: 1; margin-top: 0; }
  .sidebar-error { grid-column: 1 / -1; }
  .content { padding: 0 1rem; }
}
</style>
