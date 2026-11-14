<script setup lang="ts">
import { computed } from 'vue'

// Number of --color-ghost-N tokens in styles/tokens.css.
const GHOST_COLOURS = 8

const props = withDefaults(
  defineProps<{
    riderId: number
    name: string
    /** True when the rider has a crew for this check-in. */
    inCrew: boolean
    /** Rendered width and height in pixels. */
    size?: number
  }>(),
  { size: 48 },
)

const initials = computed(() => {
  const words = props.name.trim().split(/[\s._-]+/).filter(Boolean)
  const first = words[0]
  if (!first) return '?'
  const last = words.length > 1 ? words[words.length - 1] : undefined
  // Array.from keeps letters outside the Basic Multilingual Plane whole.
  const letters = [Array.from(first)[0], last ? Array.from(last)[0] : '']
  return letters.join('').toLocaleUpperCase()
})

const colourIndex = computed(() => Math.abs(Math.trunc(props.riderId)) % GHOST_COLOURS)

const label = computed(() => `${props.name.trim() || 'Rider'}, ${props.inCrew ? 'in a crew' : 'looking for a crew'}`)
</script>

<template>
  <svg
    class="ghost-avatar"
    :class="inCrew ? 'ghost-avatar--crew' : 'ghost-avatar--ghost'"
    :style="{ '--ghost-colour': `var(--color-ghost-${colourIndex})` }"
    :data-state="inCrew ? 'crew' : 'ghost'"
    :width="size"
    :height="size"
    viewBox="0 0 64 64"
    role="img"
    :aria-label="label"
    focusable="false"
  >
    <path
      class="ghost-avatar__body"
      d="M32 5c-11 0-19 8.5-19 19.5V49l6-4.5 6.5 4.5 6.5-4.5 6.5 4.5 6.5-4.5 6 4.5V24.5C51 13.5 43 5 32 5z"
    />
    <circle
      class="ghost-avatar__eye"
      cx="26"
      cy="18"
      r="2.5"
    />
    <circle
      class="ghost-avatar__eye"
      cx="38"
      cy="18"
      r="2.5"
    />
    <text
      class="ghost-avatar__initials"
      x="32"
      y="32"
      text-anchor="middle"
      dominant-baseline="central"
    >{{ initials }}</text>
    <g
      v-if="inCrew"
      class="ghost-avatar__board"
    >
      <rect
        x="5"
        y="54"
        width="54"
        height="5"
        rx="2.5"
      />
      <rect
        x="21"
        y="51"
        width="6"
        height="4"
        rx="1"
      />
      <rect
        x="37"
        y="51"
        width="6"
        height="4"
        rx="1"
      />
    </g>
  </svg>
</template>

<style scoped>
.ghost-avatar {
  display: inline-block;
  flex-shrink: 0;
  overflow: visible;
}

.ghost-avatar__body {
  fill: var(--ghost-colour);
  stroke-linejoin: round;
}

.ghost-avatar__initials {
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.02em;
}

/* No crew: a faded ghost. Only the fill fades, so the initials and the dashed outline
   keep full contrast, and the outline shows the state without relying on opacity. */
.ghost-avatar--ghost .ghost-avatar__body {
  fill-opacity: 0.4;
  stroke: var(--color-border);
  stroke-width: 2;
  stroke-dasharray: 4 3;
}

.ghost-avatar--ghost .ghost-avatar__eye,
.ghost-avatar--ghost .ghost-avatar__initials {
  fill: var(--color-text);
}

/* In a crew: solid, standing on a snowboard. */
.ghost-avatar--crew .ghost-avatar__eye,
.ghost-avatar--crew .ghost-avatar__initials {
  fill: var(--color-on-ghost);
}

.ghost-avatar__board {
  fill: var(--color-text);
}

/* The float only runs when the rider hasn't asked for reduced motion; otherwise it's static. */
@media (prefers-reduced-motion: no-preference) {
  .ghost-avatar--ghost {
    animation: ghost-float 4s ease-in-out infinite;
  }
}

@keyframes ghost-float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-4px);
  }
}
</style>
