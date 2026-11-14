import { api } from './client'
import type { NotificationList } from './types'

export const listNotifications = () => api.get<NotificationList>('/notifications/')
/** Leave out `ids` to mark everything as read. */
export const markNotificationsRead = (ids?: number[]) =>
  api.post<{ updated: number }>('/notifications/read/', ids ? { ids } : {})
