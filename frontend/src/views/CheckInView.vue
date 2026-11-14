<script setup lang="ts">
// Create or edit a check-in (Requirements 4.1–4.5): venue, date and local start and end
// times. The API converts the local times with the venue's time zone, so the browser only
// sends what the rider typed. The server makes the final call on the date window, the
// 30-minute rule and overlaps; quick checks here use the same wording.
// Ownership is checked by the server: another rider's check-in comes back as 404.
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { ApiError, errorMessage, fieldErrors } from '@/api/client'
import { cancelCheckIn, createCheckIn, getCheckIn, updateCheckIn } from '@/api/sessions'
import type { CheckIn, CheckInInput, Venue } from '@/api/types'
import ChoiceChips from '@/components/ChoiceChips.vue'
import FormField from '@/components/FormField.vue'
import GhostLogo from '@/components/GhostLogo.vue'
import { formatDay } from '@/components/dayTimeline'
import { useCatalogStore } from '@/stores/catalog'
import { useFlashStore } from '@/stores/flash'
import { useProfileStore } from '@/stores/profile'

import {
  type CheckInErrors,
  type CheckInField,
  MAX_DAYS_AHEAD,
  addDays,
  validateCheckIn,
  venueToday,
} from './checkInForm'

type PageState =
  | { status: 'loading' }
  | { status: 'ready' }
  | { status: 'error'; message: string }
  | { status: 'missing' }
  | { status: 'forbidden' }
  | { status: 'locked'; message: string }

const FIELDS: CheckInField[] = ['venue', 'date', 'start_time', 'end_time']
const DEFAULT_ZONE = 'Europe/Amsterdam'

const route = useRoute()
const router = useRouter()
const catalog = useCatalogStore()
const profiles = useProfileStore()
const flash = useFlashStore()

const checkInId = computed(() => (route.params.id ? Number(route.params.id) : null))
const isEdit = computed(() => checkInId.value !== null)

const state = ref<PageState>({ status: 'loading' })
const venues = ref<Venue[]>([])
const original = ref<CheckIn | null>(null)
const form = reactive<CheckInInput>({ venue: '', date: '', start_time: '', end_time: '' })
const errors = ref<CheckInErrors>({})
const formError = ref('')
const saving = ref(false)

const confirmingCancel = ref(false)
const cancelling = ref(false)
const cancelError = ref('')

const formEl = ref<HTMLFormElement | null>(null)
const formErrorEl = ref<HTMLElement | null>(null)
const keepButton = ref<HTMLButtonElement | null>(null)
const cancelButton = ref<HTMLButtonElement | null>(null)

const venue = computed(() => venues.value.find((v) => v.slug === form.venue) ?? null)
const today = computed(() => venueToday(venue.value?.timezone ?? DEFAULT_ZONE))
const lastDay = computed(() => addDays(today.value, MAX_DAYS_AHEAD))
const venueChoices = computed(() => venues.value.map((v) => ({ value: v.slug, label: v.name })))
const timeHint = computed(() =>
  venue.value ? `Local time at ${venue.value.name}.` : 'Local time at the venue.',
)

const sessionLabel = computed(() => {
  const c = original.value
  return c ? `${formatDay(c.date)}, ${c.start_time}–${c.end_time} at ${c.venue.name}` : ''
})

// A changed field gets a fresh chance: drop its old error once the rider edits it.
for (const field of FIELDS) {
  watch(
    () => form[field],
    () => {
      if (errors.value[field]) {
        const rest = { ...errors.value }
        delete rest[field]
        errors.value = rest
      }
    },
  )
}

async function load(): Promise<void> {
  state.value = { status: 'loading' }
  original.value = null
  errors.value = {}
  formError.value = ''
  confirmingCancel.value = false
  cancelError.value = ''
  try {
    if (checkInId.value === null) {
      const [venueList, profile] = await Promise.all([catalog.loadVenues(), profiles.load()])
      venues.value = venueList
      const home = venueList.find((v) => v.slug === profile.home_venue) ?? venueList[0]
      form.venue = home?.slug ?? ''
      form.date = venueToday(home?.timezone ?? DEFAULT_ZONE)
      state.value = { status: 'ready' }
      return
    }

    const [venueList, checkIn] = await Promise.all([
      catalog.loadVenues(),
      getCheckIn(checkInId.value),
    ])
    // Keep the check-in's own venue selectable, even if it is no longer listed.
    venues.value = venueList.some((v) => v.slug === checkIn.venue.slug)
      ? venueList
      : [...venueList, checkIn.venue]
    original.value = checkIn
    Object.assign(form, {
      venue: checkIn.venue.slug,
      date: checkIn.date,
      start_time: checkIn.start_time,
      end_time: checkIn.end_time,
    })
    if (checkIn.status === 'cancelled') {
      state.value = { status: 'locked', message: 'This check-in was cancelled.' }
    } else if (Date.parse(checkIn.end_at) <= Date.now()) {
      state.value = { status: 'locked', message: 'This session has ended.' }
    } else {
      state.value = { status: 'ready' }
    }
  } catch (err) {
    state.value = pageStateFor(err)
  }
}

