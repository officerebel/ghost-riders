<script setup lang="ts">
// The rider's day view (design.md, "Day view (home)"): upcoming check-ins on a day timeline
// per date, with crew state and match counts. The check-ins come first; match counts and
// crews load per check-in afterwards, so one slow or failing call doesn't hide the day.
import { computed, onMounted, ref } from 'vue'

import { errorMessage } from '@/api/client'
import { getCrew, listCheckIns, listMatches } from '@/api/sessions'
import type { CheckIn } from '@/api/types'
import ChallengeBanner from '@/components/ChallengeBanner.vue'
import DayTimeline from '@/components/DayTimeline.vue'
import GhostLogo from '@/components/GhostLogo.vue'
import { type DayTimelineEntry, formatDay } from '@/components/dayTimeline'
import { useAuthStore } from '@/stores/auth'
import { useFlashStore } from '@/stores/flash'

import { addDays, venueToday } from './checkInForm'

interface Details {
  matchCount?: number
  inCrew: boolean
}

const auth = useAuthStore()
const flash = useFlashStore()

const status = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const checkIns = ref<CheckIn[]>([])
const details = ref<Record<number, Details>>({})
const notice = ref(flash.take())

async function loadDetails(checkIn: CheckIn): Promise<void> {
  const [matches, crew] = await Promise.allSettled([
    listMatches(checkIn.id),
    getCrew(checkIn.id),
  ])
  details.value[checkIn.id] = {
    matchCount: matches.status === 'fulfilled' ? matches.value.length : undefined,
    inCrew: crew.status === 'fulfilled' && crew.value.length > 0,
  }
}

async function load(): Promise<void> {
  status.value = 'loading'
  try {
    // Upcoming active check-ins only; the server drops cancelled and ended ones.
    checkIns.value = (await listCheckIns()).filter((c) => c.status === 'active')
    status.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    status.value = 'error'
    return
  }
  await Promise.all(checkIns.value.map(loadDetails))
}

/** One timeline per venue-local date that has check-ins, earliest first. */
const days = computed(() => {
  const byDate = new Map<string, DayTimelineEntry[]>()
  const sorted = [...checkIns.value].sort((a, b) => a.start_at.localeCompare(b.start_at))
  for (const checkIn of sorted) {
    const entry: DayTimelineEntry = {
      checkIn,
      inCrew: details.value[checkIn.id]?.inCrew ?? false,
      matchCount: details.value[checkIn.id]?.matchCount,
    }
    byDate.set(checkIn.date, [...(byDate.get(checkIn.date) ?? []), entry])
  }
  return [...byDate.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([date, entries]) => ({ date, entries, heading: dayHeading(date, entries) }))
})

function dayHeading(date: string, entries: DayTimelineEntry[]): string {
  const today = venueToday(entries[0]?.checkIn.venue.timezone ?? 'Europe/Amsterdam')
  if (date === today) return 'Today'
  if (date === addDays(today, 1)) return 'Tomorrow'
  return formatDay(date)
}

const timeLabel = (c: CheckIn) => `${c.start_time}–${c.end_time} at ${c.venue.name}`

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="head">
      <h1>Hey {{ auth.me?.display_name }}</h1>
      <RouterLink
        v-if="status === 'ready' && checkIns.length"
        to="/checkins/new"
        class="btn btn-primary"
      >
        Check in
      </RouterLink>
    </div>

    <div
      v-if="notice"
      class="alert alert-success"
      role="status"
    >
      {{ notice }}
    </div>
    <ChallengeBanner class="home-challenge" />

    <p
      v-if="status === 'loading'"
      class="card muted"
      aria-busy="true"
    >
      Loading your check-ins…
    </p>

    <div
      v-else-if="status === 'error'"
      class="alert alert-error load-error"
      role="alert"
    >
      <p>Couldn't load your check-ins. {{ loadError }}</p>
      <button
        type="button"
        class="btn btn-secondary"
        @click="load"
      >
        Try again
      </button>
    </div>

    <div
      v-else-if="checkIns.length === 0"
      class="card empty"
    >
      <GhostLogo class="empty-ghost" />
      <h2>No check-ins yet</h2>
      <p>
        Riding soon? Check in with your venue and times, and see who else is on the slope
        when you are.
      </p>
      <RouterLink
        to="/checkins/new"
        class="btn btn-primary"
      >
        Check in
      </RouterLink>
    </div>

    <template v-else>
      <p class="muted">
        Your upcoming sessions. A faded ghost is still looking for a crew; a solid one has
        found it.
      </p>
      <section
        v-for="day in days"
        :key="day.date"
        class="card day"
        :data-date="day.date"
        :aria-labelledby="`day-${day.date}`"
      >
        <h2 :id="`day-${day.date}`">
          {{ day.heading }}
          <span
            v-if="day.heading !== formatDay(day.date)"
            class="muted day-date"
          >{{ formatDay(day.date) }}</span>
        </h2>
        <DayTimeline
          variant="rider"
          :date="day.date"
          :rider="auth.me"
          :entries="day.entries"
        >
          <template #actions="{ checkIn }">
            <RouterLink :to="`/checkins/${checkIn.id}`">
              Matches<span class="sr-only">, {{ timeLabel(checkIn) }}</span>
            </RouterLink>
            <RouterLink :to="`/checkins/${checkIn.id}/edit`">
              Edit<span class="sr-only">, {{ timeLabel(checkIn) }}</span>
            </RouterLink>
          </template>
        </DayTimeline>
      </section>
    </template>
  </div>
</template>

<style scoped>
.home-challenge {
  margin-bottom: var(--space-5);
}

.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.head h1 {
  margin: 0;
}

.load-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.load-error p {
  margin: 0;
}

.empty {
  text-align: center;
}

.empty-ghost {
  width: 4rem;
  height: 4rem;
  opacity: 0.4;
}

/* Tighter padding at 360 px so the 13 hour columns keep their room. */
.day {
  padding: var(--space-4) var(--space-3);
}

.day + .day {
  margin-top: var(--space-4);
}

@media (min-width: 30rem) {
  .day {
    padding: var(--space-5);
  }
}

.day-date {
  display: block;
  font-family: var(--font-body);
  font-size: var(--text-base);
  font-weight: 400;
}

.day :deep(.day-timeline__actions a) {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap-size);
  padding: 0 var(--space-1);
}

@media (prefers-reduced-motion: no-preference) {
  .empty-ghost {
    animation: float 4s ease-in-out infinite;
  }
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-6px);
  }
}
</style>
