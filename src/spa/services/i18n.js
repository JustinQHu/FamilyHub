import { ref } from 'vue'
import en from './locales/en.js'
import zh from './locales/zh.js'

const KEY = 'familyhub-lang'
const messages = { en, zh }

export const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'zh', label: '中文' }
]

function detect() {
  let stored = null
  try { stored = localStorage.getItem(KEY) } catch { /* storage unavailable */ }
  if (stored && messages[stored]) return stored
  return navigator.language?.toLowerCase().startsWith('zh') ? 'zh' : 'en'
}

export const locale = ref(detect())

export function applyLocale(value = locale.value) {
  locale.value = value
  document.documentElement.lang = value === 'zh' ? 'zh-CN' : 'en'
}

export function setLocale(value) {
  if (!messages[value]) return
  applyLocale(value)
  try { localStorage.setItem(KEY, value) } catch { /* storage unavailable */ }
}

// Reads `locale` so templates and computeds re-render when the language changes.
export function t(key, params = {}) {
  const template = messages[locale.value][key] ?? en[key] ?? key
  return template.replace(/\{(\w+)\}/g, (match, name) => (name in params ? params[name] : match))
}
