// Pure helpers for CheckInView.vue: the date window and the quick checks run before the form
// is sent. The server makes the final call (Requirements 4.2–4.4); these only give faster
// feedback and use the same wording as its errors.
import type { CheckInInput } from '@/api/types'
import { localClock } from '@/components/dayTimeline'

/** Requirement 4.2: today up to 14 days ahead. */
export const MAX_DAYS_AHEAD = 14
/** Requirement 4.3: a check-in lasts at least 30 minutes. */
export const MIN_MINUTES = 30

export type CheckInField = keyof CheckInInput
export type CheckInErrors = Partial<Record<CheckInField, string[]>>

/** Today's date ("YYYY-MM-DD") at a venue, in the venue's time zone. */
export function venueToday(timeZone: string, now: Date = new Date()): string {
  return localClock(now.toISOString(), timeZone).date
}

/** A "YYYY-MM-DD" date plus a number of days, independent of the browser's time zone. */
export function addDays(date: string, days: number): string {
  const day = new Date(`${date}T00:00:00Z`)
  day.setUTCDate(day.getUTCDate() + days)
  return day.toISOString().slice(0, 10)
}

/** "HH:MM" as minutes since midnight, or null when it isn't a valid time. */
export function toMinutes(value: string): number | null {
  const match = /^(\d{2}):(\d{2})$/.exec(value)
  if (!match) return null
  const hours = Number(match[1])
  const minutes = Number(match[2])
  if (hours > 23 || minutes > 59) return null
  return hours * 60 + minutes
}

/**
 * Errors the rider can fix before sending, keyed by API field name. `today` is the venue's
 * local date. An empty object means the form may be sent.
 */
export function validateCheckIn(input: CheckInInput, today: string): CheckInErrors {
  const errors: CheckInErrors = {}
  if (!input.venue) errors.venue = ['Pick a venue.']

  if (!input.date) {
    errors.date = ['Pick a date.']
  } else if (input.date < today) {
    errors.date = ['Pick today or a day in the next two weeks.']
  } else if (input.date > addDays(today, MAX_DAYS_AHEAD)) {
    errors.date = [`You can check in up to ${MAX_DAYS_AHEAD} days ahead.`]
  }

  const start = toMinutes(input.start_time)
  const end = toMinutes(input.end_time)
  if (start === null) errors.start_time = ['Pick a start time.']
  if (end === null) errors.end_time = ['Pick an end time.']
  if (start !== null && end !== null && end < start + MIN_MINUTES) {
    errors.end_time = ['End time must be at least 30 minutes after the start time.']
  }
  return errors
}
