<script setup lang="ts">
// Task 11.5: one check-in with its matches (Requirements 5.4, 5.5, 6.1, 7.5). Each match card
// shows the score reasons and a "Ride together?" button. Before the rider's first request the
// safety tips are shown; the server records them with `safety_tips_accepted: true`.
// The server checks ownership: another rider's check-in comes back as 404.
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

import { ApiError, errorMessage } from '@/api/client'
import { getCheckIn, getCrew, listMatches, listRideRequests, sendRideRequest } from '@/api/sessions'
import type { CheckIn, CrewMember, Match, RideRequest } from '@/api/types'
import RiderCard from '@/components/RiderCard.vue'
import SafetyActions from '@/components/SafetyActions.vue'
import SafetyTipsDialog from '@/components/SafetyTipsDialog.vue'
import { formatDay } from '@/components/dayTimeline'
import { useProfileStore } from '@/stores/profile'

const route = useRoute()
const profiles = useProfileStore()

const id = computed(() => Number(route.params.id))
const status = ref<'loading' | 'ready' | 'missing' | 'error'>('loading')
const loadError = ref('')
const checkIn = ref<CheckIn | null>(null)
const matches = ref<Match[]>([])
const crew = ref<CrewMember[]>([])
const requests = ref<RideRequest[]>([])

// The match the rider is writing a request for, and the one waiting on the safety tips.
const composing = ref<number | null>(null)
const message = ref('')
const sending = ref(false)
const sendError = ref('')
const showTips = ref(false)

async function load(): Promise<void> {
  status.value = 'loading'
  try {
    const [c, m, team, sent] = await Promise.all([
      getCheckIn(id.value),
      listMatches(id.value),
      getCrew(id.value),
      listRideRequests(),
    ])
    checkIn.value = c
    matches.value = m
    crew.value = team
    requests.value = sent.filter((r) => r.my_checkin === id.value)
    status.value = 'ready'
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) {
      status.value = 'missing'
      return
    }
    loadError.value = errorMessage(error)
    status.value = 'error'
  }
  // Needed to know whether the safety tips still have to be shown.
  await profiles.load().catch(() => null)
}

/** The latest request between this check-in and a match, in either direction. */
function requestFor(match: Match): RideRequest | undefined {
  return requests.value.find((r) => r.other_checkin === match.checkin_id)
}

const crewIds = computed(() => new Set(crew.value.map((m) => m.id)))

function stateOf(match: Match): 'crew' | 'pending-out' | 'pending-in' | 'not-this-time' | 'open' {
  if (crewIds.value.has(match.rider_id)) return 'crew'
  const r = requestFor(match)
  if (!r) return 'open'
  if (r.status === 'pending') return r.direction === 'outgoing' ? 'pending-out' : 'pending-in'
  if (r.status === 'not_this_time' || r.status === 'declined') return 'not-this-time'
  return 'open'
}

function startRequest(match: Match): void {
  composing.value = match.checkin_id
  message.value = ''
  sendError.value = ''
}

function submit(): void {
  if (profiles.profile?.safety_tips_seen_at == null) {
    showTips.value = true
    return
  }
  void send(false)
}

async function send(tipsAccepted: boolean): Promise<void> {
  if (composing.value === null) return
  sending.value = true
  sendError.value = ''
  try {
    const created = await sendRideRequest({
      sender_checkin: id.value,
      receiver_checkin: composing.value,
      message: message.value.trim(),
      ...(tipsAccepted ? { safety_tips_accepted: true } : {}),
    })
    requests.value = [created, ...requests.value]
    composing.value = null
    if (tipsAccepted) await profiles.load(true).catch(() => null)
  } catch (error) {
    // The server is the source of truth for the tips: show them if it asks for them.
    if (error instanceof ApiError && /safety tips/i.test(error.message)) {
      showTips.value = true
    } else {
      sendError.value = errorMessage(error)
    }
  } finally {
    sending.value = false
  }
}

function onTipsAccept(): void {
  showTips.value = false
  void send(true)
}

function onBlocked(match: Match): void {
  matches.value = matches.value.filter((m) => m.rider_id !== match.rider_id)
}

