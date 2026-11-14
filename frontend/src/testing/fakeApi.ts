// Test helpers: a fake `fetch` that answers per "METHOD /api/path" and records every
// request, plus shared fixtures. Only imported by *.test.ts files.
import { vi } from 'vitest'

import type { CheckIn, Venue } from '@/api/types'

export type Route = { status: number; body?: unknown }

export interface SentRequest {
  method: string
  url: string
  body: unknown
  headers: Record<string, string>
}

export function fakeApi(routes: Record<string, Route>) {
  const sent: SentRequest[] = []
  const fetchMock = vi.fn(async (url: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    sent.push({
      method,
      url,
      body: typeof init.body === 'string' ? JSON.parse(init.body) : undefined,
      headers: (init.headers ?? {}) as Record<string, string>,
    })
    const route = routes[`${method} ${url}`] ?? { status: 404, body: { detail: 'Not found.' } }
    return {
      ok: route.status >= 200 && route.status < 300,
      status: route.status,
      json: async () => route.body ?? {},
    } as Response
  })
  vi.stubGlobal('fetch', fetchMock)
  // The client sends this cookie's value as X-CSRFToken on unsafe requests.
  document.cookie = 'csrftoken=test-token'
  return { routes, sent, fetchMock }
}

export const ZOETERMEER: Venue = {
  slug: 'snowworld-zoetermeer',
  name: 'SnowWorld Zoetermeer',
  city: 'Zoetermeer',
  country: 'NL',
  timezone: 'Europe/Amsterdam',
}

export const LANDGRAAF: Venue = {
  slug: 'snowworld-landgraaf',
  name: 'SnowWorld Landgraaf',
  city: 'Landgraaf',
  country: 'NL',
  timezone: 'Europe/Amsterdam',
}

/** A check-in as `GET checkins/` returns it. Times are Amsterdam winter time (UTC+1). */
export function checkIn(
  id: number,
  date: string,
  start: string,
  end: string,
  overrides: Partial<CheckIn> = {},
): CheckIn {
  const instant = (time: string) => new Date(`${date}T${time}:00+01:00`).toISOString()
  return {
    id,
    venue: ZOETERMEER,
    date,
    start_time: start,
    end_time: end,
    start_at: instant(start),
    end_at: instant(end),
    status: 'active',
    ...overrides,
  }
}
