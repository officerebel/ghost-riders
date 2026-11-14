import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { listNotifications, markNotificationsRead } from '@/api/notifications'
import type { AppNotification } from '@/api/types'

/** Requirement 5.6: notifications are fetched every 60 seconds (no WebSockets). */
export const POLL_INTERVAL_MS = 60_000

export const useNotificationsStore = defineStore('notifications', () => {
  const items = ref<AppNotification[]>([])
  const unreadCount = ref(0)
  const loaded = ref(false)
  let timer: ReturnType<typeof setInterval> | null = null
  let inFlight: Promise<void> | null = null

  const unread = computed(() => items.value.filter((n) => n.read_at === null))

  function refresh(): Promise<void> {
    inFlight ??= listNotifications()
      .then((data) => {
        items.value = data.results
        unreadCount.value = data.unread_count
        loaded.value = true
      })
      // A failed poll keeps the last known state; the next tick tries again.
      .catch(() => undefined)
      .finally(() => {
        inFlight = null
      })
    return inFlight
  }

  function onVisibilityChange(): void {
    // Catch up straight away when the rider comes back to the tab.
    if (document.visibilityState === 'visible') void refresh()
  }

  function tick(): void {
    // Don't poll in a hidden tab; onVisibilityChange catches up.
    if (document.visibilityState !== 'hidden') void refresh()
  }

  function start(): void {
    if (timer !== null) return
    void refresh()
    timer = setInterval(tick, POLL_INTERVAL_MS)
    document.addEventListener('visibilitychange', onVisibilityChange)
  }

  function stop(): void {
    if (timer !== null) clearInterval(timer)
    timer = null
    document.removeEventListener('visibilitychange', onVisibilityChange)
    items.value = []
    unreadCount.value = 0
    loaded.value = false
  }

  async function markRead(ids?: number[]): Promise<void> {
    await markNotificationsRead(ids)
    const now = new Date().toISOString()
    let changed = 0
    for (const item of items.value) {
      if (item.read_at === null && (ids === undefined || ids.includes(item.id))) {
        item.read_at = now
        changed += 1
      }
    }
    unreadCount.value = ids === undefined ? 0 : Math.max(0, unreadCount.value - changed)
  }

  return { items, unread, unreadCount, loaded, refresh, start, stop, markRead }
})
