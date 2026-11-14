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

export interface AppNotification {
  id: number
  kind: NotificationKind
  /** IDs and short labels only, never contact links. */
  payload: { checkin_id?: number; venue?: string; ride_request_id?: number }
  created_at: string
  read_at: string | null
}

export interface NotificationList {
  unread_count: number
  results: AppNotification[]
}

// --- Ride requests, crews, safety and account deletion -----------------------------------
// ASSUMED CONTRACT: the backend for tasks 9, 10 and 13 isn't built yet. These shapes follow
// the API table in design.md; check them against the serializers when those tasks land.

export type RideRequestStatus = 'pending' | 'accepted' | 'declined' | 'cancelled'

export interface RiderSummary {
  id: number
  display_name: string
  is_demo: boolean
}

export interface RideRequest {
  id: number
  /** Seen from the logged-in rider: did they send it or receive it? */
  direction: 'incoming' | 'outgoing'
  status: RideRequestStatus
  message: string
  created_at: string
  other_rider: RiderSummary
  /** The logged-in rider's own check-in for this request. */
  checkin: CheckIn
  other_checkin_id: number
  overlap_start: string
  overlap_end: string
}

export interface RideRequestInput {
  sender_checkin: number
  receiver_checkin: number
  message: string
}

/** The only shape besides the rider's own profile that carries a contact link. */
export interface CrewMember {
  rider_id: number
  display_name: string
  is_demo: boolean
  level: Level
  styles: Style[]
  contact_link: string | null
  ride_request_id: number
  /** Whether the logged-in rider already answered "did the session happen?". */
  feedback_given: boolean
}

export interface BlockEntry {
  id: number
  blocked: RiderSummary
  created_at: string
}

export type ReportReason = 'harassment' | 'fake_profile' | 'under_18' | 'unsafe' | 'other'
