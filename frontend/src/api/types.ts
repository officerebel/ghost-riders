// Shapes returned by the Django API. Keep in sync with the serializers in backend/.

export interface Me {
  id: number
  email: string
  display_name: string
  is_staff: boolean
}

export type Level = 1 | 2 | 3 | 4
export type Style = 'park' | 'rails' | 'kickers' | 'carving' | 'butters'
export type AgeBand = '18-24' | '25-34' | '35-44' | '45+'

export interface Profile {
  home_venue: string | null
  level: Level | null
  styles: Style[]
  age_band: AgeBand | ''
  bio: string
  /** Only ever the rider's own link. */
  contact_link: string
  is_complete: boolean
  safety_tips_seen_at: string | null
}

export type ProfileUpdate = Partial<
  Pick<Profile, 'home_venue' | 'level' | 'styles' | 'age_band' | 'bio' | 'contact_link'>
>

export interface Venue {
  slug: string
  name: string
  city: string
  country: string
  timezone: string
}

export interface Trick {
  id: number
  name: string
  style: Style
}

export type TrickGoalStatus = 'working_on' | 'landed'

export interface TrickGoal {
  id: number
  trick: number | null
  trick_detail: Trick | null
  custom_name: string | null
  name: string
  status: TrickGoalStatus
  landed_at: string | null
  created_at: string
}

export interface SignupData {
  email: string
  password: string
  display_name: string
  adult_confirmed: boolean
  terms_accepted: boolean
}

// --- Check-ins and the public timeline (task 7, on main) ---------------------------------

export type CheckInStatus = 'active' | 'cancelled'

export interface CheckIn {
  id: number
  venue: Venue
  /** Local date and times in the venue's time zone. `end_time` can be "24:00". */
  date: string
  start_time: string
  end_time: string
  start_at: string
  end_at: string
  status: CheckInStatus
}

export interface CheckInInput {
  venue: string
  date: string
  start_time: string
  end_time: string
}

export interface TimelineBlock {
  start: string
  end: string
  riders: number
}

export interface Timeline {
  venue: string
  date: string
  total_riders: number
  blocks: TimelineBlock[]
}

// --- Matches and notifications (task 8, `GET checkins/{id}/matches`, `GET notifications`) --

export interface MatchTrickGoal {
  name: string
  status: TrickGoalStatus
}

/** Another rider on a match card. Never contains a contact link. */
export interface Match {
  checkin_id: number
  /** Trick of the month badges, e.g. "Trick of the month · Nov 2026". */
  badges: string[]
  rider_id: number
  display_name: string
  is_demo: boolean
  level: Level
  styles: Style[]
  age_band: AgeBand
  trick_goals: MatchTrickGoal[]
  overlap_start: string
  overlap_end: string
  score: number
  reasons: string[]
}

export type NotificationKind =
  | 'new_match'
  | 'ride_request'
  | 'request_accepted'
  | 'checkin_cancelled'
  | 'session_feedback'
  | 'landing_claimed'
  | 'landing_confirmed'

export interface AppNotification {
  id: number
  kind: NotificationKind
  /** IDs and short labels only, never contact links. */
  payload: { checkin_id?: number; venue?: string; ride_request_id?: number; landing_id?: number }
  created_at: string
  read_at: string | null
}

export interface NotificationList {
  unread_count: number
  results: AppNotification[]
}

// --- Ride requests and crews (task 9). Matches `sessions_app/serializers.py`. ------------

/** "not_this_time" is what the sender sees for a declined request (Requirement 6.3). */
export type RideRequestStatus = 'pending' | 'accepted' | 'declined' | 'not_this_time' | 'cancelled'

/** Another rider's public facts. Never an email address or contact link. */
export interface RiderSummary {
  id: number
  display_name: string
  is_demo: boolean
  level: Level | null
  styles: Style[]
  age_band: AgeBand | ''
}

export interface RideRequest {
  id: number
  /** Seen from the logged-in rider: did they send it or receive it? */
  direction: 'incoming' | 'outgoing'
  status: RideRequestStatus
  message: string
  /** The logged-in rider's own check-in id, and the other rider's. */
  my_checkin: number
  other_checkin: number
  other_rider: RiderSummary
  venue: string
  date: string
  overlap_start: string
  overlap_end: string
  created_at: string
  responded_at: string | null
}

export interface RideRequestInput {
  sender_checkin: number
  receiver_checkin: number
  message?: string
  /** Required on the rider's first request: they saw the safety tips (Requirement 7.5). */
  safety_tips_accepted?: boolean
}

/** The only shape besides the rider's own profile that carries a contact link. */
export interface CrewMember extends RiderSummary {
  /** Trick of the month badges, e.g. "Trick of the month · Nov 2026". */
  badges: string[]
  contact_link: string
  checkin_id: number
  ride_request_id: number
  start_time: string
  end_time: string
  /** The shared time is over, so the "landed it?" step can be shown. */
  session_ended: boolean
  /** The logged-in rider already answered "did the session happen?". */
  feedback_given: boolean
}

export type ReportReason = 'harassment' | 'fake_profile' | 'under_18' | 'unsafe' | 'other'

// Trick of the month (Requirement 11, phase A).
export type LevelGroup = 'beginner' | 'intermediate' | 'advanced'

export interface ChallengeTrick {
  level_group: LevelGroup
  level_label: string
  trick_id: number
  trick_name: string
}

export interface Challenge {
  id: number
  /** First day of the month, e.g. "2026-12-01". */
  month: string
  description: string
  prize_text: string
  safety_note: string
  tricks: ChallengeTrick[]
  joined_count: number
  landed_count: number
  my_entry: { level_group: LevelGroup; trick_name: string; landed: boolean } | null
}

/** A landing in one of your crew sessions: your own claim, or one you can confirm. */
export interface CrewLanding {
  id: number
  ride_request_id: number
  is_mine: boolean
  rider_display_name: string
  trick_name: string
  clip_url: string
  confirmed: boolean
}

export interface PublicLanding {
  display_name: string
  is_demo: boolean
  trick_name: string
  level_group: LevelGroup
  clip_url: string
  confirmed_at: string | null
}

export interface ChallengeBadge {
  month: string
  label: string
}
