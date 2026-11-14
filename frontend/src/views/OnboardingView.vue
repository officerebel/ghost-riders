<script setup lang="ts">
import { computed, nextTick, ref } from 'vue'
import { useRouter } from 'vue-router'

import type { ProfileDraft } from '@/components/ProfileFields.vue'
import ProfileFields from '@/components/ProfileFields.vue'
import TrickGoalEditor from '@/components/TrickGoalEditor.vue'
import { useProfileDraft } from '@/composables/useProfileDraft'

type Group = 'venue' | 'level' | 'styles' | 'age' | 'about'

interface Step {
  title: string
  intro: string
  group?: Group
  fields: Array<keyof ProfileDraft>
  ready?: (draft: ProfileDraft) => boolean
}

// Requirement 5.5 order: venue → level → styles → age range → trick goals → contact link.
const steps: Step[] = [
  {
    title: 'Where do you ride?',
    intro: 'Your home venue. You can check in anywhere later.',
    group: 'venue',
    fields: ['home_venue'],
    ready: (d) => d.home_venue !== null,
  },
  {
    title: 'How do you ride?',
    intro: 'Be honest, it gives you better matches.',
    group: 'level',
    fields: ['level'],
    ready: (d) => d.level !== null,
  },
  {
    title: 'What do you like?',
    intro: 'Pick everything you enjoy riding.',
    group: 'styles',
    fields: ['styles'],
    ready: (d) => d.styles.length > 0,
  },
  {
    title: 'Your age range',
    intro: 'Only the range is shown. We never ask for your birthday.',
    group: 'age',
    fields: ['age_band'],
    ready: (d) => d.age_band !== '',
  },
  {
    title: 'What are you working on?',
    intro: 'Riders working on the same tricks get matched first. Optional.',
    fields: [],
  },
  {
    title: 'Almost there',
    intro: 'Add a short bio and the link riders can use once you agree to ride together.',
    group: 'about',
    fields: ['bio', 'contact_link'],
  },
]

const router = useRouter()
const { draft, venues, errors, error, loading, saving, save } = useProfileDraft()
const index = ref(0)
const heading = ref<HTMLElement | null>(null)

const step = computed(() => steps[index.value]!)
const isLast = computed(() => index.value === steps.length - 1)
const canContinue = computed(() => !step.value.ready || step.value.ready(draft.value))

async function next(): Promise<void> {
  if (step.value.fields.length && !(await save(step.value.fields))) return
  if (isLast.value) {
    await router.push({ name: 'home' })
    return
  }
  index.value += 1
  await nextTick()
  heading.value?.focus()
}

async function back(): Promise<void> {
  index.value = Math.max(0, index.value - 1)
  await nextTick()
  heading.value?.focus()
}
</script>

<template>
  <div class="page">
    <p
      class="progress muted"
      aria-live="polite"
    >
      Step {{ index + 1 }} of {{ steps.length }}
    </p>
    <div
      class="bar"
      aria-hidden="true"
    >
      <span :style="{ width: `${((index + 1) / steps.length) * 100}%` }" />
    </div>

    <div class="card">
      <h1
        ref="heading"
        tabindex="-1"
      >
        {{ step.title }}
      </h1>
      <p class="muted">
        {{ step.intro }}
      </p>

      <p v-if="loading">
        Loading…
      </p>
      <template v-else>
        <div
          v-if="error"
          class="alert alert-error"
          role="alert"
        >
          {{ error }}
        </div>
        <TrickGoalEditor v-if="!step.group" />
        <ProfileFields
          v-else
          v-model="draft"
          :venues="venues"
          :errors="errors"
          :only="[step.group]"
        />
      </template>

      <div class="actions">
        <button
          v-if="index > 0"
          type="button"
          class="btn btn-secondary"
          @click="back"
        >
          Back
        </button>
        <button
          type="button"
          class="btn btn-primary"
          :disabled="loading || saving || !canContinue"
          @click="next"
        >
          {{ isLast ? 'Finish' : step.ready ? 'Next' : 'Next (or skip)' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.progress {
  margin-bottom: var(--space-2);
}

.bar {
  height: 6px;
  border-radius: var(--radius-pill);
  background: var(--color-surface-2);
  margin-bottom: var(--space-5);
  overflow: hidden;
}

.bar span {
  display: block;
  height: 100%;
  background: var(--color-orange);
}

@media (prefers-reduced-motion: no-preference) {
  .bar span {
    transition: width 0.3s ease;
  }
}

h1:focus {
  outline: none;
}

.actions {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  margin-top: var(--space-5);
}

.actions .btn-primary {
  margin-left: auto;
}
</style>
