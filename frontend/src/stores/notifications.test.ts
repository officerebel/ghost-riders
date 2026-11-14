import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { NotificationList } from '@/api/types'

import { POLL_INTERVAL_MS, useNotificationsStore } from './notifications'


type FetchCall = [string, { method?: string; body?: string }]

function callOf(mock: ReturnType<typeof vi.fn>, n: number): FetchCall {
  const call = mock.mock.calls[n]
  if (!call) throw new Error(`fetch was not called ${n + 1} times`)
  return call as FetchCall
}

function list(unread: number): NotificationList {
  return {
    unread_count: unread,
    results: Array.from({ length: unread }, (_, i) => ({
      id: i + 1,
      kind: 'ride_request' as const,
      payload: { ride_request_id: i + 1 },
      created_at: '2026-11-20T18:00:00Z',
      read_at: null,
    })),
  }
}

function respond(body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status: 200,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('notifications store', () => {
  let fetchMock: ReturnType<typeof vi.fn>

  beforeEach(() => {
    vi.useFakeTimers()
    setActivePinia(createPinia())
    document.cookie = 'csrftoken=test-token'
    fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
  })

  afterEach(() => {
    useNotificationsStore().stop()
    vi.unstubAllGlobals()
    vi.useRealTimers()
  })

  it('fetches right away and then every 60 seconds', async () => {
    fetchMock.mockResolvedValueOnce(respond(list(1))).mockResolvedValueOnce(respond(list(3)))
    const store = useNotificationsStore()

    store.start()
    await vi.advanceTimersByTimeAsync(0)
    expect(store.unreadCount).toBe(1)
    expect(fetchMock).toHaveBeenCalledTimes(1)

    await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS - 1)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(1)
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(store.unreadCount).toBe(3)
  })

  it('starts only once and stops polling and clears state on stop', async () => {
    fetchMock.mockResolvedValue(respond(list(2)))
    const store = useNotificationsStore()
    store.start()
    store.start()
    await vi.advanceTimersByTimeAsync(0)
    expect(fetchMock).toHaveBeenCalledTimes(1)

    store.stop()
    expect(store.unreadCount).toBe(0)
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS * 3)
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('keeps the last state when a poll fails', async () => {
    fetchMock.mockResolvedValueOnce(respond(list(2))).mockRejectedValueOnce(new TypeError('offline'))
    const store = useNotificationsStore()
    store.start()
    await vi.advanceTimersByTimeAsync(POLL_INTERVAL_MS)
    expect(fetchMock).toHaveBeenCalledTimes(2)
    expect(store.unreadCount).toBe(2)
  })

  it('marks one or all as read', async () => {
    fetchMock
      .mockResolvedValueOnce(respond(list(3)))
      .mockResolvedValueOnce(respond({ updated: 1 }))
      .mockResolvedValueOnce(respond({ updated: 2 }))
    const store = useNotificationsStore()
    await store.refresh()

    await store.markRead([2])
    expect(store.unreadCount).toBe(2)
    expect(JSON.parse(callOf(fetchMock, 1)[1].body ?? '')).toEqual({ ids: [2] })

    await store.markRead()
    expect(store.unreadCount).toBe(0)
    expect(store.unread).toHaveLength(0)
    expect(JSON.parse(callOf(fetchMock, 2)[1].body ?? '')).toEqual({})
  })
})
