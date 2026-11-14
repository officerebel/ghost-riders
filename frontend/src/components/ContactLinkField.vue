<script setup lang="ts">
// Pick WhatsApp or Instagram and type a number or username; the https link is built here.
// "Other link" keeps the old free-text field for anything else (Telegram, Signal, ...).
import { computed, ref, watch } from 'vue'

import type { Choice } from '@/api/choices'
import ChoiceChips from '@/components/ChoiceChips.vue'

import {
  buildContactLink,
  type ContactApp,
  contactProblem,
  parseContactLink,
} from './contactLink'

defineProps<{ errors?: string[] }>()
const link = defineModel<string>({ required: true })

const APPS: Choice<ContactApp>[] = [
  { value: 'whatsapp', label: 'WhatsApp' },
  { value: 'instagram', label: 'Instagram' },
  { value: 'other', label: 'Other link' },
  { value: 'none', label: 'None' },
]

const start = parseContactLink(link.value)
const app = ref<ContactApp>(start.app)
const value = ref(start.value)

// The profile can load after this field is shown: pick up a link that arrives later.
watch(link, (next) => {
  if (next === buildContactLink({ app: app.value, value: value.value })) return
  const parts = parseContactLink(next)
  app.value = parts.app
  value.value = parts.value
})

watch([app, value], () => {
  link.value = buildContactLink({ app: app.value, value: value.value })
})

function pick(next: ContactApp | ContactApp[] | null | ''): void {
  if (typeof next !== 'string' || !next || next === app.value) return
  app.value = next
  value.value = ''
}

const problem = computed(() => contactProblem({ app: app.value, value: value.value }))

interface InputSpec {
  label: string
  type: 'tel' | 'text' | 'url'
  mode: 'tel' | 'text' | 'url'
  placeholder: string
}

const input = computed<InputSpec>(() => {
  switch (app.value) {
    case 'whatsapp':
      return { label: 'Mobile number', type: 'tel', mode: 'tel', placeholder: '06 1234 5678' }
    case 'instagram':
      return { label: 'Instagram username', type: 'text', mode: 'text', placeholder: '@yourname' }
    default:
      return {
        label: 'Link',
        type: 'url',
        mode: 'url',
        placeholder: 'https://t.me/yourname',
      }
  }
})
</script>

<template>
  <div class="contact-field">
    <ChoiceChips
      :model-value="app"
      label="How can your crew reach you? (optional)"
      :choices="APPS"
      @update:model-value="pick"
    />
    <div
      v-if="app !== 'none'"
      class="field"
    >
      <label for="contact-value">{{ input.label }}</label>
      <input
        id="contact-value"
        v-model="value"
        :type="input.type"
        :inputmode="input.mode"
        :placeholder="input.placeholder"
        :autocomplete="app === 'whatsapp' ? 'tel' : 'off'"
        aria-describedby="contact-hint"
        :aria-invalid="problem || errors?.length ? 'true' : undefined"
        data-test="contact-value"
      >
      <span
        id="contact-hint"
        class="field-hint"
      >
        Only shown to riders after you both agree to ride together.
        <template v-if="link && !problem && app !== 'other'">
          Your link: <span data-test="contact-preview">{{ link }}</span>
        </template>
      </span>
      <p
        v-if="problem"
        class="field-error"
      >
        {{ problem }}
      </p>
      <p
        v-else-if="errors?.length"
        class="field-error"
      >
        {{ errors.join(' ') }}
      </p>
    </div>
  </div>
</template>
