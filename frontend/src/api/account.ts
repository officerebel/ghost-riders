import { api } from './client'

// Data export and account deletion (tasks 13.1 and 13.2). ASSUMED CONTRACT, see types.ts.

export const exportMyData = () => api.get<unknown>('/me/export/')
export const deleteAccount = (password: string) => api.delete('/me/', { password })
