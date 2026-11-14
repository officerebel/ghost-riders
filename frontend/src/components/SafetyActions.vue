<script setup lang="ts">
// Task 11.8: block or report a rider from a match or crew card (Requirements 7.1, 7.2).
import { ref } from 'vue'

import { REPORT_REASONS } from '@/api/choices'
import { errorMessage } from '@/api/client'
import { blockRider, reportRider } from '@/api/safety'
import type { ReportReason } from '@/api/types'

const props = defineProps<{ riderId: number; name: string }>()
const emit = defineEmits<{ blocked: [] }>()

const mode = ref<'closed' | 'block' | 'report' | 'reported'>('closed')
const reason = ref<ReportReason | ''>('')
const note = ref('')
const busy = ref(false)
const error = ref('')

function open(next: 'block' | 'report'): void {
  mode.value = next
  error.value = ''
}

async function confirmBlock(): Promise<void> {
  busy.value = true
  error.value = ''
  try {
    await blockRider(props.riderId)
    mode.value = 'closed'
    emit('blocked')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function sendReport(): Promise<void> {
  if (!reason.value) {
    error.value = 'Pick a reason.'
    return
  }
  busy.value = true
  error.value = ''
  try {
    await reportRider(props.riderId, reason.value, note.value.trim())
    mode.value = 'reported'
    reason.value = ''
    note.value = ''
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="safety">
    <div
      v-if="mode === 'closed' || mode === 'reported'"
      class="safety-buttons"
    >
      <span
        v-if="mode === 'reported'"
        class="muted"
        role="status"
      >Thanks, we'll review it.</span>
      <button
        type="button"
        class="btn-link"
        data-test="open-block"
        @click="open('block')"
      >
        Block<span class="sr-only"> {{ name }}</span>
      </button>
      <button
        v-if="mode !== 'reported'"
        type="button"
        class="btn-link"
        data-test="open-report"
        @click="open('report')"
      >
        Report<span class="sr-only"> {{ name }}</span>
      </button>
    </div>

    <div
      v-else-if="mode === 'block'"
      class="safety-panel"
    >
      <p>
        Block {{ name }}? You won't see each other in matches, and open requests between you
        are cancelled.
      </p>
      <p
        v-if="error"
        class="alert alert-error"
        role="alert"
      >
        {{ error }}
      </p>
      <div class="safety-buttons">
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="busy"
          data-test="confirm-block"
          @click="confirmBlock"
        >
          Block {{ name }}
        </button>
        <button
          type="button"
          class="btn-link"
          @click="mode = 'closed'"
        >
          Cancel
        </button>
      </div>
    </div>

    <form
      v-else
      class="safety-panel"
      data-test="report-form"
      @submit.prevent="sendReport"
    >
      <fieldset>
        <legend>Why are you reporting {{ name }}?</legend>
        <label
          v-for="choice in REPORT_REASONS"
          :key="choice.value"
          class="check"
        >
          <input
            v-model="reason"
            type="radio"
            name="reason"
            :value="choice.value"
          >
          {{ choice.label }}
        </label>
      </fieldset>
      <label class="field">
        <span>Anything we should know? (optional)</span>
        <textarea
          v-model="note"
          maxlength="500"
          rows="3"
        />
      </label>
      <p
        v-if="error"
        class="alert alert-error"
        role="alert"
      >
        {{ error }}
      </p>
      <div class="safety-buttons">
        <button
          type="submit"
          class="btn btn-secondary"
          :disabled="busy"
        >
          Send report
        </button>
        <button
          type="button"
          class="btn-link"
          @click="mode = 'closed'"
        >
          Cancel
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.safety-buttons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}

.safety-panel {
  display: grid;
  gap: var(--space-3);
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border-subtle);
}

.safety-panel p {
  margin: 0;
}

textarea {
  font: inherit;
  padding: var(--space-2);
  border: 1px solid var(--color-border);
  border-radius: 8px;
}
</style>
