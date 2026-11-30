// Tasks 11.5, 11.6 and 11.8: matches, ride requests, crews and safety actions.
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CrewMember, Match, Profile, RideRequest } from '@/api/types'
import { checkIn, fakeApi } from '@/testing/fakeApi'

import CheckInDetailView from './CheckInDetailView.vue'
import CrewView from './CrewView.vue'
import RequestsView from './RequestsView.vue'

vi.mock('vue-router', () => ({ useRoute: () => ({ params: { id: '1' } }) }))

const MINE = checkIn(1, '2026-11-20', '19:00', '21:00')

const rider = { level: 2 as const, styles: ['park' as const], age_band: '25-34' as const }

const match: Match = {
  checkin_id: 2,
  rider_id: 9,
  display_name: 'Noor',
  is_demo: true,
  ...rider,
  trick_goals: [{ name: 'Backside 360', status: 'working_on' }],
  overlap_start: '19:30',
  overlap_end: '21:00',
  score: 80,
  reasons: ['Same level', 'Also working on Backside 360'],
  badges: ['Trick of the month · Nov 2026'],
}

function profile(seenTips: boolean): Profile {
  return {
    home_venue: 'snowworld-zoetermeer',
    level: 2,
    styles: ['park'],
    age_band: '25-34',
    bio: '',
    contact_link: 'https://wa.me/31600000001',
    is_complete: true,
    safety_tips_seen_at: seenTips ? '2026-11-01T10:00:00Z' : null,
  }
}

const sent: RideRequest = {
  id: 50,
  direction: 'outgoing',
  status: 'pending',
  message: '',
  my_checkin: 1,
  other_checkin: 2,
  other_rider: { id: 9, display_name: 'Noor', is_demo: true, ...rider },
  venue: 'snowworld-zoetermeer',
  date: '2026-11-20',
  overlap_start: '19:30',
  overlap_end: '21:00',
  created_at: '2026-11-14T10:00:00Z',
  responded_at: null,
}

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  // jsdom has no modal dialogs.
  HTMLDialogElement.prototype.showModal = vi.fn()
  HTMLDialogElement.prototype.close = vi.fn()
})

afterEach(() => vi.unstubAllGlobals())

