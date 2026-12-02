import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import type { CheckIn, Timeline, Venue } from '@/api/types'
import DayTimeline from './DayTimeline.vue'
import source from './DayTimeline.vue?raw'
import {
  type DayTimelineEntry,
  formatMinutes,
  localClock,
  minutesOnDay,
  percentOfDay,
} from './dayTimeline'

const DAY = '2026-11-20' // a Friday, CET (UTC+1) in Amsterdam

const zoetermeer: Venue = {
  slug: 'snowworld-zoetermeer',
  name: 'SnowWorld Zoetermeer',
  city: 'Zoetermeer',
  country: 'NL',
  timezone: 'Europe/Amsterdam',
}

/** What `GET venues/{slug}/timeline?date=` returns: 08:00–24:00 blocks with counts only. */
function timelineFixture(): Timeline {
  const riders: Record<number, number> = { 9: 5, 14: 4, 15: 1, 23: 2 }
  return {
    venue: zoetermeer.slug,
    date: DAY,
    total_riders: 6,
    blocks: Array.from({ length: 16 }, (_, i) => {
      const hour = 8 + i
      const pad = (n: number) => String(n).padStart(2, '0')
      return { start: `${pad(hour)}:00`, end: `${pad(hour + 1)}:00`, riders: riders[hour] ?? 0 }
    }),
  }
}

let nextId = 1
function checkIn(startAt: string, endAt: string, extra: Partial<CheckIn> = {}): CheckIn {
  return {
    id: nextId++,
    venue: zoetermeer,
    date: DAY,
    start_time: '',
    end_time: '',
    start_at: startAt,
    end_at: endAt,
    status: 'active',
    ...extra,
  }
}

const rider = { id: 7, display_name: 'Secret Sam' }

function mountPublic(extra: Record<string, unknown> = {}) {
  return mount(DayTimeline, {
    props: {
      variant: 'public',
      date: DAY,
      timeline: timelineFixture(),
      venueName: zoetermeer.name,
      ...extra,
    },
  })
}

function mountRider(entries: DayTimelineEntry[]) {
  return mount(DayTimeline, { props: { variant: 'rider', date: DAY, rider, entries } })
}

function cssVar(style: string | undefined, name: string): number {
  const match = style?.match(new RegExp(`${name}:\\s*([\\d.]+)%`))
  if (!match?.[1]) throw new Error(`${name} not found in ${style}`)
  return Number(match[1])
}

describe('DayTimeline hour range', () => {
  it('has a lift light for each hour from 10:00 to 23:00', () => {
    const wrapper = mountPublic()
    const hours = wrapper.findAll('.day-timeline__hour')
    expect(hours.map((h) => h.attributes('data-hour'))).toEqual(
      ['10', '11', '12', '13', '14', '15', '16', '17', '18', '19', '20', '21', '22'],
    )
    expect(wrapper.findAll('.day-timeline__light')).toHaveLength(13)
    expect(hours[0]?.text()).toContain('10:00–11:00')
    expect(hours[12]?.text()).toContain('22:00–23:00')
  })

  it('labels the axis 10:00 to 23:00', () => {
    const ticks = mountPublic().findAll('.day-timeline__tick').map((t) => t.text())
    expect(ticks[0]).toBe('10:00')
    expect(ticks.at(-1)).toBe('23:00')
    expect(ticks).toHaveLength(14)
  })
})

