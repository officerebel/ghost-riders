import { api } from './client'
import type { BlockEntry, ReportReason } from './types'

// Blocks, reports and safety tips (tasks 10 and 11.5). ASSUMED CONTRACT, see types.ts.

export const listBlocks = () => api.get<BlockEntry[]>('/blocks/')
export const blockRider = (riderId: number) => api.post<BlockEntry>('/blocks/', { blocked: riderId })
export const unblock = (blockId: number) => api.delete(`/blocks/${blockId}/`)
export const reportRider = (riderId: number, reason: ReportReason, note: string) =>
  api.post('/reports/', { reported: riderId, reason, note })
/** Tells the server the rider has seen the safety tips. Unknown fields are ignored until it lands. */
export const markSafetyTipsSeen = () => api.patch('/profile/', { safety_tips_seen: true })
