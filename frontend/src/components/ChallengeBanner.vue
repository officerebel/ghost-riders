<script setup lang="ts">
// Trick of the month banner on the home view and the landing page
// (Requirements 11.2, 11.3, 11.4, 11.8, 11.10).
import { computed, onMounted, ref } from 'vue'

import { getCurrentChallenge, joinChallenge, levelGroupFor } from '@/api/challenges'
import { errorMessage } from '@/api/client'
import type { Challenge, LevelGroup } from '@/api/types'
import { useAuthStore } from '@/stores/auth'
import { useProfileStore } from '@/stores/profile'

const auth = useAuthStore()
const profiles = useProfileStore()

const challenge = ref<Challenge | null>(null)
const picked = ref<LevelGroup>('beginner')
const joining = ref(false)
const error = ref('')

const monthLabel = computed(() =>
  challenge.value
    ? new Intl.DateTimeFormat('en-GB', { month: 'long', timeZone: 'UTC' }).format(new Date(challenge.value.month))
    : '',
)
const pickedTrick = computed(
  () => challenge.value?.tricks.find((t) => t.level_group === picked.value) ?? null,
)

async function load(): Promise<void> {
  try {
    challenge.value = (await getCurrentChallenge()) ?? null
  } catch {
    // The banner is extra: if it can't load, the page works without it.
    challenge.value = null
    return
  }
  if (!challenge.value) return
  if (challenge.value.my_entry) {
    picked.value = challenge.value.my_entry.level_group
  } else if (auth.isLoggedIn) {
    const profile = await profiles.load().catch(() => null)
    picked.value = levelGroupFor(profile?.level)
  }
}

async function join(): Promise<void> {
  joining.value = true
  error.value = ''
  try {
    challenge.value = await joinChallenge(picked.value)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    joining.value = false
  }
}

onMounted(load)
</script>

<template>
  <section
    v-if="challenge"
    class="card challenge"
    aria-labelledby="challenge-title"
    data-test="challenge-banner"
  >
    <p class="eyebrow">
      Trick of the month · {{ monthLabel }}
    </p>
    <h2 id="challenge-title">
      {{ pickedTrick?.trick_name ?? 'This month’s trick' }}
    </h2>
    <p>{{ challenge.description }}</p>

    <div
      class="chips"
      role="radiogroup"
      aria-label="Pick your level"
    >
      <button
        v-for="t in challenge.tricks"
        :key="t.level_group"
        type="button"
        class="chip"
        role="radio"
        :aria-checked="picked === t.level_group"
        :disabled="challenge.my_entry?.landed"
        @click="picked = t.level_group"
      >
        {{ t.level_label }}: {{ t.trick_name }}
      </button>
    </div>

    <p
      v-if="challenge.my_entry?.landed"
      class="status landed"
      data-test="challenge-landed"
    >
      <span aria-hidden="true">♥</span> You landed {{ challenge.my_entry.trick_name }}. Badge earned!
    </p>
    <template v-else-if="auth.isLoggedIn">
      <p
        v-if="challenge.my_entry && challenge.my_entry.level_group === picked"
        class="status"
        data-test="challenge-joined"
      >
        You're in. Land it in a crew session and your crew confirms it with a
        <span class="heart">♥</span>.
      </p>
      <button
        v-else
        type="button"
        class="btn btn-primary"
        :disabled="joining"
        data-test="challenge-join"
        @click="join"
      >
        {{ challenge.my_entry ? 'Switch to this trick' : 'Join' }}
      </button>
    </template>
    <RouterLink
      v-else
      to="/signup"
      class="btn btn-primary"
    >
      Sign up to join
    </RouterLink>

    <p
      v-if="error"
      class="alert alert-error"
      role="alert"
    >
      {{ error }}
    </p>
    <p class="muted counts">
      {{ challenge.joined_count }} {{ challenge.joined_count === 1 ? 'rider' : 'riders' }} in ·
      {{ challenge.landed_count }} landed it
    </p>
    <p
      v-if="challenge.prize_text"
      class="muted"
    >
      {{ challenge.prize_text }}
    </p>
    <p class="muted safety">
      {{ challenge.safety_note }}
    </p>
  </section>
</template>

<style scoped>
.challenge {
  display: grid;
  gap: var(--space-3);
  background: var(--color-surface-2);
}

.challenge h2,
.challenge p {
  margin: 0;
}

.eyebrow {
  color: var(--color-orange);
  font-size: var(--text-sm);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.status {
  font-weight: 600;
}

.heart,
.landed span {
  color: var(--color-heart);
}

.counts,
.safety {
  font-size: var(--text-sm);
}
</style>
