import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '@/api/client'
import type { Profile, ProfileUpdate } from '@/api/types'

export const useProfileStore = defineStore('profile', () => {
  const profile = ref<Profile | null>(null)

  async function load(force = false): Promise<Profile> {
    if (profile.value && !force) return profile.value
    profile.value = await api.get<Profile>('/profile/')
    return profile.value
  }

  async function update(changes: ProfileUpdate): Promise<Profile> {
    profile.value = await api.patch<Profile>('/profile/', changes)
    return profile.value
  }

  function clear(): void {
    profile.value = null
  }

  return { profile, load, update, clear }
})
