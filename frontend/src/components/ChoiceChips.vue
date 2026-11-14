<script setup lang="ts" generic="T extends string | number">
import { computed, useId } from 'vue'

import type { Choice } from '@/api/choices'

/**
 * Accessible chip picker.
 * - single: behaves like a radio group (role="radiogroup", aria-checked)
 * - multiple: toggle buttons (aria-pressed)
 */
const props = defineProps<{
  label: string
  choices: Choice<T>[]
  multiple?: boolean
  errors?: string[]
}>()

// '' and null both mean "nothing chosen yet".
const model = defineModel<T | T[] | null | ''>({ required: true })

const errorId = `${useId()}-error`
const errorText = computed(() => props.errors?.join(' ') ?? '')
const hasErrors = computed(() => errorText.value !== '')

function isSelected(value: T): boolean {
  return Array.isArray(model.value) ? model.value.includes(value) : model.value === value
}

function toggle(value: T): void {
  if (props.multiple) {
    const current = Array.isArray(model.value) ? model.value : []
    model.value = current.includes(value)
      ? current.filter((item) => item !== value)
      : [...current, value]
  } else {
    model.value = value
  }
}
</script>

<template>
  <fieldset class="field">
    <legend>{{ label }}</legend>
    <div
      class="chips"
      :role="multiple ? 'group' : 'radiogroup'"
      :aria-label="label"
      :aria-invalid="hasErrors ? 'true' : undefined"
      :aria-describedby="hasErrors ? errorId : undefined"
    >
      <button
        v-for="choice in choices"
        :key="String(choice.value)"
        type="button"
        class="chip"
        :role="multiple ? undefined : 'radio'"
        :aria-pressed="multiple ? isSelected(choice.value) : undefined"
        :aria-checked="multiple ? undefined : isSelected(choice.value)"
        :title="choice.hint"
        @click="toggle(choice.value)"
      >
        {{ choice.label }}
      </button>
    </div>
    <p
      v-if="hasErrors"
      :id="errorId"
      class="field-error"
    >
      {{ errorText }}
    </p>
  </fieldset>
</template>
