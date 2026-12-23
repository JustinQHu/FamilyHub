<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import PlannerPage from './pages/activity-planner/PlannerPage.vue'
import SoundSpacePage from './pages/sound-space/SoundSpacePage.vue'
import LandingPage from './pages/landing/LandingPage.vue'
import AuthPage from './pages/auth/AuthPage.vue'
import FamilySpacePage from './pages/family-space/FamilySpacePage.vue'
import ExploreAppsPage from './pages/explore-apps/ExploreAppsPage.vue'
import AdminMetricsPage from './pages/admin/AdminMetricsPage.vue'
import ProfileMenu from './components/shell/profile/ProfileMenu.vue'
import ToastNotifications from './components/shell/ToastNotifications.vue'
import { accountAction, getAccount } from './services/account.js'
import { usePlannerSync } from './services/plannerSync'
import { useFamilyStore } from './stores/FamilyStore'
import { useSyncStore } from './stores/SyncStore'
import { t, locale } from './services/i18n.js'
import { getFamilyApps } from './services/familyApps.js'
import { setPlannerAppId } from './services/plannerItems.js'
import releaseVersion from '../../APP_VERSION?raw'

const familyStore = useFamilyStore()
const syncStore = useSyncStore()
const appVersion = releaseVersion.trim()

const mode = ref('loading')
const account = ref(null)
const accountError = ref('')
const accessNotice = ref('')
const apps = ref([])
const currentApp = ref(null)
const sync = usePlannerSync()
const { status, errorMessage, logoutPlanner, loadPlannerData } = sync
const currentPage = ref('landing') // landing | login | register | app | planner | sleep
const hasFamily = computed(() => mode.value === 'legacy' || Boolean(account.value?.activeFamily))
const showShell = computed(() => ['app', 'planner', 'sleep', 'store', 'admin'].includes(currentPage.value) && (hasFamily.value || (mode.value === 'accounts' && Boolean(account.value) && currentPage.value === 'admin')))
const busy = computed(() => status.value === 'pending' || status.value === 'saving')
let accessTimer
let checkingAccess = false


function pageForPath(path) {
  if (path === '/admin' || path === '/admin/') return 'admin'
  if (path === '/store' || path === '/store/') return 'store'
  if (path.startsWith('/apps/')) {
    const app = apps.value.find(item => item.id === path.slice(6).replace(/\/$/, ''))
    if (!app) return 'missing-app'
    currentApp.value = app
    return app.template === 'activity-planner' ? 'planner' : 'sleep'
  }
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
    if (!account.value && ['app', 'planner', 'sleep', 'store', 'missing-app', 'admin'].includes(page)) target = '/login'
    else if (account.value && ['login', 'register'].includes(page)) target = '/app'
    else if (account.value && (!hasFamily.value || page === 'missing-app') && ['planner', 'sleep', 'store', 'missing-app'].includes(page)) target = '/app'
    else if (hasFamily.value && ['/planner', '/planner/', '/sleep', '/sleep/'].includes(window.location.pathname)) {
      const template = page === 'planner' ? 'activity-planner' : 'sound-space'
      const matching = apps.value.filter(app => app.template === template)
      target = matching.length === 1 ? `/apps/${matching[0].id}` : '/app'
    }
  }
  if (target) {
    window.history.replaceState(null, '', target)
    page = pageForPath(target)
  }
  currentPage.value = page
  document.title = t(page === 'sleep' && currentApp.value?.template === 'baby-sound-space' ? 'title.babySound' : `title.${page}`)
}

watch(locale, () => {
  document.title = t(currentPage.value === 'sleep' && currentApp.value?.template === 'baby-sound-space' ? 'title.babySound' : `title.${currentPage.value}`)
})

function navigate(event, path) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
  event.preventDefault()
  if (window.location.pathname !== path) window.history.pushState(null, '', path)
  updatePage()
}

async function logout() {
  if (mode.value !== 'accounts') return logoutPlanner()
  if (status.value === 'error' && !window.confirm(t('app.signOutUnsynced'))) return
  try {
    await accountAction('logout')
    window.location.replace('/')
  } catch (error) {
    accountError.value = error instanceof Error ? error.message : t('app.signOutFailed')
  }
}

async function initializeStores() {
  try {
    await familyStore.loadFamily()
  } catch (err) {
    syncStore.setError(err)
  }
}