function pageStateFor(err: unknown): PageState {
  if (err instanceof ApiError && err.status === 404) return { status: 'missing' }
  if (err instanceof ApiError && err.status === 403) return { status: 'forbidden' }
  return { status: 'error', message: errorMessage(err) }
}

/** Move focus to the first field with an error, or to the form message if no field has one. */
async function focusFirstError(): Promise<void> {
  await nextTick()
  const invalid = formEl.value?.querySelector<HTMLElement>('[aria-invalid="true"]')
  // The venue chips mark their group as invalid; focus the first chip inside it.
  const target = invalid?.matches('input, button, select, textarea')
    ? invalid
    : (invalid?.querySelector<HTMLElement>('button') ?? formErrorEl.value)
  target?.focus()
}

function showApiError(err: unknown): void {
  if (err instanceof ApiError && err.status === 409) {
    // Requirement 4.4: the overlap is about the times, so show it next to them.
    errors.value = { start_time: [err.message] }
    return
  }
  if (err instanceof ApiError && err.status === 404) {
    state.value = { status: 'missing' }
    return
  }
  if (err instanceof ApiError && err.status === 403) {
    formError.value = "You can't change this check-in."
    return
  }
  const fields = fieldErrors(err)
  const known: CheckInErrors = {}
  for (const field of FIELDS) {
    if (fields[field]?.length) known[field] = fields[field]
  }
  errors.value = known
  // Errors without a field of their own (such as "Only upcoming check-ins can be changed.")
  // go above the form.
  const unplaced = Object.keys(fields).some((key) => !FIELDS.includes(key as CheckInField))
  if (!Object.keys(known).length || unplaced) formError.value = errorMessage(err)
}

async function submit(): Promise<void> {
  if (saving.value) return
  formError.value = ''
  errors.value = validateCheckIn(form, today.value)
  if (Object.keys(errors.value).length) {
    await focusFirstError()
    return
  }

  saving.value = true
  const input: CheckInInput = { ...form }
  try {
    const saved =
      checkInId.value === null
        ? await createCheckIn(input)
        : await updateCheckIn(checkInId.value, input)
    flash.show(
      isEdit.value
        ? 'Check-in updated.'
        : `You're checked in for ${formatDay(saved.date)}, ${saved.start_time}–${saved.end_time}.`,
    )
    await router.push({ name: 'home' })
  } catch (err) {
    showApiError(err)
    if (state.value.status === 'ready') await focusFirstError()
  } finally {
    saving.value = false
  }
}

async function askCancel(): Promise<void> {
  cancelError.value = ''
  confirmingCancel.value = true
  await nextTick()
  keepButton.value?.focus()
}

async function keepCheckIn(): Promise<void> {
  confirmingCancel.value = false
  await nextTick()
  cancelButton.value?.focus()
}

async function confirmCancel(): Promise<void> {
  if (checkInId.value === null || cancelling.value) return
  cancelling.value = true
  cancelError.value = ''
  try {
    await cancelCheckIn(checkInId.value)
    flash.show('Check-in cancelled.')
    await router.push({ name: 'home' })
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      state.value = { status: 'missing' }
    } else {
      cancelError.value =
        err instanceof ApiError && err.status === 403
          ? "You can't cancel this check-in."
          : errorMessage(err)
    }
  } finally {
    cancelling.value = false
  }
}

onMounted(load)
// The create and edit routes share this component, so Vue Router may reuse it between them.
watch(checkInId, load)
</script>

