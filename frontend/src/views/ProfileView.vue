<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { listMyBadges } from '@/api/challenges'
import type { ChallengeBadge } from '@/api/types'

import ProfileFields from '@/components/ProfileFields.vue'
import TrickGoalEditor from '@/components/TrickGoalEditor.vue'
import { useProfileDraft } from '@/composables/useProfileDraft'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { draft, venues, errors, error, loading, saving, save, profiles } = useProfileDraft()
const saved = ref(false)
// Trick of the month badges (Requirement 11.9).
const badges = ref<ChallengeBadge[]>([])
onMounted(async () => {
  badges.value = await listMyBadges().catch(() => [])
})

async function submit(): Promise<void> {
  saved.value = false
  saved.value = await save(['home_venue', 'level', 'styles', 'age_band', 'bio', 'contact_link'])
}
</script>

<template>
  <div class="page">
    <h1>{{ auth.me?.display_name }}</h1>
    <ul
      v-if="badges.length"
      class="badges"
      aria-label="Badges"
    >
      <li
        v-for="badge in badges"
        :key="badge.month"
        class="badge"
        data-test="badge"
      >
        <span aria-hidden="true">♥</span> {{ badge.label }}
      </li>
    </ul>
    <div
      v-if="profiles.profile && !profiles.profile.is_complete"
      class="alert alert-error"
      role="status"
    >
      Add your home venue, level, at least one style and your age range before you can check in.
    </div>

    <section class="card">
      <h2>Riding profile</h2>
      <p v-if="loading">
        Loading…
      </p>
      <form
        v-else
        @submit.prevent="submit"
      >
        <div
          v-if="error"
          class="alert alert-error"
          role="alert"
        >
          {{ error }}
        </div>
        <ProfileFields
          v-model="draft"
          :venues="venues"
          :errors="errors"
        />
        <div
          v-if="saved"
          class="alert alert-success"
          role="status"
        >
          Profile saved.
        </div>
        <button
          type="submit"
          class="btn btn-primary"
          :disabled="saving"
        >
          {{ saving ? 'Saving…' : 'Save profile' }}
        </button>
      </form>
    </section>

    <section class="card">
      <h2>Trick goals</h2>
      <TrickGoalEditor />
    </section>
  </div>
</template>

<style scoped>
.badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0 0 var(--space-4);
  padding: 0;
  list-style: none;
}

.badge {
  padding: var(--space-1) var(--space-3);
  border: 1px solid var(--color-heart);
  border-radius: var(--radius-pill);
  background: var(--color-surface);
  font-size: var(--text-sm);
  font-weight: 600;
}

.badge span {
  color: var(--color-heart);
}

.card + .card {
  margin-top: var(--space-5);
}

.card {
  margin-top: var(--space-4);
}
</style>