function updateAppAccess(updated) {
  const index = apps.value.findIndex(app => app.id === updated.id)
  if (index !== -1) apps.value.splice(index, 1, updated)
}

function updateFamilySettings(updated) {
  if (!account.value?.activeFamily) return
  account.value.activeFamily.name = updated.name
  const family = account.value.families.find(item => item.id === account.value.activeFamily.id)
  if (family) family.name = updated.name
}

async function refreshAccess() {
  if (checkingAccess || mode.value !== 'accounts' || !account.value?.activeFamily) return
  checkingAccess = true
  try {
    const updated = await getFamilyApps()
    apps.value = updated
    if (currentApp.value && !updated.some(app => app.id === currentApp.value.id)) {
      currentApp.value = null
      setPlannerAppId(null)
      window.history.replaceState(null, '', '/app')
      updatePage()
      accessNotice.value = t('access.revoked')
    }
  } catch (error) {
    accessNotice.value = error instanceof Error ? error.message : t('access.checkFailed')
    if ([401, 403, 404].includes(error?.status)) {
      apps.value = []
      currentApp.value = null
      setPlannerAppId(null)
      try {
        const result = await getAccount()
        account.value = result.account ?? null
      } catch (accountProblem) {
        accessNotice.value = accountProblem instanceof Error ? accountProblem.message : t('access.checkFailed')
      }
      window.history.replaceState(null, '', '/app')
      updatePage()
    }
  } finally {
    checkingAccess = false
  }
}

onMounted(async () => {
  window.addEventListener('popstate', updatePage)
  window.addEventListener('focus', refreshAccess)
  accessTimer = window.setInterval(refreshAccess, 30000)
  try {
    const result = await getAccount()
    mode.value = result.mode
    account.value = result.account ?? null
    if (mode.value === 'accounts' && account.value?.activeFamily) apps.value = await getFamilyApps()
    updatePage()
    if (hasFamily.value) {
      await initializeStores()
      if (mode.value === 'legacy' || currentPage.value === 'planner') {
        setPlannerAppId(currentApp.value?.id ?? null)
        void loadPlannerData()
      }
    }
  } catch (error) {
    accountError.value = error instanceof Error ? error.message : t('app.loadFailed')
    mode.value = 'error'
  }
})
onUnmounted(() => {
  window.removeEventListener('popstate', updatePage)
  window.removeEventListener('focus', refreshAccess)
  window.clearInterval(accessTimer)
})
</script>

