import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Timeline, Venue } from '@/api/types'
import { useAuthStore } from '@/stores/auth'
import LandingView from './LandingView.vue'

const DAY = '2026-11-20'
const ZOETERMEER = '[data-venue="snowworld-zoetermeer"]'
const LANDGRAAF = '[data-venue="snowworld-landgraaf"]'

const venues: Venue[] = [
  {
    slug: 'snowworld-zoetermeer',
    name: 'SnowWorld Zoetermeer',
    city: 'Zoetermeer',
    country: 'NL',
    timezone: 'Europe/Amsterdam',
  },
  {
    slug: 'snowworld-landgraaf',
    name: 'SnowWorld Landgraaf',
    city: 'Landgraaf',
    country: 'NL',
    timezone: 'Europe/Amsterdam',
  },
]

/** The shape of `GET venues/{slug}/timeline`: 08:00–24:00 blocks with counts only. */
function timeline(slug: string, riders: Record<number, number>): Timeline {
  const pad = (n: number) => String(n).padStart(2, '0')
  const blocks = Array.from({ length: 16 }, (_, i) => {
    const hour = 8 + i
    return {
      start: `${pad(hour)}:00`,
      end: hour === 23 ? '24:00' : `${pad(hour + 1)}:00`,
      riders: riders[hour] ?? 0,
    }
  })
  const total = Object.values(riders).reduce((sum, n) => Math.max(sum, n), 0)
  return { venue: slug, date: DAY, total_riders: total, blocks }
}

type Route = { status: number; body: unknown }
let routes: Record<string, Route>
let fetchMock: ReturnType<typeof vi.fn>

function respond(route: Route | undefined): Response {
  const { status, body } = route ?? { status: 404, body: { detail: 'Not found.' } }
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response
}

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  routes = {
    '/api/venues/': { status: 200, body: venues },
    '/api/venues/snowworld-zoetermeer/timeline/': {
      status: 200,
      body: timeline('snowworld-zoetermeer', { 14: 4, 15: 3 }),
    },
    '/api/venues/snowworld-landgraaf/timeline/': {
      status: 200,
      body: timeline('snowworld-landgraaf', { 19: 2 }),
    },
  }
  fetchMock = vi.fn(async (url: string) => respond(routes[url]))
  vi.stubGlobal('fetch', fetchMock)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

async function mountLanding() {
  const wrapper = mount(LandingView, {
    global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

const linkTargets = (wrapper: Awaited<ReturnType<typeof mountLanding>>) =>
  wrapper.findAllComponents(RouterLinkStub).map((link) => [link.text(), link.props('to')])

describe('LandingView', () => {
  it('shows the pitch, sign-up and log-in links and the venue disclaimer', async () => {
    const wrapper = await mountLanding()

    expect(wrapper.find('.pitch').text()).toBe(
      "AI can teach you a trick. It can't ride the lift with you.",
    )
    expect(linkTargets(wrapper)).toEqual(
      expect.arrayContaining([
        ['Find your crew', '/signup'],
        ['Log in', '/login'],
      ]),
    )
    expect(wrapper.find('.disclaimer').text()).toContain(
      'not affiliated with or endorsed by SnowWorld or any other venue',
    )
  })

  it("renders today's public timeline for every venue, counts only", async () => {
    const wrapper = await mountLanding()

    const cards = wrapper.findAll('[data-venue]')
    expect(cards.map((card) => card.find('h3').text())).toEqual([
      'Today at SnowWorld Zoetermeer',
      'Today at SnowWorld Landgraaf',
    ])
    expect(cards.every((card) => card.find('.day-timeline--public').exists())).toBe(true)
    expect(wrapper.find(`${ZOETERMEER} [data-hour="14"]`).text()).toContain('4 riders')
    expect(wrapper.find(`${LANDGRAAF} [data-hour="19"]`).text()).toContain('2 riders')

    // The page asks for today without a date, so the server uses the venue's own time zone.
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/venues/snowworld-landgraaf/timeline/',
      expect.objectContaining({ method: 'GET' }),
    )
  })

  it('keeps the other venues working when one timeline fails, and can retry it', async () => {
    const path = '/api/venues/snowworld-landgraaf/timeline/'
    const working = { status: 200, body: timeline('snowworld-landgraaf', { 19: 2 }) }
    routes[path] = { status: 500, body: { detail: 'Server error.' } }
    const wrapper = await mountLanding()

    expect(wrapper.find(`${ZOETERMEER} .day-timeline--public`).exists()).toBe(true)
    expect(wrapper.find(`${LANDGRAAF} .day-timeline`).exists()).toBe(false)
    expect(wrapper.find(`${LANDGRAAF} .venue-error`).text()).toContain(
      "Couldn't load today's riders at SnowWorld Landgraaf.",
    )

    routes[path] = working
    await wrapper.find(`${LANDGRAAF} .venue-error button`).trigger('click')
    await flushPromises()

    expect(wrapper.find(`${LANDGRAAF} .venue-error`).exists()).toBe(false)
    expect(wrapper.find(`${LANDGRAAF} [data-hour="19"]`).text()).toContain('2 riders')
  })

  it('puts the busiest venue first', async () => {
    routes['/api/venues/snowworld-landgraaf/timeline/'] = {
      status: 200,
      body: timeline('snowworld-landgraaf', { 19: 9 }),
    }
    const wrapper = await mountLanding()
    expect(wrapper.findAll('[data-venue]').map((card) => card.find('h3').text())).toEqual([
      'Today at SnowWorld Landgraaf',
      'Today at SnowWorld Zoetermeer',
    ])
  })

  it('invites the first check-in when nobody is riding yet', async () => {
    routes['/api/venues/snowworld-landgraaf/timeline/'] = {
      status: 200,
      body: timeline('snowworld-landgraaf', {}),
    }
    const wrapper = await mountLanding()

    expect(wrapper.find(LANDGRAAF).text()).toContain('No riders checked in yet.')
    expect(wrapper.find(`${LANDGRAAF} .venue-empty`).exists()).toBe(true)
    expect(wrapper.find(`${ZOETERMEER} .venue-empty`).exists()).toBe(false)
  })

  it('shows an error with a retry when the venue list fails', async () => {
    routes['/api/venues/'] = { status: 503, body: { detail: 'Down for maintenance.' } }
    const wrapper = await mountLanding()

    expect(wrapper.find('.venues-error').text()).toContain("Couldn't load the venues.")
    expect(wrapper.find('.pitch').exists()).toBe(true)

    routes['/api/venues/'] = { status: 200, body: venues }
    await wrapper.find('.venues-error button').trigger('click')
    await flushPromises()
    await flushPromises()

    expect(wrapper.findAll('[data-venue]')).toHaveLength(2)
  })

  it('links logged-in riders to their day instead of sign-up', async () => {
    useAuthStore().me = { id: 1, email: 'sam@example.com', display_name: 'Sam', is_staff: false }
    const wrapper = await mountLanding()

    const targets = linkTargets(wrapper)
    expect(targets).toContainEqual(['Go to your day', '/home'])
    expect(targets.some(([, to]) => to === '/signup')).toBe(false)
  })
})
