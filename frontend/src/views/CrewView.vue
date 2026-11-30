<script setup lang="ts">
// Task 11.6: the crew of one check-in, with contact links (Requirement 6.4), and the
// post-session "landed it?" step (Requirements 6.6, 3.4). This is the only page that shows
// another rider's contact link; it comes from CrewMemberSerializer on the server.
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { api, ApiError, errorMessage } from '@/api/client'
import { getCurrentChallenge, listCrewLandings } from '@/api/challenges'
import { getCheckIn, getCrew, sendFeedback } from '@/api/sessions'
import type { Challenge, CheckIn, CrewLanding, CrewMember, TrickGoal } from '@/api/types'
import CrewLandingPanel from '@/components/CrewLandingPanel.vue'
import RiderCard from '@/components/RiderCard.vue'
import SafetyActions from '@/components/SafetyActions.vue'
import { formatDay } from '@/components/dayTimeline'

const route = useRoute()
const id = computed(() => Number(route.params.id))

const status = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const loadError = ref('')
const checkIn = ref<CheckIn | null>(null)
const crew = ref<CrewMember[]>([])
const goals = ref<TrickGoal[]>([])
// Trick of the month (Requirement 11): this month's challenge and landings in crew sessions.
const challenge = ref<Challenge | null>(null)
const landings = ref<CrewLanding[]>([])

// Feedback form state per crew member (ride request id).
const happened = ref<Record<number, boolean | null>>({})
const landed = ref<number[]>([])
const saving = ref<number | null>(null)
const feedbackError = ref('')
const thanks = ref('')

// The challenge trick is left out here: it only counts as landed once the crew confirms it.
const challengeTrick = computed(() =>
  challenge.value?.my_entry && !challenge.value.my_entry.landed
    ? challenge.value.my_entry.trick_name
    : null,
)
const workingOn = computed(() =>
  goals.value.filter((g) => g.status === 'working_on' && g.name !== challengeTrick.value),
)

function landingsFor(member: CrewMember): CrewLanding[] {
  return landings.value.filter((l) => l.ride_request_id === member.ride_request_id)
}

async function loadChallenge(): Promise<void> {
  try {
    const [c, l] = await Promise.all([getCurrentChallenge(), listCrewLandings()])
    challenge.value = c ?? null
    landings.value = l
  } catch {
    // The crew page works without the challenge.
  }
}

async function onLandingChanged(landing: CrewLanding): Promise<void> {
  landings.value = [...landings.value.filter((l) => l.id !== landing.id), landing]
  if (landing.is_mine || landing.confirmed) {
    challenge.value = (await getCurrentChallenge().catch(() => undefined)) ?? challenge.value
  }
}

async function load(): Promise<void> {
  status.value = 'loading'
  try {
    const [c, team] = await Promise.all([getCheckIn(id.value), getCrew(id.value)])
    checkIn.value = c
    crew.value = team
    status.value = 'ready'
    void loadChallenge()
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      status.value = 'missing'
      return
    }
    loadError.value = errorMessage(error)
    status.value = 'error'
    return
  }
  if (crew.value.some((m) => m.session_ended && !m.feedback_given)) {
    goals.value = await api.get<TrickGoal[]>('/trick-goals/').catch(() => [])
  }
}

/** Only links the rider typed as https are made clickable (the server also enforces it). */
function safeLink(link: string): string | null {
  try {
    return new URL(link).protocol === 'https:' ? link : null
  } catch {
    return null
  }
}

async function submitFeedback(member: CrewMember): Promise<void> {
  const answer = happened.value[member.ride_request_id]
  if (answer == null) {
    feedbackError.value = 'Tell us whether the session happened.'
    return
  }
  saving.value = member.ride_request_id
  feedbackError.value = ''
  try {
    await sendFeedback(member.ride_request_id, answer, answer ? landed.value : [])
    member.feedback_given = true
    if (answer && landed.value.length) {
      goals.value = goals.value.map((g) =>
        landed.value.includes(g.id) ? { ...g, status: 'landed' } : g,
      )
    }
    thanks.value = answer && landed.value.length ? 'Nice one! Your landed tricks are saved.' : 'Thanks!'
    landed.value = []
  } catch (error) {
    feedbackError.value = errorMessage(error)
  } finally {
    saving.value = null
  }
}