async function mountView(component: object) {
  const wrapper = mount(component, {
    global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  await flushPromises()
  return wrapper
}

function detailRoutes(seenTips: boolean, requests: RideRequest[] = []) {
  return fakeApi({
    'GET /api/checkins/1/': { status: 200, body: MINE },
    'GET /api/checkins/1/matches/': { status: 200, body: [match] },
    'GET /api/checkins/1/crew/': { status: 200, body: [] },
    'GET /api/ride-requests/': { status: 200, body: requests },
    'GET /api/profile/': { status: 200, body: profile(seenTips) },
    'POST /api/ride-requests/': { status: 201, body: sent },
    'POST /api/blocks/': { status: 201, body: { id: 3, rider: 9, display_name: 'Noor' } },
  })
}

describe('CheckInDetailView', () => {
  it('shows match cards with reasons, the demo badge and no contact link', async () => {
    detailRoutes(true)
    const wrapper = await mountView(CheckInDetailView)
    const card = wrapper.find('[data-test="match"]')
    expect(card.text()).toContain('Noor')
    expect(card.text()).toContain('Demo')
    expect(card.text()).toContain('Also working on Backside 360')
    expect(card.text()).toContain('19:30–21:00')
    expect(wrapper.html()).not.toContain('wa.me')
  })

  it('shows the safety tips before the first request and sends safety_tips_accepted', async () => {
    const api = detailRoutes(false)
    const wrapper = await mountView(CheckInDetailView)

    await wrapper.find('[data-test="ride-together"]').trigger('click')
    await wrapper.find('textarea').setValue('Park laps?')
    await wrapper.find('[data-test="compose"]').trigger('submit')
    expect(wrapper.find('dialog').exists()).toBe(true)
    expect(api.sent.some((r) => r.method === 'POST')).toBe(false)

    await wrapper.find('[data-test="tips-accept"]').trigger('click')
    await flushPromises()
    const post = api.sent.find((r) => r.method === 'POST' && r.url === '/api/ride-requests/')
    expect(post?.body).toEqual({
      sender_checkin: 1,
      receiver_checkin: 2,
      message: 'Park laps?',
      safety_tips_accepted: true,
    })
    expect(wrapper.find('[data-test="match"]').text()).toContain('Request sent')
  })

  it('skips the tips once the rider has seen them', async () => {
    const api = detailRoutes(true)
    const wrapper = await mountView(CheckInDetailView)
    await wrapper.find('[data-test="ride-together"]').trigger('click')
    await wrapper.find('[data-test="compose"]').trigger('submit')
    await flushPromises()
    expect(wrapper.find('dialog').exists()).toBe(false)
    const post = api.sent.find((r) => r.method === 'POST')
    expect(post?.body).toEqual({ sender_checkin: 1, receiver_checkin: 2, message: '' })
  })

  it('shows "Not this time" for a declined request', async () => {
    detailRoutes(true, [{ ...sent, status: 'not_this_time' }])
    const wrapper = await mountView(CheckInDetailView)
    expect(wrapper.find('[data-test="match"]').text()).toContain('Not this time')
    expect(wrapper.find('[data-test="ride-together"]').exists()).toBe(false)
  })

  it('blocks a rider from the match card and removes the card', async () => {
    const api = detailRoutes(true)
    const wrapper = await mountView(CheckInDetailView)
    await wrapper.find('[data-test="open-block"]').trigger('click')
    await wrapper.find('[data-test="confirm-block"]').trigger('click')
    await flushPromises()
    expect(api.sent.find((r) => r.url === '/api/blocks/')?.body).toEqual({ rider: 9 })
    expect(wrapper.findAll('[data-test="match"]')).toHaveLength(0)
  })

  it('reports a rider with a reason', async () => {
    const api = detailRoutes(true)
    api.routes['POST /api/reports/'] = { status: 201, body: {} }
    const wrapper = await mountView(CheckInDetailView)
    await wrapper.find('[data-test="open-report"]').trigger('click')
    await wrapper.find('input[value="unsafe"]').setValue(true)
    await wrapper.find('[data-test="report-form"]').trigger('submit')
    await flushPromises()
    expect(api.sent.find((r) => r.url === '/api/reports/')?.body).toEqual({
      rider: 9,
      reason: 'unsafe',
      note: '',
    })
    expect(wrapper.text()).toContain("Thanks, we'll review it.")
  })
})

describe('RequestsView', () => {
  it('accepts an incoming request and labels a declined outgoing one "Not this time"', async () => {
    const incoming: RideRequest = { ...sent, id: 60, direction: 'incoming', message: 'Rails?' }
    const outgoing: RideRequest = { ...sent, id: 61, status: 'not_this_time' }
    const api = fakeApi({
      'GET /api/ride-requests/': { status: 200, body: [incoming, outgoing] },
      'POST /api/ride-requests/60/accept/': {
        status: 200,
        body: { ...incoming, status: 'accepted' },
      },
    })
    const wrapper = await mountView(RequestsView)
    expect(wrapper.find('[data-test="incoming"]').text()).toContain('“Rails?”')
    expect(wrapper.find('[data-test="outgoing"] [data-test="status"]').text()).toBe('Not this time')

    await wrapper.find('[data-test="accept"]').trigger('click')
    await flushPromises()
    expect(api.sent.some((r) => r.url === '/api/ride-requests/60/accept/')).toBe(true)
    expect(wrapper.find('[data-test="incoming"]').text()).toContain('Accepted, you are a crew')
  })
})

describe('CrewView', () => {
  const member: CrewMember = {
    id: 9,
    display_name: 'Noor',
    is_demo: false,
    ...rider,
    contact_link: 'https://wa.me/31611111111',
    checkin_id: 2,
    ride_request_id: 50,
    start_time: '19:30',
    end_time: '21:00',
    session_ended: false,
    feedback_given: false,
    badges: [],
  }

  it('shows the crew member contact link as a safe external link', async () => {
    fakeApi({
      'GET /api/checkins/1/': { status: 200, body: MINE },
      'GET /api/checkins/1/crew/': { status: 200, body: [member] },
    })
    const wrapper = await mountView(CrewView)
    const link = wrapper.find('[data-test="contact-link"]')
    expect(link.attributes('href')).toBe('https://wa.me/31611111111')
    expect(link.attributes('rel')).toContain('noopener')
    expect(wrapper.find('[data-test="feedback"]').exists()).toBe(false)
  })

  it('never makes a non-https link clickable', async () => {
    fakeApi({
      'GET /api/checkins/1/': { status: 200, body: MINE },
      'GET /api/checkins/1/crew/': {
        status: 200,
        body: [{ ...member, contact_link: 'javascript:alert(1)' }],
      },
    })
    const wrapper = await mountView(CrewView)
    expect(wrapper.find('[data-test="contact-link"]').exists()).toBe(false)
    expect(wrapper.html()).not.toContain('javascript:')
  })

  it('asks "landed it?" after the session and sends the landed trick goals', async () => {
    const api = fakeApi({
      'GET /api/checkins/1/': { status: 200, body: MINE },
      'GET /api/checkins/1/crew/': { status: 200, body: [{ ...member, session_ended: true }] },
      'GET /api/trick-goals/': {
        status: 200,
        body: [
          { id: 7, name: 'Backside 360', status: 'working_on' },
          { id: 8, name: 'Ollie', status: 'landed' },
        ],
      },
      'POST /api/ride-requests/50/feedback/': { status: 200, body: { happened: true } },
    })
    const wrapper = await mountView(CrewView)
    const form = wrapper.find('[data-test="feedback"]')
    await form.find('input[type="radio"]').setValue(true)
    const boxes = wrapper.findAll('[data-test="feedback"] input[type="checkbox"]')
    expect(boxes).toHaveLength(1)
    await boxes[0]!.setValue(true)
    await wrapper.find('[data-test="feedback"]').trigger('submit')
    await flushPromises()
    expect(api.sent.find((r) => r.url === '/api/ride-requests/50/feedback/')?.body).toEqual({
      happened: true,
      landed_trick_goals: [7],
    })
    expect(wrapper.find('[data-test="feedback"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('Nice one!')
  })
})
