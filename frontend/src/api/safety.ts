import { api } from './client'
import type { ReportReason } from './types'

// Blocks and reports (task 10). Matches `safety/serializers.py`.

/** A rider the logged-in rider has blocked. `rider` is the blocked rider's user id. */
export interface BlockedRider {
  id: number
  rider: number
  display_name: string
  created_at: string
}

export const listBlocks = () => api.get<BlockedRider[]>('/blocks/')
export const blockRider = (riderId: number) => api.post<BlockedRider>('/blocks/', { rider: riderId })
export const unblock = (blockId: number) => api.delete(`/blocks/${blockId}/`)
export const reportRider = (riderId: number, reason: ReportReason, note = '') =>
  api.post('/reports/', { rider: riderId, reason, note })

// Safety tips (Requirement 7.5) have no endpoint of their own: the server records them when the
// first ride request is sent with `safety_tips_accepted: true`. Show the tips while
// `profile.safety_tips_seen_at` is null.
