import type { AgeBand, Level, ReportReason, Style } from './types'

export interface Choice<T> {
  value: T
  label: string
  hint?: string
}

export const LEVELS: Choice<Level>[] = [
  { value: 1, label: 'Beginner', hint: 'Linking turns, first park laps' },
  { value: 2, label: 'Intermediate', hint: 'Small kickers and boxes' },
  { value: 3, label: 'Advanced', hint: 'Spins, rails, full park lines' },
  { value: 4, label: 'Expert', hint: 'Big features, technical tricks' },
]

export const STYLES: Choice<Style>[] = [
  { value: 'park', label: 'Park' },
  { value: 'rails', label: 'Rails and boxes' },
  { value: 'kickers', label: 'Kickers' },
  { value: 'carving', label: 'Carving' },
  { value: 'butters', label: 'Butters and flatground' },
]

export const AGE_BANDS: Choice<AgeBand>[] = [
  { value: '18-24', label: '18–24' },
  { value: '25-34', label: '25–34' },
  { value: '35-44', label: '35–44' },
  { value: '45+', label: '45+' },
]

export function styleLabel(style: Style): string {
  return STYLES.find((choice) => choice.value === style)?.label ?? style
}

export function levelLabel(level: Level | null): string {
  return LEVELS.find((choice) => choice.value === level)?.label ?? ''
}

export const REPORT_REASONS: Choice<ReportReason>[] = [
  { value: 'harassment', label: 'Harassment' },
  { value: 'fake_profile', label: 'Fake profile' },
  { value: 'under_18', label: 'Under 18' },
  { value: 'unsafe', label: 'Unsafe behaviour' },
  { value: 'other', label: 'Something else' },
]
