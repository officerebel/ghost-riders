// Trick of the month, phase A (task 18.5): the banner and the crew heart.
import { flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { Challenge, CrewLanding, CrewMember } from '@/api/types'
import { useAuthStore } from '@/stores/auth'
import { fakeApi } from '@/testing/fakeApi'
import ChallengeBanner from './ChallengeBanner.vue'
import RiderCard from './RiderCard.vue'
import CrewLandingPanel from './CrewLandingPanel.vue'

const CHALLENGE: Challenge = {
  id: 1,
  month: '2026-12-01',
  description: 'Land it in a crew session.',
  prize_text: '',
  safety_note: "Only try tricks within your level and follow the venue's park rules.",
  tricks: [
    { level_group: 'beginner', level_label: 'Beginner', trick_id: 1, trick_name: 'Nose press' },
    {
      level_group: 'intermediate',
      level_label: 'Intermediate',
      trick_id: 2,
      trick_name: 'Boardslide on a box',
    },
    { level_group: 'advanced', level_label: 'Advanced and expert', trick_id: 3, trick_name: '540' },
  ],
  joined_count: 3,
  landed_count: 1,
  my_entry: null,
}

const MEMBER: CrewMember = {
  id: 9,
  display_name: 'Noor',
  is_demo: false,
  level: 2,
  styles: ['park'],
  age_band: '25-34',
  contact_link: 'https://wa.me/31600000009',
  checkin_id: 2,
  ride_request_id: 7,
  start_time: '19:00',
  end_time: '21:00',
  session_ended: true,
  feedback_given: true,
  badges: [],
}

const stubs = { stubs: { RouterLink: RouterLinkStub } }

beforeEach(() => setActivePinia(createPinia()))
afterEach(() => vi.unstubAllGlobals())

describe('ChallengeBanner', () => {
  it('stays hidden when there is no challenge this month', async () => {
    fakeApi({ 'GET /api/challenges/current/': { status: 204 } })
    const banner = mount(ChallengeBanner, { global: stubs })
    await flushPromises()
    expect(banner.find('[data-test="challenge-banner"]').exists()).toBe(false)
  })

  it('picks the trick for your level and joins it', async () => {
    useAuthStore().me = { id: 1, email: 'sam@example.com', display_name: 'Sam', is_staff: false }
    const api = fakeApi({
      'GET /api/challenges/current/': { status: 200, body: CHALLENGE },
      'GET /api/profile/': { status: 200, body: { level: 2, is_complete: true } },
      'POST /api/challenges/current/join/': {
        status: 200,
        body: {
          ...CHALLENGE,
          joined_count: 4,
          my_entry: { level_group: 'intermediate', trick_name: 'Boardslide on a box', landed: false },
        },
      },
    })
    const banner = mount(ChallengeBanner, { global: stubs })
    await flushPromises()
    expect(banner.get('h2').text()).toBe('Boardslide on a box')
    expect(banner.text()).toContain(CHALLENGE.safety_note)
    await banner.get('[data-test="challenge-join"]').trigger('click')
    await flushPromises()
    expect(api.sent.at(-1)?.body).toEqual({ level_group: 'intermediate' })
    expect(banner.get('[data-test="challenge-joined"]').text()).toContain('crew confirms it')
    expect(banner.text()).toContain('4 riders in')
  })

  it('asks logged-out visitors to sign up and shows all three tricks', async () => {
    fakeApi({ 'GET /api/challenges/current/': { status: 200, body: CHALLENGE } })
    const banner = mount(ChallengeBanner, { global: stubs })
    await flushPromises()
    expect(banner.findAll('[role="radio"]').map((b) => b.text())).toEqual([
      'Beginner: Nose press',
      'Intermediate: Boardslide on a box',
      'Advanced and expert: 540',
    ])
    expect(banner.findComponent(RouterLinkStub).props('to')).toBe('/signup')
  })
})

describe('CrewLandingPanel', () => {
  const claimed: CrewLanding = {
    id: 5,
    ride_request_id: 7,
    is_mine: false,
    rider_display_name: 'Noor',
    trick_name: 'Boardslide on a box',
    clip_url: 'https://www.instagram.com/p/abc',
    confirmed: false,
  }

  it('lets the other rider confirm a landing with a heart', async () => {
    const api = fakeApi({
      'POST /api/landings/5/confirm/': { status: 200, body: { ...claimed, confirmed: true } },
    })
    const panel = mount(CrewLandingPanel, {
      props: { member: MEMBER, challenge: CHALLENGE, landings: [claimed] },
    })
    const heart = panel.get('[data-test="confirm-heart"]')
    expect(heart.attributes('aria-label')).toBe('Confirm Noor landed Boardslide on a box')
    await heart.trigger('click')
    await flushPromises()
    expect(api.sent.at(-1)?.url).toBe('/api/landings/5/confirm/')
    expect(panel.emitted('changed')?.[0]).toEqual([{ ...claimed, confirmed: true }])
  })

  it('lets a joined rider claim a landing after the session, with an optional clip', async () => {
    const api = fakeApi({
      'POST /api/landings/': {
        status: 201,
        body: { ...claimed, id: 6, is_mine: true, rider_display_name: 'Sam' },
      },
    })
    const joined: Challenge = {
      ...CHALLENGE,
      my_entry: { level_group: 'intermediate', trick_name: 'Boardslide on a box', landed: false },
    }
    const panel = mount(CrewLandingPanel, {
      props: { member: MEMBER, challenge: joined, landings: [] },
    })
    await panel.get('input[type="url"]').setValue('https://www.instagram.com/p/xyz')
    await panel.get('[data-test="claim-landing"]').trigger('submit')
    await flushPromises()
    expect(api.sent.at(-1)?.body).toEqual({
      ride_request: 7,
      clip_url: 'https://www.instagram.com/p/xyz',
    })
  })

  it('shows nothing before the session ends or without joining', () => {
    fakeApi({})
    const panel = mount(CrewLandingPanel, {
      props: { member: { ...MEMBER, session_ended: false }, challenge: CHALLENGE, landings: [] },
    })
    expect(panel.find('[data-test="crew-landing"]').exists()).toBe(false)
  })
})

describe('RiderCard badges', () => {
  it('shows trick of the month badges to other riders', () => {
    const card = mount(RiderCard, {
      props: {
        riderId: 9,
        name: 'Noor',
        isDemo: false,
        level: 2,
        styles: ['park'],
        ageBand: '25-34',
        inCrew: true,
        badges: ['Trick of the month · Nov 2026'],
      },
    })
    expect(card.get('[data-test="rider-badge"]').text()).toContain('Trick of the month · Nov 2026')
  })
})