function onBlocked(member: CrewMember): void {
  crew.value = crew.value.filter((m) => m.id !== member.id)
}

const title = computed(() => {
  const c = checkIn.value
  return c ? `Your crew · ${formatDay(c.date)}, ${c.start_time}–${c.end_time}` : 'Your crew'
})

onMounted(load)
</script>

<template>
  <div class="page">
    <p v-if="status === 'loading'">
      Loading…
    </p>
    <div
      v-else-if="status === 'missing'"
      class="card"
    >
      <h1>Crew not found</h1>
      <RouterLink to="/home">
        Back to your day
      </RouterLink>
    </div>
    <div
      v-else-if="status === 'error'"
      class="alert alert-error"
      role="alert"
    >
      Couldn't load your crew. {{ loadError }}
    </div>

    <template v-else>
      <h1>{{ title }}</h1>
      <p
        v-if="checkIn"
        class="muted"
      >
        {{ checkIn.venue.name }} · Meet at the lift base and say hi.
      </p>
      <div
        v-if="thanks"
        class="alert alert-success"
        role="status"
      >
        {{ thanks }}
      </div>

      <p
        v-if="crew.length === 0"
        class="card muted"
        data-test="no-crew"
      >
        No crew for this session yet.
        <RouterLink :to="`/checkins/${id}`">
          See who rides at the same time
        </RouterLink>
      </p>

      <ul
        v-else
        class="list"
      >
        <li
          v-for="member in crew"
          :key="member.ride_request_id"
          data-test="crew-member"
        >
          <RiderCard
            :rider-id="member.id"
            :name="member.display_name"
            :is-demo="member.is_demo"
            :level="member.level"
            :styles="member.styles"
            :age-band="member.age_band"
            in-crew
            :badges="member.badges"
            :time-label="`Riding ${member.start_time}–${member.end_time}`"
          >
            <p class="contact">
              <template v-if="safeLink(member.contact_link)">
                <a
                  :href="safeLink(member.contact_link)!"
                  target="_blank"
                  rel="noopener noreferrer nofollow"
                  data-test="contact-link"
                >Contact {{ member.display_name }}</a>
                <span class="muted"> (opens their chosen app)</span>
              </template>
              <span
                v-else
                class="muted"
              >{{ member.display_name }} hasn't added a contact link.</span>
            </p>

            <form
              v-if="member.session_ended && !member.feedback_given"
              class="feedback"
              data-test="feedback"
              @submit.prevent="submitFeedback(member)"
            >
              <fieldset>
                <legend>Did you ride with {{ member.display_name }}?</legend>
                <label class="check">
                  <input
                    v-model="happened[member.ride_request_id]"
                    type="radio"
                    :name="`happened-${member.ride_request_id}`"
                    :value="true"
                  >
                  Yes, we rode together
                </label>
                <label class="check">
                  <input
                    v-model="happened[member.ride_request_id]"
                    type="radio"
                    :name="`happened-${member.ride_request_id}`"
                    :value="false"
                  >
                  No, it didn't happen
                </label>
              </fieldset>
              <fieldset v-if="happened[member.ride_request_id] && workingOn.length">
                <legend>Landed it? Tick the tricks you landed.</legend>
                <label
                  v-for="goal in workingOn"
                  :key="goal.id"
                  class="check"
                >
                  <input
                    v-model="landed"
                    type="checkbox"
                    :value="goal.id"
                  >
                  {{ goal.name }}
                </label>
              </fieldset>
              <p
                v-if="feedbackError"
                class="alert alert-error"
                role="alert"
              >
                {{ feedbackError }}
              </p>
              <button
                type="submit"
                class="btn btn-primary"
                :disabled="saving === member.ride_request_id"
              >
                Save
              </button>
            </form>

            <CrewLandingPanel
              :member="member"
              :challenge="challenge"
              :landings="landingsFor(member)"
              @changed="onLandingChanged"
            />

            <template #actions>
              <SafetyActions
                :rider-id="member.id"
                :name="member.display_name"
                @blocked="onBlocked(member)"
              />
            </template>
          </RiderCard>
        </li>
      </ul>
    </template>
  </div>
</template>

<style scoped>
.list {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.contact {
  margin: 0;
  font-weight: 600;
}

.feedback {
  display: grid;
  gap: var(--space-3);
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border-subtle);
}
</style>
