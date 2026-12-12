import './assets/main.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { applyTheme } from './services/theme.js'

applyTheme()

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.mount('#app')
