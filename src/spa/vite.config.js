import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

const backendProxy = {
  target: process.env.BACKEND_URL || 'http://localhost:8000',
  configure(proxy) {
    proxy.on('proxyReq', (proxyRequest) => {
      proxyRequest.removeHeader('X-FamilyHub-API-Key')
      if (process.env.BACKEND_API_KEY) {
        proxyRequest.setHeader('X-FamilyHub-API-Key', process.env.BACKEND_API_KEY)
      }
    })
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    vueDevTools(),
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./', import.meta.url))
    },
  },
  // The key stays in the Vite server and is never exposed to the browser.
  server: {
    proxy: {
      '/api': backendProxy,
      '/docs': backendProxy,
      '/redoc': backendProxy,
      '/openapi.json': backendProxy
    }
  },
  build: {
    rollupOptions: {
      input: fileURLToPath(new URL('./index.html', import.meta.url))
    }
  }
})
