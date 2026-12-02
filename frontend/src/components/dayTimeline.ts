// Pure helpers for DayTimeline.vue: the visible hour range, venue-local clock times and
// labels. No DOM or API access, so they are easy to test.
import type { CheckIn, Timeline } from '@/api/types'

/** The timeline runs from 10:00 to 23:00 local venue time (design.md, "DayTimeline"). */
export const FIRST_HOUR = 10
export const LAST_HOUR = 23
export const DAY_START = FIRST_HOUR * 60
export const DAY_END = LAST_HOUR * 60
const SPAN = DAY_END - DAY_START

/** Start hours of the 1-hour blocks shown, 10 to 22. Each one gets a lift light. */
export const HOURS: number[] = Array.from({ length: LAST_HOUR - FIRST_HOUR }, (_, i) => FIRST_HOUR + i)

/** The public timeline stacks one ghost per rider in an hour, up to this many. */
export const MAX_CROWD = 4

/** How many ghosts to draw for an hour with `riders` riders. */
export const crowdSize = (riders: number) => Math.max(0, Math.min(riders, MAX_CROWD))

/** Hour marks on the axis, 10:00 to 23:00. */
export const TICKS: number[] = [...HOURS, LAST_HOUR]

const pad = (n: number) => String(n).padStart(2, '0')

/** Minutes since local midnight as "HH:MM". The next midnight (1440) is shown as "24:00". */
export function formatMinutes(minutes: number): string {
  return `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`
}

export const hourLabel = (hour: number) => formatMinutes(hour * 60)
export const blockLabel = (hour: number) => `${hourLabel(hour)}–${hourLabel(hour + 1)}`

export const ridersLabel = (n: number) => (n === 1 ? '1 rider' : `${n} riders`)

export function matchesLabel(n: number): string {
  if (n === 0) return 'No matches yet'
  return n === 1 ? '1 match' : `${n} matches`
}

const clockFormats = new Map<string, Intl.DateTimeFormat>()

/** The local date ("YYYY-MM-DD") and minutes since local midnight of an instant in a time zone. */
export function localClock(iso: string, timeZone: string): { date: string; minutes: number } {
  let format = clockFormats.get(timeZone)
  if (!format) {
    format = new Intl.DateTimeFormat('en-CA', {
      timeZone,
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23',
    })
    clockFormats.set(timeZone, format)
  }
  const parts = Object.fromEntries(
    format.formatToParts(new Date(iso)).map((part) => [part.type, part.value]),
  )
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    minutes: Number(parts.hour) * 60 + Number(parts.minute),
  }
}

const dayNumber = (date: string) => Date.parse(`${date}T00:00:00Z`) / 86_400_000

/** Minutes of an instant counted from local midnight of `day`, so the next midnight is 1440. */
export function minutesOnDay(iso: string, timeZone: string, day: string): number {
  const { date, minutes } = localClock(iso, timeZone)
  return minutes + (dayNumber(date) - dayNumber(day)) * 1440
}

/** Position of a local time on the 10:00–23:00 track, as a percentage clamped to 0–100. */
export function percentOfDay(minutes: number): number {
  return (Math.min(Math.max(minutes, DAY_START), DAY_END) - DAY_START) / SPAN * 100
}

/** "Friday 20 November", for a "YYYY-MM-DD" date, independent of the browser's time zone. */
export function formatDay(date: string): string {
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  }).format(new Date(`${date}T00:00:00Z`))
}

export interface HourCount {
  hour: number
  riders: number
}

/** Rider counts for 10:00–23:00 from the public timeline. Blocks outside the range are dropped. */
export function visibleHourCounts(timeline: Timeline): HourCount[] {
  const byStart = new Map(timeline.blocks.map((block) => [block.start, block.riders]))
  return HOURS.map((hour) => ({ hour, riders: byStart.get(hourLabel(hour)) ?? 0 }))
}

/** One of the logged-in rider's check-ins on DayTimeline, with what the day view knows about it. */
export interface DayTimelineEntry {
  checkIn: CheckIn
  /** True when the check-in has an accepted ride request, so the rider has a crew. */
  inCrew: boolean
  /** Number of matches from `GET checkins/{id}/matches`, if the page loaded them. */
  matchCount?: number
}

export interface PlacedCheckIn {
  checkIn: CheckIn
  /** Minutes since local midnight of the timeline's day, in the venue's time zone. */
  start: number
  end: number
  timeLabel: string
}

/**
 * A check-in's start and end in its venue's time zone, or null when it is cancelled or
 * doesn't start on `day` (venue-local).
 */
export function placeCheckIn(checkIn: CheckIn, day: string): PlacedCheckIn | null {
  if (checkIn.status !== 'active') return null
  const zone = checkIn.venue.timezone
  if (localClock(checkIn.start_at, zone).date !== day) return null
  const start = minutesOnDay(checkIn.start_at, zone, day)
  const end = minutesOnDay(checkIn.end_at, zone, day)
  return { checkIn, start, end, timeLabel: `${formatMinutes(start)}–${formatMinutes(end)}` }
}

/** True when the local time range [start, end) overlaps the 1-hour block starting at `hour`. */
export const overlapsHour = (start: number, end: number, hour: number) =>
  start < (hour + 1) * 60 && end > hour * 60