const title = computed(() => {
  const c = checkIn.value
  return c ? `${formatDay(c.date)}, ${c.start_time}–${c.end_time}` : ''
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
      <h1>Check-in not found</h1>
      <p>It may have been cancelled, or it isn't yours.</p>
      <RouterLink to="/home">
        Back to your day
      </RouterLink>
    </div>

    <div
      v-else-if="status === 'error'"
      class="alert alert-error"
      role="alert"
    >
      Couldn't load this check-in. {{ loadError }}
      <button
        type="button"
        class="btn btn-secondary"
        @click="load"
      >
        Try again
      </button>
    </div>

    <template v-else-if="checkIn">
      <h1>{{ title }}</h1>
      <p class="muted">
        {{ checkIn.venue.name }} ·
        <RouterLink :to="`/checkins/${checkIn.id}/edit`">
          Edit check-in
        </RouterLink>
      </p>

      <section
        v-if="crew.length"
        class="card crew-note"
        aria-labelledby="crew-heading"
      >
        <h2 id="crew-heading">
          Your crew
        </h2>
        <p>{{ crew.map((m) => m.display_name).join(', ') }} said yes to riding with you.</p>
        <RouterLink
          :to="`/checkins/${checkIn.id}/crew`"
          class="btn btn-primary"
        >
          See your crew and contact links
        </RouterLink>
      </section>

      <section aria-labelledby="matches-heading">
        <h2 id="matches-heading">
          Riders at the same time
        </h2>
        <p
          v-if="matches.length === 0"
          class="card muted"
          data-test="no-matches"
        >
          No matches yet. You'll get an alert when someone checks in at the same time.
        </p>
        <ul
          v-else
          class="matches"
        >
          <li
            v-for="match in matches"
            :key="match.checkin_id"
            data-test="match"
          >
            <RiderCard
              :rider-id="match.rider_id"
              :name="match.display_name"
              :is-demo="match.is_demo"
              :level="match.level"
              :styles="match.styles"
              :age-band="match.age_band"
              :in-crew="stateOf(match) === 'crew'"
              :reasons="match.reasons"
              :badges="match.badges"
              :tricks="match.trick_goals.filter((g) => g.status === 'working_on').map((g) => g.name)"
              :time-label="`Riding together ${match.overlap_start}–${match.overlap_end}`"
            >
              <form
                v-if="composing === match.checkin_id"
                class="compose"
                data-test="compose"
                @submit.prevent="submit"
              >
                <label class="field">
                  <span>Message (optional)</span>
                  <textarea
                    v-model="message"
                    maxlength="200"
                    rows="2"
                    placeholder="Park laps after 19:00?"
                  />
                </label>
                <p
                  v-if="sendError"
                  class="alert alert-error"
                  role="alert"
                >
                  {{ sendError }}
                </p>
                <div class="compose-actions">
                  <button
                    type="submit"
                    class="btn btn-primary"
                    :disabled="sending"
                  >
                    {{ sending ? 'Sending…' : 'Send request' }}
                  </button>
                  <button
                    type="button"
                    class="btn-link"
                    @click="composing = null"
                  >
                    Cancel
                  </button>
                </div>
              </form>

              <template #actions>
                <template v-if="composing !== match.checkin_id">
                  <span
                    v-if="stateOf(match) === 'crew'"
                    class="state"
                  >In your crew</span>
                  <span
                    v-else-if="stateOf(match) === 'pending-out'"
                    class="state"
                  >Request sent</span>
                  <RouterLink
                    v-else-if="stateOf(match) === 'pending-in'"
                    to="/requests"
                    class="btn btn-primary"
                  >
                    Answer their request
                  </RouterLink>
                  <span
                    v-else-if="stateOf(match) === 'not-this-time'"
                    class="state muted"
                  >Not this time</span>
                  <button
                    v-else
                    type="button"
                    class="btn btn-primary"
                    data-test="ride-together"
                    @click="startRequest(match)"
                  >
                    Ride together?
                  </button>
                </template>
                <SafetyActions
                  :rider-id="match.rider_id"
                  :name="match.display_name"
                  @blocked="onBlocked(match)"
                />
              </template>
            </RiderCard>
          </li>
        </ul>
      </section>
    </template>

    <SafetyTipsDialog
      v-if="showTips"
      @accept="onTipsAccept"
      @cancel="showTips = false"
    />
  </div>
</template>

<style scoped>
h1 {
  margin-bottom: var(--space-1);
}

.crew-note {
  margin: var(--space-4) 0;
}

.matches {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.compose {
  display: grid;
  gap: var(--space-2);
}

.compose textarea {
  font: inherit;
  padding: var(--space-2);
  border: 1px solid var(--color-border);
  border-radius: 8px;
}

.compose-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.state {
  font-weight: 600;
}
</style>
