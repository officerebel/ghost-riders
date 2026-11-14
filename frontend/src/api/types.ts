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
