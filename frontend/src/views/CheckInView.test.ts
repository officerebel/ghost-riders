import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { h } from 'vue'
import { createMemoryHistory, createRouter, RouterView, type Router } from 'vue-router'

import type { Profile } from '@/api/types'
import { useFlashStore } from '@/stores/flash'
import { checkIn, fakeApi, LANDGRAAF, type Route, ZOETERMEER } from '@/testing/fakeApi'

import CheckInView from './CheckInView.vue'

// Friday 20 November 2026, 10:00 in Amsterdam.
const NOW = new Date('2026-11-20T09:00:00Z')

const profile: Profile = {
  home_venue: 'snowworld-landgraaf',
  level: 2,
  styles: ['park'],
  age_band: '25-34',
  bio: '',
  contact_link: '',
  is_complete: true,
  safety_tips_seen_at: null,
}

let pinia: Pinia
let router: Router
let wrapper: VueWrapper | null = null

function baseRoutes(): Record<string, Route> {
  return {
    'GET /api/venues/': { status: 200, body: [ZOETERMEER, LANDGRAAF] },
    'GET /api/profile/': { status: 200, body: profile },
  }
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  pinia = createPinia()
  setActivePinia(pinia)
  router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/home', name: 'home', component: { render: () => h('p', 'Your day') } },
      { path: '/profile', component: { render: () => h('p', 'Profile') } },
      { path: '/checkins/new', name: 'checkin-new', component: CheckInView },
      { path: '/checkins/:id(\\d+)/edit', name: 'checkin-edit', component: CheckInView },
    ],
  })
})

