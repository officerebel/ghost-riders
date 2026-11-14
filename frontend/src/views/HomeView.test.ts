import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '@/stores/auth'
import { useFlashStore } from '@/stores/flash'
import { checkIn, fakeApi, LANDGRAAF } from '@/testing/fakeApi'

import HomeView from './HomeView.vue'

// Friday 20 November 2026, 10:00 in Amsterdam.
const NOW = new Date('2026-11-20T09:00:00Z')

let pinia: Pinia

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['Date'] })
  vi.setSystemTime(NOW)
  pinia = createPinia()
  setActivePinia(pinia)
  useAuthStore().me = { id: 5, email: 'sam@example.com', display_name: 'Sam', is_staff: false }
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function mountHome() {
  const wrapper = mount(HomeView, {
    global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

const links = (wrapper: Awaited<ReturnType<typeof mountHome>>) =>
  wrapper.findAllComponents(RouterLinkStub).map((link) => [link.text(), link.props('to')])

describe('HomeView', () => {
  it('invites the rider to check in when they have no check-ins', async () => {
    fakeApi({ 'GET /api/checkins/': { status: 200, body: [] } })
    const wrapper = await mountHome()

    expect(wrapper.find('h1').text()).toBe('Hey Sam')
    expect(wrapper.find('.empty h2').text()).toBe('No check-ins yet')
    expect(links(wrapper)).toEqual([['Check in', '/checkins/new']])
    expect(wrapper.find('.day-timeline').exists()).toBe(false)
  })

  it('shows upcoming check-ins per day with crew state, match counts and links', async () => {
    const today = checkIn(1, '2026-11-20', '14:00', '16:00')
    const later = checkIn(2, '2026-11-24', '19:00', '21:00', { venue: LANDGRAAF })
    fakeApi({
      'GET /api/checkins/': { status: 200, body: [later, today] },
      'GET /api/checkins/1/matches/': { status: 200, body: [{}, {}, {}] },
      'GET /api/checkins/1/crew/': { status: 200, body: [{ rider_id: 9 }] },
      'GET /api/checkins/2/matches/': { status: 200, body: [] },
      'GET /api/checkins/2/crew/': { status: 200, body: [] },
    })
    const wrapper = await mountHome()

    const days = wrapper.findAll('.day')
    expect(days.map((day) => day.attributes('data-date'))).toEqual(['2026-11-20', '2026-11-24'])
    const [todayCard, laterCard] = [days[0]!, days[1]!]
    expect(todayCard.find('h2').text()).toBe('Today Friday 20 November')
    expect(laterCard.find('h2').text()).toBe('Tuesday 24 November')

    const first = todayCard.find('[data-checkin-id="1"].day-timeline__entry')
    expect(first.text()).toContain('14:00–16:00')
    expect(first.text()).toContain('In a crew · 3 matches')
    const second = laterCard.find('[data-checkin-id="2"].day-timeline__entry')
    expect(second.text()).toContain('SnowWorld Landgraaf')
    expect(second.text()).toContain('Looking for a crew · No matches yet')

    expect(links(wrapper)).toEqual(
      expect.arrayContaining([
        ['Check in', '/checkins/new'],
        ['Edit, 14:00–16:00 at SnowWorld Zoetermeer', '/checkins/1/edit'],
        ['Edit, 19:00–21:00 at SnowWorld Landgraaf', '/checkins/2/edit'],
      ]),
    )
  })

  it('still shows a check-in when its match count fails to load', async () => {
    fakeApi({
      'GET /api/checkins/': { status: 200, body: [checkIn(1, '2026-11-21', '14:00', '16:00')] },
      'GET /api/checkins/1/matches/': { status: 500, body: { detail: 'Server error.' } },
      'GET /api/checkins/1/crew/': { status: 200, body: [] },
    })
    const wrapper = await mountHome()

    expect(wrapper.find('.day h2').text()).toBe('Tomorrow Saturday 21 November')
    const entry = wrapper.find('.day-timeline__entry')
    expect(entry.text()).toContain('Looking for a crew')
    expect(entry.text()).not.toContain('match')
  })

  it('shows the message left by the check-in page once', async () => {
    fakeApi({ 'GET /api/checkins/': { status: 200, body: [] } })
    useFlashStore().show('Check-in cancelled.')
    const wrapper = await mountHome()

    expect(wrapper.find('[role="status"]').text()).toBe('Check-in cancelled.')
    expect(useFlashStore().message).toBe('')
  })

  it('shows an error with a retry when the check-ins fail to load', async () => {
    const api = fakeApi({ 'GET /api/checkins/': { status: 503, body: { detail: 'Down.' } } })
    const wrapper = await mountHome()

    expect(wrapper.find('.load-error').text()).toContain("Couldn't load your check-ins.")
    api.routes['GET /api/checkins/'] = { status: 200, body: [] }
    await wrapper.find('.load-error button').trigger('click')
    await flushPromises()

    expect(wrapper.find('.load-error').exists()).toBe(false)
    expect(wrapper.find('.empty').exists()).toBe(true)
  })
})
