import { api } from './client'
import type { Venue } from './types'

// Venues (task 4.1). Public.

export const listVenues = () => api.get<Venue[]>('/venues/')
