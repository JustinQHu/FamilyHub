import { ref } from 'vue'

const KEY = 'familyhub-theme'
const stored = localStorage.getItem(KEY)
const initial = stored === 'dark' || stored === 'light'
  ? stored
  : window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'

export const theme = ref(initial)

export function applyTheme(value = theme.value) {
  theme.value = value
  document.documentElement.dataset.theme = value
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', value === 'dark' ? '#0f172a' : '#182440')
}

export function toggleTheme() {
  setTheme(theme.value === 'dark' ? 'light' : 'dark')
}

export function setTheme(value) {
  applyTheme(value)
  localStorage.setItem(KEY, theme.value)
}
