import { api } from './client'

// Data export and account deletion (tasks 13.1 and 13.2). Matches `accounts/views.py`.

/** Everything stored about the rider, as returned by `GET me/export/`. */
export type MyDataExport = Record<string, unknown>

export const exportMyData = () => api.get<MyDataExport>('/me/export/')

/** Deletes the account. The password is checked again; a wrong one fails with field `password`. */
export const deleteAccount = (password: string) => api.delete('/me/', { password })
