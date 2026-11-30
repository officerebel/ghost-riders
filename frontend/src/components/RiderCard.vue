<script setup lang="ts">
// A rider on a match, request or crew card: ghost avatar, name, level, styles, age range and
// optional trick goals and score reasons. It never shows a contact link; the crew page adds
// that in its own slot.
import { computed } from 'vue'

import { AGE_BANDS, levelLabel, styleLabel } from '@/api/choices'
import type { AgeBand, Level, Style } from '@/api/types'

import DemoBadge from './DemoBadge.vue'
import GhostAvatar from './GhostAvatar.vue'

const props = defineProps<{
  riderId: number
  name: string
  isDemo: boolean
  level: Level | null
  styles: Style[]
  ageBand: AgeBand | ''
  inCrew: boolean
  tricks?: string[]
  reasons?: string[]
  /** Trick of the month badges the rider earned (Requirement 11.9). */
  badges?: string[]
  /** For example "Overlap 19:00–21:00". */
  timeLabel?: string
}>()

const facts = computed(() =>
  [
    levelLabel(props.level),
    props.styles.map(styleLabel).join(', '),
    AGE_BANDS.find((b) => b.value === props.ageBand)?.label,
  ].filter(Boolean),
)
</script>

<template>
  <article
    class="card rider-card"
    :data-rider="riderId"
  >
    <div class="rider-head">
      <GhostAvatar
        :rider-id="riderId"
        :name="name"
        :in-crew="inCrew"
        :size="56"
      />
      <div>
        <h3 class="rider-name">
          {{ name }}
          <DemoBadge v-if="isDemo" />
        </h3>
        <p class="muted facts">
          {{ facts.join(' · ') }}
        </p>
        <ul
          v-if="badges && badges.length"
          class="badges"
          aria-label="Badges"
        >
          <li
            v-for="badge in badges"
            :key="badge"
            class="badge"
            data-test="rider-badge"
          >
            <span aria-hidden="true">♥</span> {{ badge }}
          </li>
        </ul>
        <p
          v-if="timeLabel"
          class="time"
        >
          {{ timeLabel }}
        </p>
      </div>
    </div>

    <ul
      v-if="reasons && reasons.length"
      class="reasons"
      aria-label="Why you match"
    >
      <li
        v-for="reason in reasons"
        :key="reason"
      >
        {{ reason }}
      </li>
    </ul>
    <p
      v-if="tricks && tricks.length"
      class="tricks"
    >
      <span class="muted">Working on:</span> {{ tricks.join(', ') }}
    </p>

    <slot />

    <div
      v-if="$slots.actions"
      class="rider-actions"
    >
      <slot name="actions" />
    </div>
  </article>
</template>

<style scoped>
.badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
  margin: var(--space-1) 0 0;
  padding: 0;
  list-style: none;
}

.badge {
  padding: 0 var(--space-2);
  border: 1px solid var(--color-heart);
  border-radius: var(--radius-pill);
  font-size: var(--text-sm);
  font-weight: 600;
}

.badge span {
  color: var(--color-heart);
}

.rider-card {
  display: grid;
  gap: var(--space-3);
  padding: var(--space-4);
}

.rider-head {
  display: flex;
  gap: var(--space-3);
  align-items: flex-start;
}

.rider-name {
  margin: 0;
  font-size: var(--text-lg);
}

.facts,
.time {
  margin: 0;
  font-size: var(--text-sm);
}

.time {
  font-weight: 600;
}

.reasons {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}

.reasons li {
  padding: 0.15rem 0.6rem;
  border-radius: var(--radius-pill);
  background: var(--color-surface-2);
  color: var(--color-text);
  font-size: var(--text-sm);
}

.tricks {
  margin: 0;
  font-size: var(--text-sm);
}

.rider-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}
</style>
