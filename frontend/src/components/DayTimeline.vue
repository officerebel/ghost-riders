<script setup lang="ts">
// A venue's day from 10:00 to 23:00 with a lift light per hour (Requirements 4.7 and 9.2).
//
// variant="public": rider counts per hour from `GET venues/{slug}/timeline` (getTimeline in
//   src/api/sessions.ts). Counts only: this version never renders names, avatars or IDs, and
//   ignores `rider` and `entries` even if they are passed.
// variant="rider": the logged-in rider's own check-ins (listCheckIns) as ghosts at their
//   times, faded without a crew and solid with one, plus a text list with times, venue,
//   crew state and match counts.
//
// Times are placed and labelled in each venue's time zone, not the browser's.
import { computed } from 'vue'
import type { Me, Timeline } from '@/api/types'
import GhostAvatar from './GhostAvatar.vue'
import {
  type DayTimelineEntry,
  HOURS,
  TICKS,
  blockLabel,
  crowdSize,
  formatDay,
  hourLabel,
  matchesLabel,
  overlapsHour,
  percentOfDay,
  placeCheckIn,
  ridersLabel,
  visibleHourCounts,
  DAY_END,
  DAY_START,
  FIRST_HOUR,
} from './dayTimeline'

const props = defineProps<{
  variant: 'public' | 'rider'
  /** The day to show, "YYYY-MM-DD" in the venue's local time. */
  date: string
  /** Public version: the response of `GET venues/{slug}/timeline?date=`. */
  timeline?: Timeline | null
  /** Public version: the venue's display name, used in the accessible label. */
  venueName?: string
  /** Logged-in version: the rider whose check-ins are shown. */
  rider?: Pick<Me, 'id' | 'display_name'> | null
  /** Logged-in version: the rider's check-ins. Other days and cancelled ones are skipped. */
  entries?: DayTimelineEntry[]
}>()

const isPublic = computed(() => props.variant === 'public')

const counts = computed(() => (props.timeline ? visibleHourCounts(props.timeline) : []))

const placed = computed(() => {
  if (isPublic.value) return []
  return (props.entries ?? [])
    .map((entry) => {
      const place = placeCheckIn(entry.checkIn, props.date)
      return place && { ...place, inCrew: entry.inCrew, matchCount: entry.matchCount }
    })
    .filter((entry) => entry !== null)
    .sort((a, b) => a.start - b.start)
})

const onTrack = computed(() =>
  placed.value
    .filter((entry) => entry.end > DAY_START && entry.start < DAY_END)
    .map((entry) => {
      const left = percentOfDay(entry.start)
      return { ...entry, left, width: percentOfDay(entry.end) - left }
    }),
)

const hours = computed(() =>
  HOURS.map((hour, index) => {
    const riders = counts.value[index]?.riders ?? 0
    const lit = isPublic.value
      ? riders > 0
      : placed.value.some((entry) => overlapsHour(entry.start, entry.end, hour))
    return { hour, riders, lit }
  }),
)

const riderName = computed(() => props.rider?.display_name ?? 'You')
const riderId = computed(() => props.rider?.id ?? 0)

const title = computed(() =>
  isPublic.value
    ? `${props.venueName || props.timeline?.venue || 'Venue'}, ${formatDay(props.date)}`
    : `Your day, ${formatDay(props.date)}`,
)

const summary = computed(() => {
  if (!isPublic.value) {
    const n = placed.value.length
    if (n === 0) return 'No check-ins on this day yet.'
    return n === 1 ? '1 check-in on this day.' : `${n} check-ins on this day.`
  }
  if (!props.timeline) return 'Loading riders…'
  if (props.timeline.total_riders === 0) return 'No riders checked in yet.'
  const busiest = counts.value.reduce((best, h) => (h.riders > best.riders ? h : best), {
    hour: FIRST_HOUR,
    riders: 0,
  })
  const total = `${ridersLabel(props.timeline.total_riders)} checked in.`
  if (busiest.riders === 0) return total
  return `${total} Busiest: ${blockLabel(busiest.hour)} (${ridersLabel(busiest.riders)}).`
})

function entryDetails(entry: { inCrew: boolean; matchCount?: number }): string {
  const parts = [entry.inCrew ? 'In a crew' : 'Looking for a crew']
  if (entry.matchCount !== undefined) parts.push(matchesLabel(entry.matchCount))
  return parts.join(' · ')
}
</script>

