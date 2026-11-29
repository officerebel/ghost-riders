import { api } from './client'
import type {
  Challenge,
  ChallengeBadge,
  CrewLanding,
  LevelGroup,
  PublicLanding,
} from './types'

// Trick of the month (Requirement 11, phase A).

/** `undefined` when there is no challenge this month (the server answers 204). */
export const getCurrentChallenge = () => api.get<Challenge | undefined>('/challenges/current/')
export const joinChallenge = (levelGroup: LevelGroup) =>
  api.post<Challenge>('/challenges/current/join/', { level_group: levelGroup })
export const listChallengeLandings = () =>
  api.get<PublicLanding[]>('/challenges/current/landings/')
export const listCrewLandings = () => api.get<CrewLanding[]>('/landings/')
export const claimLanding = (rideRequestId: number, clipUrl = '') =>
  api.post<CrewLanding>('/landings/', { ride_request: rideRequestId, clip_url: clipUrl })
/** The other rider in the session confirms with a heart. */
export const confirmLanding = (id: number) => api.post<CrewLanding>(`/landings/${id}/confirm/`)
export const listMyBadges = () => api.get<ChallengeBadge[]>('/challenges/badges/')

/** Same split as the server: 1 beginner, 2 intermediate, 3 and 4 advanced. */
export function levelGroupFor(level: number | null | undefined): LevelGroup {
  if (level === 2) return 'intermediate'
  if (level === 3 || level === 4) return 'advanced'
  return 'beginner'
}