describe('DayTimeline public version', () => {
  it('shows rider counts per hour, with a text label for each hour', () => {
    const wrapper = mountPublic()
    const hour = (h: number) => wrapper.get(`[data-hour="${h}"]`)
    expect(hour(14).classes()).toContain('is-lit')
    expect(hour(14).get('.sr-only').text()).toBe('14:00–15:00: 4 riders')
    expect(hour(14).get('.day-timeline__count').text()).toBe('4')
    expect(hour(15).get('.sr-only').text()).toBe('15:00–16:00: 1 rider')
    expect(hour(10).classes()).not.toContain('is-lit')
    expect(hour(10).get('.sr-only').text()).toBe('10:00–11:00: 0 riders')
    expect(hour(10).find('.day-timeline__crowd').exists()).toBe(false)
    expect(hour(14).find('.day-timeline__crowd').exists()).toBe(true)
    // One ghost per rider, so the 4 riders at 14:00 are four ghosts.
    expect(hour(14).findAll('.day-timeline__crowd')).toHaveLength(4)
  })

  it('drops blocks outside 10:00–23:00', () => {
    const wrapper = mountPublic()
    expect(wrapper.find('[data-hour="9"]').exists()).toBe(false)
    expect(wrapper.find('[data-hour="23"]').exists()).toBe(false)
  })

  it('summarises the day and names the venue and date', () => {
    const wrapper = mountPublic()
    expect(wrapper.get('.day-timeline__summary').text()).toBe(
      '6 riders checked in. Busiest: 14:00–15:00 (4 riders).',
    )
    expect(wrapper.get('section').attributes('aria-label')).toBe(
      'SnowWorld Zoetermeer, Friday 20 November',
    )
  })

  it('says so when nobody has checked in', () => {
    const empty = { ...timelineFixture(), total_riders: 0 }
    empty.blocks = empty.blocks.map((block) => ({ ...block, riders: 0 }))
    const wrapper = mountPublic({ timeline: empty })
    expect(wrapper.get('.day-timeline__summary').text()).toBe('No riders checked in yet.')
    expect(wrapper.findAll('.is-lit')).toHaveLength(0)
  })

  it('never shows names, avatars or check-ins, even if they are passed in', () => {
    const wrapper = mountPublic({
      rider,
      entries: [
        { checkIn: checkIn('2026-11-20T13:00:00Z', '2026-11-20T15:00:00Z'), inCrew: true, matchCount: 2 },
      ],
    })
    const html = wrapper.html()
    expect(html).not.toContain('Secret Sam')
    expect(html).not.toMatch(/contact/i)
    expect(wrapper.find('[role="img"]').exists()).toBe(false)
    expect(wrapper.find('[data-checkin-id]').exists()).toBe(false)
    expect(wrapper.find('.ghost-avatar').exists()).toBe(false)
  })
})

describe('DayTimeline logged-in version', () => {
  it('places the ghost at the check-in time in the venue time zone', () => {
    // 13:00–15:00 UTC is 14:00–16:00 in Amsterdam.
    const entry = checkIn('2026-11-20T13:00:00Z', '2026-11-20T15:00:00Z')
    const wrapper = mountRider([{ checkIn: entry, inCrew: false, matchCount: 3 }])
    const lane = wrapper.get(`.day-timeline__lane[data-checkin-id="${entry.id}"]`)
    expect(cssVar(lane.attributes('style'), '--x')).toBeCloseTo((240 / 780) * 100, 5)
    expect(cssVar(lane.attributes('style'), '--w')).toBeCloseTo((120 / 780) * 100, 5)
    expect(lane.find('.ghost-avatar').exists()).toBe(true)
    expect(wrapper.get('.day-timeline__entry').text()).toContain('14:00–16:00')
    expect(wrapper.get('[data-hour="14"]').classes()).toContain('is-lit')
    expect(wrapper.get('[data-hour="15"]').classes()).toContain('is-lit')
    expect(wrapper.get('[data-hour="13"]').classes()).not.toContain('is-lit')
    expect(wrapper.get('[data-hour="16"]').classes()).not.toContain('is-lit')
  })

  it('follows the venue time zone, not a fixed one', () => {
    const london: Venue = { ...zoetermeer, name: 'Test Slope', timezone: 'Europe/London' }
    const entry = checkIn('2026-11-20T13:00:00Z', '2026-11-20T14:30:00Z', { venue: london })
    const wrapper = mountRider([{ checkIn: entry, inCrew: false }])
    expect(wrapper.get('.day-timeline__entry').text()).toContain('13:00–14:30')
  })

  it('shows crew state and match counts as text and as solid or faded ghosts', () => {
    const solo = checkIn('2026-11-20T10:00:00Z', '2026-11-20T11:00:00Z')
    const crew = checkIn('2026-11-20T17:00:00Z', '2026-11-20T19:00:00Z')
    const wrapper = mountRider([
      { checkIn: crew, inCrew: true, matchCount: 2 },
      { checkIn: solo, inCrew: false, matchCount: 0 },
    ])
    const items = wrapper.findAll('.day-timeline__entry')
    // Sorted by start time.
    expect(items[0]?.text()).toContain('11:00–12:00')
    expect(items[0]?.text()).toContain('SnowWorld Zoetermeer')
    expect(items[0]?.text()).toContain('Looking for a crew · No matches yet')
    expect(items[0]?.get('svg').attributes('data-state')).toBe('ghost')
    expect(items[1]?.text()).toContain('18:00–20:00')
    expect(items[1]?.text()).toContain('In a crew · 2 matches')
    expect(items[1]?.get('svg').attributes('data-state')).toBe('crew')
    expect(items[1]?.get('svg').attributes('aria-label')).toBe('Secret Sam, in a crew')
    expect(wrapper.get('.day-timeline__summary').text()).toBe('2 check-ins on this day.')
  })

  it('hides the visual track from screen readers, since the list says the same', () => {
    const entry = checkIn('2026-11-20T13:00:00Z', '2026-11-20T15:00:00Z')
    const wrapper = mountRider([{ checkIn: entry, inCrew: false }])
    expect(wrapper.get('.day-timeline__hours').attributes('aria-hidden')).toBe('true')
    expect(wrapper.get('.day-timeline__lanes').attributes('aria-hidden')).toBe('true')
    expect(wrapper.find('.day-timeline__count').exists()).toBe(false)
  })

  it('skips cancelled check-ins and other days', () => {
    const wrapper = mountRider([
      { checkIn: checkIn('2026-11-20T13:00:00Z', '2026-11-20T15:00:00Z', { status: 'cancelled' }), inCrew: false },
      { checkIn: checkIn('2026-11-21T13:00:00Z', '2026-11-21T15:00:00Z'), inCrew: false },
    ])
    expect(wrapper.find('.day-timeline__entry').exists()).toBe(false)
    expect(wrapper.find('.day-timeline__lane').exists()).toBe(false)
    expect(wrapper.get('.day-timeline__summary').text()).toBe('No check-ins on this day yet.')
  })

  it('lists a session that runs to midnight and clamps its bar at 23:00', () => {
    // 21:00–23:00 UTC is 22:00–24:00 in Amsterdam.
    const entry = checkIn('2026-11-20T21:00:00Z', '2026-11-20T23:00:00Z')
    const wrapper = mountRider([{ checkIn: entry, inCrew: false }])
    expect(wrapper.get('.day-timeline__entry').text()).toContain('22:00–24:00')
    const style = wrapper.get('.day-timeline__lane').attributes('style')
    expect(cssVar(style, '--x') + cssVar(style, '--w')).toBeCloseTo(100, 5)
  })

  it('lists a session outside 10:00–23:00 without drawing it on the track', () => {
    // 07:00–08:30 UTC is 08:00–09:30 in Amsterdam.
    const entry = checkIn('2026-11-20T07:00:00Z', '2026-11-20T08:30:00Z')
    const wrapper = mountRider([{ checkIn: entry, inCrew: false }])
    expect(wrapper.get('.day-timeline__entry').text()).toContain('08:00–09:30')
    expect(wrapper.find('.day-timeline__lane').exists()).toBe(false)
  })
})

