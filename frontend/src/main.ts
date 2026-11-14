import { createPinia } from 'pinia'
import { createApp } from 'vue'

import { onUnauthorized } from '@/api/client'
import App from '@/App.vue'
import { router } from '@/router'
import { useAuthStore } from '@/stores/auth'

import '@/styles/tokens.css'
import '@/styles/base.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
app.use(router)

// The session expired or the rider logged out in another tab.
onUnauthorized(() => {
  useAuthStore(pinia).clearSession()
  const current = router.currentRoute.value
  if (current.meta.requiresAuth) {
    void router.push({ name: 'login', query: { next: current.fullPath } })
  }
})

app.mount('#app')