<template>
  <section
    class="day-timeline"
    :class="`day-timeline--${variant}`"
    :aria-label="title"
  >
    <p class="day-timeline__summary">
      {{ summary }}
    </p>

    <div class="day-timeline__track">
      <!-- Public: this list is the content, read out per hour. Logged in: the lights only
           repeat the check-in list below, so they are hidden from screen readers. -->
      <ol
        class="day-timeline__hours"
        :aria-hidden="isPublic ? undefined : 'true'"
      >
        <li
          v-for="(h, index) in hours"
          :key="h.hour"
          class="day-timeline__hour"
          :class="{ 'is-lit': h.lit }"
          :style="{ '--i': index }"
          :data-hour="h.hour"
        >
          <template v-if="isPublic">
            <!-- One ghost per rider, up to MAX_CROWD, so busy hours look busy. -->
            <span
              v-if="h.riders > 0"
              class="day-timeline__crowd-stack"
              aria-hidden="true"
            >
              <svg
                v-for="g in crowdSize(h.riders)"
                :key="g"
                class="day-timeline__crowd"
                :style="{ '--g': g }"
                viewBox="0 0 64 64"
                focusable="false"
              >
                <path d="M32 5c-11 0-19 8.5-19 19.5V49l6-4.5 6.5 4.5 6.5-4.5 6.5 4.5 6.5-4.5 6 4.5V24.5C51 13.5 43 5 32 5z" />
              </svg>
            </span>
            <span
              class="day-timeline__count"
              aria-hidden="true"
            >{{ h.riders || '' }}</span>
            <span class="sr-only">{{ blockLabel(h.hour) }}: {{ ridersLabel(h.riders) }}</span>
          </template>
          <span
            class="day-timeline__light"
            aria-hidden="true"
          />
        </li>
      </ol>

      <div
        v-if="onTrack.length"
        class="day-timeline__lanes"
        aria-hidden="true"
      >
        <div
          v-for="entry in onTrack"
          :key="entry.checkIn.id"
          class="day-timeline__lane"
          :data-checkin-id="entry.checkIn.id"
          :style="{ '--x': `${entry.left}%`, '--w': `${entry.width}%` }"
        >
          <GhostAvatar
            class="day-timeline__ghost"
            :rider-id="riderId"
            :name="riderName"
            :in-crew="entry.inCrew"
            :size="32"
          />
          <span
            class="day-timeline__bar"
            :class="entry.inCrew ? 'day-timeline__bar--crew' : 'day-timeline__bar--ghost'"
          />
        </div>
      </div>

      <div
        class="day-timeline__axis"
        aria-hidden="true"
      >
        <span
          v-for="tick in TICKS"
          :key="tick"
          class="day-timeline__tick"
          :class="{ 'is-minor': tick % 2 === 1 }"
          :style="{ left: `${percentOfDay(tick * 60)}%` }"
        >{{ hourLabel(tick) }}</span>
      </div>
    </div>

    <ul
      v-if="placed.length"
      class="day-timeline__list"
    >
      <li
        v-for="entry in placed"
        :key="entry.checkIn.id"
        class="day-timeline__entry"
        :data-checkin-id="entry.checkIn.id"
      >
        <GhostAvatar
          :rider-id="riderId"
          :name="riderName"
          :in-crew="entry.inCrew"
          :size="40"
        />
        <span class="day-timeline__entry-text">
          <strong>{{ entry.timeLabel }}</strong>
          <span>{{ entry.checkIn.venue.name }}</span>
          <span class="muted">{{ entryDetails(entry) }}</span>
        </span>
        <!-- Links for this check-in, such as "Matches" and "Edit" on the day view. -->
        <span
          v-if="$slots.actions"
          class="day-timeline__actions"
        >
          <slot
            name="actions"
            :check-in="entry.checkIn"
          />
        </span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.day-timeline {
  container-type: inline-size;
  --light-size: 14px;
}

.day-timeline__summary {
  margin-bottom: var(--space-3);
}

.day-timeline__track {
  position: relative;
  padding: 0 0 var(--space-1);
}

/* One column per hour, 10:00 to 23:00. The lift cable runs through the lights. */
.day-timeline__hours {
  position: relative;
  display: grid;
  grid-template-columns: repeat(13, minmax(0, 1fr));
  margin: 0;
  padding: 0;
  list-style: none;
}