<template>
  <div class="page">
    <RouterLink
      to="/home"
      class="back"
    >
      Back to your day
    </RouterLink>
    <h1>{{ isEdit ? 'Edit check-in' : 'Check in' }}</h1>

    <p
      v-if="state.status === 'loading'"
      class="card muted"
      aria-busy="true"
    >
      Loading…
    </p>

    <div
      v-else-if="state.status === 'error'"
      class="alert alert-error load-error"
      role="alert"
    >
      <p>{{ state.message }}</p>
      <button
        type="button"
        class="btn btn-secondary"
        @click="load"
      >
        Try again
      </button>
    </div>

    <div
      v-else-if="state.status === 'missing' || state.status === 'forbidden'"
      class="card gone"
      role="status"
    >
      <GhostLogo class="gone-ghost" />
      <p v-if="state.status === 'missing'">
        We couldn't find that check-in. It may be gone, or it belongs to another rider.
      </p>
      <p v-else>
        You can't open this check-in.
      </p>
      <RouterLink
        to="/home"
        class="btn btn-secondary"
      >
        Back to your day
      </RouterLink>
    </div>

    <div
      v-else-if="state.status === 'locked'"
      class="card gone"
      role="status"
    >
      <p>
        <strong>{{ state.message }}</strong>
        {{ sessionLabel }}. Only upcoming check-ins can be changed.
      </p>
      <RouterLink
        to="/checkins/new"
        class="btn btn-primary"
      >
        Check in again
      </RouterLink>
    </div>

    <template v-else>
      <p
        v-if="!isEdit"
        class="muted"
      >
        Tell other riders when you'll be on the slope. You can check in for today or up to
        {{ MAX_DAYS_AHEAD }} days ahead.
      </p>

      <form
        ref="formEl"
        class="card"
        novalidate
        @submit.prevent="submit"
      >
        <div
          v-if="formError"
          ref="formErrorEl"
          class="alert alert-error form-error"
          role="alert"
          tabindex="-1"
        >
          {{ formError }}
          <RouterLink
            v-if="formError.startsWith('Finish your profile')"
            to="/profile"
          >
            Go to your profile
          </RouterLink>
        </div>

        <ChoiceChips
          v-model="form.venue"
          label="Venue"
          :choices="venueChoices"
          :errors="errors.venue"
        />

        <FormField
          v-model="form.date"
          label="Date"
          type="date"
          :min="today"
          :max="lastDay"
          :hint="`Today or up to ${MAX_DAYS_AHEAD} days ahead.`"
          :errors="errors.date"
          required
        />

        <div class="times">
          <FormField
            v-model="form.start_time"
            label="Start time"
            type="time"
            :hint="timeHint"
            :errors="errors.start_time"
            required
          />
          <FormField
            v-model="form.end_time"
            label="End time"
            type="time"
            hint="At least 30 minutes after the start."
            :errors="errors.end_time"
            required
          />
        </div>

        <button
          type="submit"
          class="btn btn-primary btn-block"
          :disabled="saving"
        >
          {{ saving ? 'Saving…' : isEdit ? 'Save changes' : 'Check in' }}
        </button>
      </form>

      <section
        v-if="isEdit"
        class="card cancel"
        aria-labelledby="cancel-title"
      >
        <h2 id="cancel-title">
          Not riding after all?
        </h2>
        <p class="muted">
          Cancelling also cancels this session's ride requests, and anyone in your crew gets a
          heads-up.
        </p>
        <div
          v-if="cancelError"
          class="alert alert-error"
          role="alert"
        >
          {{ cancelError }}
        </div>
        <button
          v-if="!confirmingCancel"
          ref="cancelButton"
          type="button"
          class="btn btn-secondary"
          @click="askCancel"
        >
          Cancel check-in
        </button>
        <div
          v-else
          class="confirm"
          role="group"
          aria-labelledby="confirm-question"
        >
          <p id="confirm-question">
            Cancel {{ sessionLabel }}?
          </p>
          <div class="confirm-actions">
            <button
              type="button"
              class="btn btn-danger"
              :disabled="cancelling"
              @click="confirmCancel"
            >
              {{ cancelling ? 'Cancelling…' : 'Yes, cancel it' }}
            </button>
            <button
              ref="keepButton"
              type="button"
              class="btn btn-secondary"
              :disabled="cancelling"
              @click="keepCheckIn"
            >
              Keep it
            </button>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap-size);
  margin-bottom: var(--space-2);
}

.form-error a {
  margin-left: var(--space-2);
}

/* Side by side from about 400 px; stacked on the narrowest phones. */
.times {
  display: grid;
  gap: 0 var(--space-4);
}

@media (min-width: 25rem) {
  .times {
    grid-template-columns: 1fr 1fr;
  }
}

.load-error {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.load-error p {
  margin: 0;
}

.gone {
  text-align: center;
}

.gone-ghost {
  width: 4rem;
  height: 4rem;
  opacity: 0.4;
}

.cancel {
  margin-top: var(--space-5);
}

.confirm p {
  font-weight: 600;
}

.confirm-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

/* White on --color-danger is 6.5:1. */
.btn-danger {
  background: var(--color-danger);
  color: var(--color-on-orange);
}
</style>
