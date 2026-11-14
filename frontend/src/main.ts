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

// A 401/403 can mean the session expired (or the rider logged out in another tab), or that
// a logged-in rider isn't allowed to do something. Re-check the session to tell them apart.
onUnauthorized(async () => {
  const auth = useAuthStore(pinia)
  await auth.refresh()
  if (auth.isLoggedIn) return
  auth.clearSession()
  const current = router.currentRoute.value
  if (current.meta.requiresAuth) {
    await router.push({ name: 'login', query: { next: current.fullPath } })
  }
})

app.mount('#app')
