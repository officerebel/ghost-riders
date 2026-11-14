import { describe, expect, it } from 'vitest'

import { addDays, toMinutes, validateCheckIn, venueToday } from './checkInForm'

const TODAY = '2026-11-20'
const valid = { venue: 'snowworld-zoetermeer', date: TODAY, start_time: '14:00', end_time: '14:30' }

describe('checkInForm helpers', () => {
  it("uses the venue's date, not the browser's", () => {
    // 23:30 UTC is already the next day in Amsterdam.
    const lateEvening = new Date('2026-11-20T23:30:00Z')
    expect(venueToday('Europe/Amsterdam', lateEvening)).toBe('2026-11-21')
    expect(venueToday('UTC', lateEvening)).toBe('2026-11-20')
  })

  it('adds days across month ends', () => {
    expect(addDays(TODAY, 14)).toBe('2026-12-04')
    expect(addDays('2026-12-31', 1)).toBe('2027-01-01')
  })

  it('reads HH:MM times and rejects anything else', () => {
    expect(toMinutes('14:30')).toBe(870)
    expect(toMinutes('')).toBeNull()
    expect(toMinutes('24:00')).toBeNull()
  })

  it('accepts exactly 30 minutes, today and 14 days ahead', () => {
    expect(validateCheckIn(valid, TODAY)).toEqual({})
    expect(validateCheckIn({ ...valid, date: '2026-12-04' }, TODAY)).toEqual({})
  })

  it('rejects missing fields, the wrong dates and short sessions', () => {
    expect(validateCheckIn({ venue: '', date: '', start_time: '', end_time: '' }, TODAY)).toEqual({
      venue: ['Pick a venue.'],
      date: ['Pick a date.'],
      start_time: ['Pick a start time.'],
      end_time: ['Pick an end time.'],
    })
    expect(validateCheckIn({ ...valid, date: '2026-11-19' }, TODAY).date).toEqual([
      'Pick today or a day in the next two weeks.',
    ])
    expect(validateCheckIn({ ...valid, date: '2026-12-05' }, TODAY).date).toEqual([
      'You can check in up to 14 days ahead.',
    ])
    expect(validateCheckIn({ ...valid, end_time: '14:29' }, TODAY).end_time).toEqual([
      'End time must be at least 30 minutes after the start time.',
    ])
  })
})