<template>
  <p v-if="mode === 'loading'" class="startup" role="status">{{ t('app.loading') }}</p>
  <p v-else-if="mode === 'error'" class="startup" role="alert">{{ accountError }}</p>
  <LandingPage v-else-if="currentPage === 'landing'" :account="account" />
  <AuthPage v-else-if="currentPage === 'login' || currentPage === 'register'" :key="currentPage" :mode="currentPage" />
  <div v-else-if="currentPage === 'app' && !hasFamily" class="solo">
    <ProfileMenu class="top-profile" :account="account" :busy="busy" :unsynced="status === 'error'" @logout="logout" @family-updated="updateFamilySettings" />
    <p v-if="accessNotice" class="access-notice" role="alert">{{ accessNotice }}</p>
    <FamilySpacePage :account="account" :busy="busy" :unsynced="status === 'error'" />
  </div>
  <div v-if="showShell" class="layout">
    <div class="rail">
    <aside class="sidebar">
      <a class="brand" :href="mode === 'accounts' ? '/app' : '/planner/'" @click="navigate($event, mode === 'accounts' ? '/app' : '/planner/')">
        <span class="brand-mark" aria-hidden="true">F</span><span class="label">FamilyHub</span>
      </a>
      <p class="nav-label label">{{ t('nav.yourSpace') }}</p>
      <nav :aria-label="t('nav.main')">
        <a v-if="mode === 'accounts'" href="/app" :aria-current="currentPage === 'app' ? 'page' : undefined"
          @click="navigate($event, '/app')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M3 11.5 12 4l9 7.5M5.5 10v10h13V10"/></svg>
          <span class="label">{{ t('nav.home') }}</span>
        </a>
        <a v-if="mode === 'accounts'" href="/store" :aria-current="currentPage === 'store' ? 'page' : undefined"
          @click="navigate($event, '/store')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 10v10h16V10M3 10l2-6h14l2 6M3 10c0 2 3 3 4.5 0 1.5 3 3 3 4.5 0 1.5 3 3 3 4.5 0 1.5 3 4.5 2 4.5 0M9 20v-6h6v6"/></svg>
          <span class="label">{{ t('nav.store') }}</span>
        </a>
        <a v-if="mode !== 'accounts'" href="/planner/" :aria-current="currentPage === 'planner' ? 'page' : undefined"
          @click="navigate($event, '/planner/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h3m-3 3h7"/></svg>
          <span class="label">{{ t('nav.planner') }}</span>
        </a>
        <a v-if="mode !== 'accounts'" href="/sleep/" :aria-current="currentPage === 'sleep' ? 'page' : undefined"
          @click="navigate($event, '/sleep/')">
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z"/></svg>
          <span class="label">{{ t('nav.sound') }}</span>
        </a>
      </nav>
      <button v-if="mode !== 'accounts'" type="button" class="logout"
        :disabled="busy" @click="logout">
        {{ t('nav.logout') }}
      </button>
      <p v-if="accountError" class="sidebar-error" role="alert">{{ accountError }}</p>
      <p v-if="currentPage === 'sleep' && status === 'error'" class="sidebar-error" role="alert">
        {{ t('nav.syncAttention', { message: errorMessage }) }}
      </p>
      <div class="system-version" :class="{ 'after-logout': mode !== 'accounts' }" role="img" tabindex="0"
        :aria-label="t('nav.version', { version: appVersion })" :title="t('nav.version', { version: appVersion })">
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <circle cx="12" cy="12" r="9" /><path d="M12 11v5m0-8h.01" stroke-linecap="round" />
        </svg>
        <span class="label" aria-hidden="true">v{{ appVersion }}</span>
      </div>
    </aside>
    </div>
    <div class="content">
      <ProfileMenu v-if="mode === 'accounts'" class="top-profile" :account="account" :busy="busy" :unsynced="status === 'error'" @logout="logout" @family-updated="updateFamilySettings" />
      <p v-if="accessNotice" class="access-notice" role="alert">{{ accessNotice }}</p>
      <FamilySpacePage v-if="currentPage === 'app' && mode === 'accounts'" :account="account"
        :apps="apps" :busy="busy" :unsynced="status === 'error'" @navigate="navigate" @access-updated="updateAppAccess" />
      <ExploreAppsPage v-if="currentPage === 'store'" :is-owner="account?.activeFamily?.role === 'owner'" />
      <AdminMetricsPage v-if="currentPage === 'admin'" />
      <PlannerPage v-if="currentPage === 'planner'" :sync="sync" :app-name="currentApp?.name || ''"
        :can-manage="mode === 'legacy' || account?.activeFamily?.role === 'owner'" :show-stats="mode === 'accounts'" :app-id="currentApp?.id || ''" />
      <SoundSpacePage v-if="mode === 'legacy' || ['sound-space', 'baby-sound-space'].includes(currentApp?.template)" v-show="currentPage === 'sleep'"
        :key="currentApp?.id || 'legacy'" :app-id="currentApp?.id || ''" :app-name="currentApp?.name || ''"
        :baby="currentApp?.template === 'baby-sound-space'" :active="currentPage === 'sleep'"
        :legacy-settings="currentApp?.legacySoundSettings || false" />
    </div>
  </div>

  <!-- Global toast notifications -->
  <ToastNotifications />
</template>

<style scoped>
.top-profile { margin-top: 1.25rem; }
.solo { padding-left: 1.25rem; padding-right: 1.25rem; }
.startup { margin: 3rem auto; max-width: 32rem; padding: 1rem; color: var(--color-text); }
.access-notice { padding: .8rem; color: var(--color-danger); }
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
.system-version { display: flex; align-items: center; gap: .75rem; margin-top: auto; padding: .7rem .8rem; color: #d2dced; font-size: .85rem; }
.system-version.after-logout { margin-top: 0; }
.system-version svg { width: 19px; height: 19px; flex: 0 0 auto; }
.sidebar a:focus-visible, .logout:focus-visible, .system-version:focus-visible { outline: 3px solid #85d9d8; outline-offset: 3px; }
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
  .system-version { grid-column: 1 / -1; margin-top: 0; padding: .25rem .8rem; }
  .content { padding: 0 1rem; }
}
</style>
