<script setup lang="ts">
import { AGE_BANDS, LEVELS, STYLES } from '@/api/choices'
import type { AgeBand, Level, Style, Venue } from '@/api/types'
import ChoiceChips from '@/components/ChoiceChips.vue'

/** The riding-profile inputs, shared by onboarding steps and the profile page. */
export interface ProfileDraft {
  home_venue: string | null
  level: Level | null
  styles: Style[]
  age_band: AgeBand | ''
  bio: string
  contact_link: string
}

defineProps<{
  venues: Venue[]
  errors: Record<string, string[]>
  /** Which groups to show; all when omitted. */
  only?: Array<'venue' | 'level' | 'styles' | 'age' | 'about'>
}>()

const draft = defineModel<ProfileDraft>({ required: true })
</script>

<template>
  <div>
    <ChoiceChips
      v-if="!only || only.includes('venue')"
      v-model="draft.home_venue"
      label="Home venue"
      :choices="venues.map((v) => ({ value: v.slug, label: v.name }))"
      :errors="errors.home_venue"
    />
    <template v-if="!only || only.includes('level')">
      <ChoiceChips
        v-model="draft.level"
        label="Level"
        :choices="LEVELS"
        :errors="errors.level"
      />
      <p
        v-if="draft.level"
        class="field-hint level-hint"
      >
        {{ LEVELS.find((l) => l.value === draft.level)?.hint }}
      </p>
    </template>
    <ChoiceChips
      v-if="!only || only.includes('styles')"
      v-model="draft.styles"
      label="Styles (pick one or more)"
      :choices="STYLES"
      multiple
      :errors="errors.styles ?? Object.entries(errors).filter(([k]) => k.startsWith('styles.')).flatMap(([, v]) => v)"
    />
    <ChoiceChips
      v-if="!only || only.includes('age')"
      v-model="draft.age_band"
      label="Age range"
      :choices="AGE_BANDS"
      :errors="errors.age_band"
    />
    <template v-if="!only || only.includes('about')">
      <div class="field">
        <label for="bio">Bio <span class="muted">(optional)</span></label>
        <textarea
          id="bio"
          v-model="draft.bio"
          maxlength="280"
          placeholder="Usually there on Thursday evenings, love the rails line."
          aria-describedby="bio-count"
          :aria-invalid="errors.bio ? 'true' : undefined"
        />
        <span
          id="bio-count"
          class="field-hint"
        >{{ draft.bio.length }}/280</span>
        <p
          v-if="errors.bio"
          class="field-error"
        >
          {{ errors.bio.join(' ') }}
        </p>
      </div>
      <div class="field">
        <label for="contact">Contact link <span class="muted">(optional)</span></label>
        <input
          id="contact"
          v-model="draft.contact_link"
          type="url"
          inputmode="url"
          placeholder="https://wa.me/31612345678"
          aria-describedby="contact-hint"
          :aria-invalid="errors.contact_link ? 'true' : undefined"
        >
        <span
          id="contact-hint"
          class="field-hint"
        >
          A WhatsApp or Instagram link. Only shown to riders after you both agree to ride together.
        </span>
        <p
          v-if="errors.contact_link"
          class="field-error"
        >
          {{ errors.contact_link.join(' ') }}
        </p>
      </div>
    </template>
  </div>
</template>

<style scoped>
.level-hint {
  margin: calc(-1 * var(--space-2)) 0 var(--space-4);
}
</style>
