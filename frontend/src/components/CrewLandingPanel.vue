<script setup lang="ts">
// Trick of the month inside one crew card (Requirements 11.5, 11.6, 11.7): claim your
// landing after the session, and confirm the other rider's landing with a heart.
import { computed, ref } from 'vue'

import { claimLanding, confirmLanding } from '@/api/challenges'
import { errorMessage } from '@/api/client'
import type { Challenge, CrewLanding, CrewMember } from '@/api/types'

const props = defineProps<{
  member: CrewMember
  challenge: Challenge | null
  landings: CrewLanding[]
}>()
const emit = defineEmits<{ changed: [landing: CrewLanding] }>()

const clipUrl = ref('')
const busy = ref(false)
const error = ref('')

const theirs = computed(() => props.landings.find((l) => !l.is_mine) ?? null)
const mine = computed(() => props.landings.find((l) => l.is_mine) ?? null)
const canClaim = computed(
  () =>
    props.member.session_ended &&
    !mine.value &&
    !!props.challenge?.my_entry &&
    !props.challenge.my_entry.landed,
)

function safeLink(link: string): string | null {
  try {
    return new URL(link).protocol === 'https:' ? link : null
  } catch {
    return null
  }
}

async function run(action: () => Promise<CrewLanding>): Promise<void> {
  busy.value = true
  error.value = ''
  try {
    emit('changed', await action())
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

const claim = () => run(() => claimLanding(props.member.ride_request_id, clipUrl.value.trim()))
const confirm = (landing: CrewLanding) => run(() => confirmLanding(landing.id))
</script>

<template>
  <div
    v-if="theirs || mine || canClaim"
    class="landing"
    data-test="crew-landing"
  >
    <p class="eyebrow">
      Trick of the month
    </p>

    <div
      v-if="theirs"
      class="row"
    >
      <p v-if="theirs.confirmed">
        <span class="heart">♥</span> You confirmed {{ theirs.rider_display_name }} landed
        {{ theirs.trick_name }}.
      </p>
      <template v-else>
        <p>
          {{ theirs.rider_display_name }} says they landed <strong>{{ theirs.trick_name }}</strong>.
          Saw it? Give them a heart.
          <a
            v-if="safeLink(theirs.clip_url)"
            :href="safeLink(theirs.clip_url)!"
            target="_blank"
            rel="noopener noreferrer nofollow"
          >Watch the clip</a>
        </p>
        <button
          type="button"
          class="heart-btn"
          :disabled="busy"
          :aria-label="`Confirm ${theirs.rider_display_name} landed ${theirs.trick_name}`"
          data-test="confirm-heart"
          @click="confirm(theirs)"
        >
          <span aria-hidden="true">♡</span>
        </button>
      </template>
    </div>

    <p
      v-if="mine"
      data-test="my-landing"
    >
      <template v-if="mine.confirmed">
        <span class="heart">♥</span> {{ member.display_name }} confirmed your
        {{ mine.trick_name }}. Badge earned!
      </template>
      <template v-else>
        Waiting for {{ member.display_name }}'s <span class="heart">♥</span> on your
        {{ mine.trick_name }}.
      </template>
    </p>

    <form
      v-else-if="canClaim"
      class="claim"
      data-test="claim-landing"
      @submit.prevent="claim"
    >
      <p>
        Landed <strong>{{ challenge!.my_entry!.trick_name }}</strong> with
        {{ member.display_name }}? Ask them for a heart.
      </p>
      <label class="field">
        <span>Clip link (optional, https)</span>
        <input
          v-model="clipUrl"
          type="url"
          inputmode="url"
          placeholder="https://www.instagram.com/p/…"
        >
      </label>
      <button
        type="submit"
        class="btn btn-secondary"
        :disabled="busy"
      >
        I landed it
      </button>
    </form>

    <p
      v-if="error"
      class="alert alert-error"
      role="alert"
    >
      {{ error }}
    </p>
  </div>
</template>

<style scoped>
.landing {
  display: grid;
  gap: var(--space-2);
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border-subtle);
}

.landing p {
  margin: 0;
}

.eyebrow {
  color: var(--color-orange);
  font-size: var(--text-sm);
  font-weight: 700;
}

.row {
  display: flex;
  gap: var(--space-3);
  align-items: center;
  justify-content: space-between;
}

.heart {
  color: var(--color-heart);
}

.heart-btn {
  flex: none;
  width: var(--tap-size);
  height: var(--tap-size);
  border: 2px solid var(--color-heart);
  border-radius: 50%;
  background: var(--color-surface);
  color: var(--color-heart);
  font-size: var(--text-lg);
  line-height: 1;
  cursor: pointer;
}

.heart-btn:hover:not(:disabled) {
  background: var(--color-heart);
  color: var(--color-on-ghost);
}

.claim {
  display: grid;
  gap: var(--space-2);
}

.field {
  display: grid;
  gap: var(--space-1);
  font-size: var(--text-sm);
}

@media (prefers-reduced-motion: no-preference) {
  .heart-btn {
    transition: transform 0.15s ease, background 0.15s ease;
  }

  .heart-btn:active:not(:disabled) {
    transform: scale(1.15);
  }
}
</style>
