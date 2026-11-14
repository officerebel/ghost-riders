import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { api, ApiError } from '@/api/client'
import type { Me, SignupData } from '@/api/types'

import { useProfileStore } from './profile'

export const useAuthStore = defineStore('auth', () => {
  const me = ref<Me | null>(null)
  const loaded = ref(false)
  let loading: Promise<void> | null = null

  const isLoggedIn = computed(() => me.value !== null)

  async function fetchMe(): Promise<void> {
    try {
      me.value = await api.get<Me>('/me/', { silentAuth: true })
    } catch (error) {
      // Not logged in (401) or the API is unreachable: treat both as logged out.
      if (!(error instanceof ApiError)) throw error
      me.value = null
    } finally {
      loaded.value = true
      loading = null
    }
  }

  /** Ask the server again whether the session is still valid. */
  function refresh(): Promise<void> {
    loading ??= fetchMe()
    return loading
  }

  function ensureLoaded(): Promise<void> {
    if (loaded.value) return Promise.resolve()
    loading ??= fetchMe()
    return loading
  }

  function clearSession(): void {
    me.value = null
    useProfileStore().clear()
  }

  async function login(email: string, password: string): Promise<void> {
    clearSession()
    me.value = await api.post<Me>('/auth/login/', { email, password })
  }

  async function signup(data: SignupData): Promise<void> {
    clearSession()
    me.value = await api.post<Me>('/auth/signup/', data)
  }

  async function logout(): Promise<void> {
    try {
      await api.post('/auth/logout/')
    } finally {
      clearSession()
    }
  }

  return { me, loaded, isLoggedIn, ensureLoaded, refresh, clearSession, login, signup, logout }
})
