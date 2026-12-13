import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { applyTheme } from './services/theme.js'
import { applyLocale } from './services/i18n.js'

applyTheme()
applyLocale()

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.mount('#app')