.day-timeline__hours::before {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: calc(var(--light-size) / 2 - 1px);
  border-top: 2px solid var(--color-border);
}

.day-timeline__hour {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
  gap: 2px;
  min-width: 0;
}

.day-timeline--public .day-timeline__hour {
  min-height: 5.75rem;
}

/* The ghosts of one hour stand in a loose queue, zigzagging a little, like at the lift. */
.day-timeline__crowd-stack {
  display: flex;
  flex-direction: column-reverse;
  align-items: center;
  gap: 1px;
}

.day-timeline__crowd-stack .day-timeline__crowd {
  width: 14px;
  height: 14px;
  translate: -3px 0;
}

.day-timeline__crowd-stack .day-timeline__crowd:nth-child(even) {
  translate: 3px 0;
}

.day-timeline__crowd {
  width: 18px;
  height: 18px;
  fill: var(--color-ice);
  fill-opacity: 0.4;
  stroke: var(--color-border);
  stroke-width: 3;
  stroke-dasharray: 5 4;
}

.day-timeline__count {
  font-size: var(--text-sm);
  font-weight: 700;
  line-height: 1;
  min-height: 1em;
}

/* Unlit: a hollow ring. Lit: filled orange. The fill, not only the colour, shows the state. */
.day-timeline__light {
  position: relative;
  width: var(--light-size);
  height: var(--light-size);
  border: 2px solid var(--color-border);
  border-radius: 50%;
  background: var(--color-surface);
}

.is-lit .day-timeline__light {
  border-color: var(--color-orange);
  background: var(--color-orange);
  box-shadow: 0 0 6px rgb(194 65 12 / 45%);
}

/* Logged in: one lane per check-in, the ghost riding above its time bar. */
.day-timeline__lanes {
  display: grid;
  gap: var(--space-1);
  margin-top: var(--space-2);
}

.day-timeline__lane {
  position: relative;
  height: 46px;
}

.day-timeline__ghost {
  position: absolute;
  top: 0;
  left: min(var(--x), calc(100% - 32px));
}

.day-timeline__bar {
  position: absolute;
  bottom: 0;
  left: var(--x);
  width: max(var(--w), 6px);
  height: 8px;
  border-radius: var(--radius-pill);
}

.day-timeline__bar--ghost {
  background: rgb(3 105 161 / 15%);
  border: 2px dashed var(--color-ice);
}

.day-timeline__bar--crew {
  background: var(--color-ice);
}

.day-timeline__axis {
  position: relative;
  height: 1.5rem;
  margin-top: var(--space-2);
  border-top: 1px solid var(--color-border-subtle);
}

.day-timeline__tick {
  position: absolute;
  top: var(--space-1);
  transform: translateX(-50%);
  font-size: 0.75rem;
  color: var(--color-muted);
  white-space: nowrap;
}

.day-timeline__tick:first-child {
  transform: none;
}

.day-timeline__tick:last-child {
  transform: translateX(-100%);
}

/* Narrow timelines label every other hour. All 14 labels only fit without touching from
   about 46rem: below that, 10:00 and 11:00 (and 22:00 and 23:00) run into each other. */
.day-timeline__tick.is-minor {
  display: none;
}

@container (min-width: 46rem) {
  .day-timeline__tick.is-minor {
    display: inline;
  }
}

.day-timeline__list {
  display: grid;
  gap: var(--space-2);
  margin: var(--space-4) 0 0;
  padding: 0;
  list-style: none;
}

.day-timeline__entry {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius);
  background: var(--color-surface);
}

.day-timeline__entry-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
  flex: 1;
}

.day-timeline__actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  flex-shrink: 0;
}

/* Lift lights blink on one after another; the crowd ghosts bob. Off with reduced motion. */
@media (prefers-reduced-motion: no-preference) {
  .is-lit .day-timeline__light {
    animation: lift-light 2.4s ease-in-out infinite alternate;
    animation-delay: calc(var(--i) * 120ms);
  }

  .day-timeline__crowd {
    animation: crowd-float 4s ease-in-out infinite;
    animation-delay: calc(var(--i) * -300ms + var(--g, 1) * -700ms);
  }
}

@keyframes lift-light {
  from {
    box-shadow: 0 0 2px rgb(194 65 12 / 30%);
  }

  to {
    box-shadow: 0 0 10px rgb(194 65 12 / 70%);
  }
}

@keyframes crowd-float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-3px);
  }
}
</style>