describe('DayTimeline motion', () => {
  it('only animates inside prefers-reduced-motion: no-preference blocks', () => {
    let style = source.slice(source.indexOf('<style'))
    const marker = '@media (prefers-reduced-motion: no-preference)'
    let inside = ''
    for (let start = style.indexOf(marker); start !== -1; start = style.indexOf(marker)) {
      // Cut out the media block by matching braces.
      let depth = 0
      let end = style.indexOf('{', start)
      for (; end < style.length; end++) {
        if (style[end] === '{') depth++
        if (style[end] === '}' && --depth === 0) break
      }
      inside += style.slice(start, end + 1)
      style = style.slice(0, start) + style.slice(end + 1)
    }
    expect(inside).toMatch(/animation:/)
    expect(style).not.toMatch(/animation(-name|-delay)?:|transition:/)
  })
})

describe('dayTimeline helpers', () => {
  it('formats the next midnight as 24:00', () => {
    expect(formatMinutes(0)).toBe('00:00')
    expect(formatMinutes(14 * 60 + 30)).toBe('14:30')
    expect(formatMinutes(1440)).toBe('24:00')
  })

  it('reads local clock times in the venue zone, including summer time', () => {
    expect(localClock('2026-07-01T12:00:00Z', 'Europe/Amsterdam')).toEqual({
      date: '2026-07-01',
      minutes: 14 * 60,
    })
    expect(localClock('2026-11-20T23:30:00Z', 'Europe/Amsterdam')).toEqual({
      date: '2026-11-21',
      minutes: 30,
    })
    expect(minutesOnDay('2026-11-20T23:00:00Z', 'Europe/Amsterdam', '2026-11-20')).toBe(1440)
  })

  it('clamps positions to the 10:00–23:00 track', () => {
    expect(percentOfDay(8 * 60)).toBe(0)
    expect(percentOfDay(10 * 60)).toBe(0)
    expect(percentOfDay(23 * 60)).toBe(100)
    expect(percentOfDay(24 * 60)).toBe(100)
  })
})

describe('crowdSize', () => {
  it('draws one ghost per rider, up to four', async () => {
    const { crowdSize, MAX_CROWD } = await import('./dayTimeline')
    expect([0, 1, 3, 4, 8, 40].map(crowdSize)).toEqual([0, 1, 3, 4, 4, 4])
    expect(MAX_CROWD).toBe(4)
  })
})
