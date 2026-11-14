import { api } from './client'
import type {
  CheckIn,
  CheckInInput,
  CrewMember,
  Match,
  RideRequest,
  RideRequestInput,
  Timeline,
} from './types'

// Check-ins, the public timeline and matches (tasks 7 and 8).

export const getTimeline = (venue: string, date?: string) =>
  api.get<Timeline>(`/venues/${encodeURIComponent(venue)}/timeline/${date ? `?date=${date}` : ''}`)

export const listCheckIns = () => api.get<CheckIn[]>('/checkins/')
export const getCheckIn = (id: number) => api.get<CheckIn>(`/checkins/${id}/`)
export const createCheckIn = (data: CheckInInput) => api.post<CheckIn>('/checkins/', data)
export const updateCheckIn = (id: number, data: Partial<CheckInInput>) =>
  api.patch<CheckIn>(`/checkins/${id}/`, data)
export const cancelCheckIn = (id: number) => api.delete(`/checkins/${id}/`)
export const listMatches = (id: number) => api.get<Match[]>(`/checkins/${id}/matches/`)

// Ride requests and crews (task 9). ASSUMED CONTRACT, see types.ts.

export const listRideRequests = () => api.get<RideRequest[]>('/ride-requests/')
export const sendRideRequest = (data: RideRequestInput) =>
  api.post<RideRequest>('/ride-requests/', data)
export const respondToRideRequest = (id: number, action: 'accept' | 'decline' | 'withdraw') =>
  api.post<RideRequest>(`/ride-requests/${id}/${action}/`)
export const sendFeedback = (id: number, happened: boolean) =>
  api.post(`/ride-requests/${id}/feedback/`, { happened })
export const getCrew = (checkinId: number) => api.get<CrewMember[]>(`/checkins/${checkinId}/crew/`)
