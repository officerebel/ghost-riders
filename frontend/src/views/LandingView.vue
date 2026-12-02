<script setup lang="ts">
// Public landing page (Requirements 4.7 and 9.2): the pitch, sign-up and log-in links, and
// today's rider counts per venue. Every venue loads on its own, so one failing timeline only
// shows an error in its own card. Counts only: nothing here identifies a rider.
import { computed, onMounted, ref } from 'vue'

import { errorMessage } from '@/api/client'
import { getTimeline } from '@/api/sessions'
import type { Timeline, Venue } from '@/api/types'
import ChallengeBanner from '@/components/ChallengeBanner.vue'
import DayTimeline from '@/components/DayTimeline.vue'
import GhostLogo from '@/components/GhostLogo.vue'
import { useAuthStore } from '@/stores/auth'
import { useCatalogStore } from '@/stores/catalog'

type DayState =
  | { status: 'loading' }
  | { status: 'ready'; timeline: Timeline }
  | { status: 'error' }

const auth = useAuthStore()
const catalog = useCatalogStore()

const venuesStatus = ref<'loading' | 'ready' | 'error'>('loading')
const venuesError = ref('')
const venues = ref<Venue[]>([])
const days = ref<Record<string, DayState>>({})

// Only the latest request per venue may update its card, so a slow retry can't be overwritten.
const latest = new Map<string, number>()
let requestCount = 0

async function loadDay(venue: Venue): Promise<void> {
  const request = ++requestCount
  latest.set(venue.slug, request)
  days.value[venue.slug] = { status: 'loading' }
  let state: DayState
  try {
    // No date: the server picks today in the venue's own time zone.
    state = { status: 'ready', timeline: await getTimeline(venue.slug) }
  } catch {
    state = { status: 'error' }
  }
  if (latest.get(venue.slug) === request) days.value[venue.slug] = state
}

async function loadVenues(): Promise<void> {
  venuesStatus.value = 'loading'
  try {
    venues.value = await catalog.loadVenues()
    venuesStatus.value = 'ready'
  } catch (error) {
    venuesError.value = errorMessage(error)
    venuesStatus.value = 'error'
    return
  }
  await Promise.all(venues.value.map(loadDay))
}

// Busiest venues first, so visitors see riders before empty slopes. Ties keep the venue order.
const ridersToday = (day: DayState) => (day.status === 'ready' ? day.timeline.total_riders : 0)
const cards = computed(() =>
  venues.value
    .map((venue) => ({
      venue,
      day: days.value[venue.slug] ?? ({ status: 'loading' } as DayState),
    }))
    .sort((a, b) => ridersToday(b.day) - ridersToday(a.day)),
)

onMounted(loadVenues)
</script>