afterEach(() => {
  wrapper?.unmount()
  wrapper = null
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function open(path: string) {
  await router.push(path)
  await router.isReady()
  wrapper = mount({ render: () => h(RouterView) }, {
    global: { plugins: [pinia, router] },
    attachTo: document.body,
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

/** The input belonging to a visible label, as a rider would find it. */
function field(w: VueWrapper, label: string) {
  const labelEl = w.findAll('label').find((l) => l.text() === label)
  if (!labelEl) throw new Error(`No label "${label}"`)
  return w.find(`[id="${labelEl.attributes('for')}"]`)
}

/** The error text an input points to with aria-describedby. */
function describedError(w: VueWrapper, label: string): string {
  const ids = field(w, label).attributes('aria-describedby')?.split(' ') ?? []
  return ids
    .map((id) => w.find(`[id="${id}"]`))
    .filter((el) => el.classes('field-error'))
    .map((el) => el.text())
    .join(' ')
}

const venueChip = (w: VueWrapper, name: string) =>
  w.findAll('.chip').find((chip) => chip.text() === name)!

async function submit(w: VueWrapper) {
  await w.find('form').trigger('submit')
  await flushPromises()
  await flushPromises()
}

describe('CheckInView: create', () => {
  it('starts at the home venue and today, then sends venue, date and local times', async () => {
    const api = fakeApi({
      ...baseRoutes(),
      'POST /api/checkins/': {
        status: 201,
        body: checkIn(3, '2026-11-21', '14:00', '16:30', { venue: LANDGRAAF }),
      },
    })
    const w = await open('/checkins/new')

    expect(w.find('h1').text()).toBe('Check in')
    expect(venueChip(w, 'SnowWorld Landgraaf').attributes('aria-checked')).toBe('true')
    const date = field(w, 'Date')
    expect((date.element as HTMLInputElement).value).toBe('2026-11-20')
    expect(date.attributes('min')).toBe('2026-11-20')
    expect(date.attributes('max')).toBe('2026-12-04')

    await date.setValue('2026-11-21')
    await field(w, 'Start time').setValue('14:00')
    await field(w, 'End time').setValue('16:30')
    await submit(w)

    const post = api.sent.find((r) => r.method === 'POST')!
    expect(post.url).toBe('/api/checkins/')
    expect(post.body).toEqual({
      venue: 'snowworld-landgraaf',
      date: '2026-11-21',
      start_time: '14:00',
      end_time: '16:30',
    })
    expect(post.headers['X-CSRFToken']).toBe('test-token')
    expect(router.currentRoute.value.name).toBe('home')
    expect(useFlashStore().message).toBe(
      "You're checked in for Saturday 21 November, 14:00–16:30.",
    )
  })

  it('checks the 30-minute rule before sending, and focuses the field', async () => {
    const api = fakeApi(baseRoutes())
    const w = await open('/checkins/new')

    await field(w, 'Start time').setValue('14:00')
    await field(w, 'End time').setValue('14:15')
    await submit(w)

    const end = field(w, 'End time')
    expect(end.attributes('aria-invalid')).toBe('true')
    expect(describedError(w, 'End time')).toBe(
      'End time must be at least 30 minutes after the start time.',
    )
    expect(document.activeElement).toBe(end.element)
    expect(api.sent.some((r) => r.method === 'POST')).toBe(false)
  })

  it('shows field errors from the API next to the right fields', async () => {
    fakeApi({
      ...baseRoutes(),
      'POST /api/checkins/': {
        status: 400,
        body: {
          detail: 'Please check the highlighted fields.',
          fields: { end_time: ['This time has already passed.'] },
        },
      },
    })
    const w = await open('/checkins/new')

    await field(w, 'Start time').setValue('08:00')
    await field(w, 'End time').setValue('09:00')
    await submit(w)

    expect(describedError(w, 'End time')).toBe('This time has already passed.')
    expect(field(w, 'Start time').attributes('aria-invalid')).toBeUndefined()
    expect(document.activeElement).toBe(field(w, 'End time').element)
    expect(w.find('.form-error').exists()).toBe(false)
    expect(router.currentRoute.value.name).toBe('checkin-new')

    // Changing the field clears its old error.
    await field(w, 'End time').setValue('11:00')
    expect(field(w, 'End time').attributes('aria-invalid')).toBeUndefined()
  })

  it('marks the venue chips when the API rejects the venue', async () => {
    fakeApi({
      ...baseRoutes(),
      'POST /api/checkins/': {
        status: 400,
        body: { detail: 'x', fields: { venue: ['This venue is not available.'] } },
      },
    })
    const w = await open('/checkins/new')
    await field(w, 'Start time').setValue('14:00')
    await field(w, 'End time').setValue('16:00')
    await submit(w)

    const group = w.find('[role="radiogroup"]')
    expect(group.attributes('aria-invalid')).toBe('true')
    expect(w.find(`[id="${group.attributes('aria-describedby')}"]`).text()).toBe(
      'This venue is not available.',
    )
    expect(document.activeElement).toBe(w.find('.chip').element)
  })

  it('shows the overlap conflict next to the times', async () => {
    fakeApi({
      ...baseRoutes(),
      'POST /api/checkins/': {
        status: 409,
        body: { detail: 'You already have a check-in at this time.' },
      },
    })
    const w = await open('/checkins/new')
    await field(w, 'Start time').setValue('14:00')
    await field(w, 'End time').setValue('16:00')
    await submit(w)

    expect(describedError(w, 'Start time')).toBe('You already have a check-in at this time.')
    expect(document.activeElement).toBe(field(w, 'Start time').element)
  })
})

describe('CheckInView: edit and cancel', () => {
  const existing = checkIn(7, '2026-11-22', '18:00', '20:00')

  it('loads the check-in and saves changes with PATCH', async () => {
    const api = fakeApi({
      ...baseRoutes(),
      'GET /api/checkins/7/': { status: 200, body: existing },
      'PATCH /api/checkins/7/': { status: 200, body: { ...existing, end_time: '21:00' } },
    })
    const w = await open('/checkins/7/edit')

    expect(w.find('h1').text()).toBe('Edit check-in')
    expect(venueChip(w, 'SnowWorld Zoetermeer').attributes('aria-checked')).toBe('true')
    expect((field(w, 'Date').element as HTMLInputElement).value).toBe('2026-11-22')
    expect((field(w, 'Start time').element as HTMLInputElement).value).toBe('18:00')

    await field(w, 'End time').setValue('21:00')
    await submit(w)

    const patch = api.sent.find((r) => r.method === 'PATCH')!
    expect(patch.url).toBe('/api/checkins/7/')
    expect(patch.body).toEqual({
      venue: 'snowworld-zoetermeer',
      date: '2026-11-22',
      start_time: '18:00',
      end_time: '21:00',
    })
    expect(router.currentRoute.value.name).toBe('home')
    expect(useFlashStore().message).toBe('Check-in updated.')
  })

  it('asks before cancelling, then cancels with DELETE', async () => {
    const api = fakeApi({
      ...baseRoutes(),
      'GET /api/checkins/7/': { status: 200, body: existing },
      'DELETE /api/checkins/7/': { status: 204 },
    })
    const w = await open('/checkins/7/edit')

    await w.find('.cancel button').trigger('click')
    expect(w.find('#confirm-question').text()).toBe(
      'Cancel Sunday 22 November, 18:00–20:00 at SnowWorld Zoetermeer?',
    )
    expect((document.activeElement as HTMLElement).textContent?.trim()).toBe('Keep it')
    expect(api.sent.some((r) => r.method === 'DELETE')).toBe(false)

    await w.find('.btn-danger').trigger('click')
    await flushPromises()
    await flushPromises()

    const del = api.sent.find((r) => r.method === 'DELETE')!
    expect(del.url).toBe('/api/checkins/7/')
    expect(del.headers['X-CSRFToken']).toBe('test-token')
    expect(router.currentRoute.value.name).toBe('home')
    expect(useFlashStore().message).toBe('Check-in cancelled.')
  })

  it('says so when the check-in is not found or not the rider’s', async () => {
    fakeApi(baseRoutes())
    const w = await open('/checkins/99/edit')

    expect(w.find('.gone').text()).toContain("We couldn't find that check-in.")
    expect(w.find('form').exists()).toBe(false)
  })

  it('does not offer to edit a cancelled check-in', async () => {
    fakeApi({
      ...baseRoutes(),
      'GET /api/checkins/7/': { status: 200, body: { ...existing, status: 'cancelled' } },
    })
    const w = await open('/checkins/7/edit')

    expect(w.find('.gone').text()).toContain('This check-in was cancelled.')
    expect(w.find('form').exists()).toBe(false)
    expect(w.find('.cancel').exists()).toBe(false)
  })
})
