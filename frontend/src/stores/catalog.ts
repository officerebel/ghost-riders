import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '@/api/client'
import type { Trick, Venue } from '@/api/types'
import { listVenues } from '@/api/venues'

/** Public reference data that rarely changes: venues and the trick catalogue. */
export const useCatalogStore = defineStore('catalog', () => {
  const venues = ref<Venue[]>([])
  const tricks = ref<Trick[]>([])

  async function loadVenues(): Promise<Venue[]> {
    if (venues.value.length === 0) venues.value = await listVenues()
    return venues.value
  }

  async function loadTricks(): Promise<Trick[]> {
    if (tricks.value.length === 0) tricks.value = await api.get<Trick[]>('/tricks/')
    return tricks.value
  }

  return { venues, tricks, loadVenues, loadTricks }
})