<template>
  <div class="page landing">
    <section class="hero">
      <GhostLogo class="hero-ghost" />
      <h1>Stop riding alone.</h1>
      <p class="pitch">
        AI can teach you a trick. It can't ride the lift with you.
      </p>
      <p class="muted">
        Ghost Riders shows who else is riding SnowWorld when you are, at your level,
        working on the same tricks. Say hi, ride together, land it.
      </p>
      <div class="hero-actions">
        <template v-if="!auth.isLoggedIn">
          <RouterLink
            to="/signup"
            class="btn btn-primary"
          >
            Find your crew
          </RouterLink>
          <RouterLink
            to="/login"
            class="btn btn-secondary"
          >
            Log in
          </RouterLink>
        </template>
        <RouterLink
          v-else
          to="/home"
          class="btn btn-primary"
        >
          Go to your day
        </RouterLink>
      </div>
    </section>

    <ChallengeBanner class="landing-challenge" />

    <section
      class="today"
      aria-labelledby="today-title"
    >
      <h2 id="today-title">
        Who's riding today
      </h2>
      <p class="muted">
        Riders checked in per hour. Counts only, never names.
      </p>

      <p
        v-if="venuesStatus === 'loading'"
        class="card muted"
        aria-busy="true"
      >
        Loading venues…
      </p>
      <div
        v-else-if="venuesStatus === 'error'"
        class="alert alert-error venues-error"
      >
        <p>Couldn't load the venues. {{ venuesError }}</p>
        <button
          type="button"
          class="btn btn-secondary"
          @click="loadVenues"
        >
          Try again
        </button>
      </div>
      <p
        v-else-if="venues.length === 0"
        class="card muted"
      >
        No venues yet. Check back soon.
      </p>

      <ul
        v-else
        class="venues"
      >
        <li
          v-for="{ venue, day } in cards"
          :key="venue.slug"
          class="card venue"
          :data-venue="venue.slug"
        >
          <h3>Today at {{ venue.name }}</h3>

          <p
            v-if="day.status === 'error'"
            class="alert alert-error venue-error"
          >
            <span>Couldn't load today's riders at {{ venue.name }}.</span>
            <button
              type="button"
              class="btn btn-secondary"
              @click="loadDay(venue)"
            >
              Try again
            </button>
          </p>
          <template v-else-if="day.status === 'ready'">
            <DayTimeline
              variant="public"
              :date="day.timeline.date"
              :timeline="day.timeline"
              :venue-name="venue.name"
            />
            <p
              v-if="day.timeline.total_riders === 0"
              class="venue-empty"
            >
              Riding today?
              <RouterLink :to="auth.isLoggedIn ? '/home' : '/signup'">
                Check in and be the first ghost on the slope.
              </RouterLink>
            </p>
          </template>
          <p
            v-else
            class="muted"
            aria-busy="true"
          >
            Loading today's riders…
          </p>
        </li>
      </ul>

      <p class="disclaimer muted">
        Rider counts come from Ghost Riders check-ins, not from the venues. Ghost Riders is
        made by Luxerebels and is not affiliated with or endorsed by SnowWorld or any other
        venue.
      </p>
    </section>

    <section
      class="steps"
      aria-labelledby="how-title"
    >
      <h2 id="how-title">
        How it works
      </h2>
      <ol>
        <li class="card">
          <strong>Tell us how you ride.</strong>
          <span class="muted">Level, style and the tricks you're working on.</span>
        </li>
        <li class="card">
          <strong>Check in.</strong>
          <span class="muted">Pick the venue and the time you'll be on the slope.</span>
        </li>
        <li class="card">
          <strong>Meet your crew.</strong>
          <span class="muted">
            See riders who overlap with you. Contact details are only shared when you both say yes.
          </span>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
.hero {
  text-align: center;
  padding: var(--space-6) 0;
}

.hero-ghost {
  width: 6rem;
  height: 6rem;
  margin-bottom: var(--space-4);
  filter: drop-shadow(var(--shadow-glow));
}

.pitch {
  font-size: var(--text-lg);
  color: var(--color-ice);
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-3);
}

@media (prefers-reduced-motion: no-preference) {
  .hero-ghost {
    animation: float 4s ease-in-out infinite;
  }
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-8px);
  }
}

.landing-challenge {
  margin-bottom: var(--space-6);
}

.today {
  margin-bottom: var(--space-6);
}

.venues {
  display: grid;
  gap: var(--space-4);
  margin: 0 0 var(--space-4);
  padding: 0;
  list-style: none;
}

/* Tighter padding at 360 px so the 13 hour columns keep room for their counts. */
.venue {
  padding: var(--space-4) var(--space-3);
}

@media (min-width: 30rem) {
  .venue {
    padding: var(--space-5);
  }
}

.venue h3 {
  margin-bottom: var(--space-2);
}

.venue-error,
.venues-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin: 0;
}

.venues-error p {
  margin: 0;
}

.venue-empty {
  margin: var(--space-3) 0 0;
}

.disclaimer {
  font-size: var(--text-sm);
}

.steps ol {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: var(--space-3);
  counter-reset: step;
}

.steps li {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding-left: var(--space-8);
  position: relative;
  counter-increment: step;
}

.steps li::before {
  content: counter(step);
  position: absolute;
  left: var(--space-5);
  top: var(--space-5);
  color: var(--color-orange);
  font-weight: 700;
  font-size: var(--text-lg);
}
</style>
