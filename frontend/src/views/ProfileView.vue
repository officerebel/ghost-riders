<script setup lang="ts">
import { ref } from 'vue'

import ProfileFields from '@/components/ProfileFields.vue'
import TrickGoalEditor from '@/components/TrickGoalEditor.vue'
import { useProfileDraft } from '@/composables/useProfileDraft'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { draft, venues, errors, error, loading, saving, save, profiles } = useProfileDraft()
const saved = ref(false)

async function submit(): Promise<void> {
  saved.value = false
  saved.value = await save(['home_venue', 'level', 'styles', 'age_band', 'bio', 'contact_link'])
}
</script>

<template>
  <div class="page">
    <h1>{{ auth.me?.display_name }}</h1>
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
.card + .card {
  margin-top: var(--space-5);
}

.card {
  margin-top: var(--space-4);
}
</style>
