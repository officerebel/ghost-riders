<script setup lang="ts">
import { computed, useId } from 'vue'

const props = defineProps<{
  label: string
  type?: 'email' | 'password' | 'text' | 'url' | 'date' | 'time'
  autocomplete?: string
  hint?: string
  errors?: string[]
  required?: boolean
  maxlength?: number
  inputmode?: 'email' | 'url' | 'text'
  /** For date and time inputs. */
  min?: string
  max?: string
}>()

const model = defineModel<string>({ required: true })

const id = useId()
const hintId = `${id}-hint`
const errorId = `${id}-error`
const hasErrors = computed(() => (props.errors?.length ?? 0) > 0)
const describedBy = computed(
  () => [props.hint ? hintId : '', hasErrors.value ? errorId : ''].filter(Boolean).join(' ') || undefined,
)
</script>

<template>
  <div class="field">
    <label :for="id">{{ label }}</label>
    <input
      :id="id"
      v-model="model"
      :type="type ?? 'text'"
      :autocomplete="autocomplete"
      :required="required"
      :maxlength="maxlength"
      :inputmode="inputmode"
      :min="min"
      :max="max"
      :aria-invalid="hasErrors ? 'true' : undefined"
      :aria-describedby="describedBy"
    >
    <span
      v-if="hint"
      :id="hintId"
      class="field-hint"
    >{{ hint }}</span>
    <p
      v-if="hasErrors"
      :id="errorId"
      class="field-error"
    >
      {{ errors?.join(' ') }}
    </p>
  </div>
</template>
