<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { STYLES } from '@/api/choices'
import { api, errorMessage } from '@/api/client'
import type { Style, Trick, TrickGoal, TrickGoalStatus } from '@/api/types'
import { useCatalogStore } from '@/stores/catalog'

const MAX_WORKING_ON = 10

const catalog = useCatalogStore()
const goals = ref<TrickGoal[]>([])
const customName = ref('')
const error = ref('')
const busy = ref(false)
const loaded = ref(false)

const workingOn = computed(() => goals.value.filter((goal) => goal.status === 'working_on'))
const landed = computed(() => goals.value.filter((goal) => goal.status === 'landed'))
const atLimit = computed(() => workingOn.value.length >= MAX_WORKING_ON)

const tricksByStyle = computed(() =>
  STYLES.map((style) => ({
    style,
    tricks: catalog.tricks.filter((trick) => trick.style === style.value),
  })).filter((group) => group.tricks.length > 0),
)

function goalFor(trick: Trick): TrickGoal | undefined {
  return goals.value.find((goal) => goal.trick === trick.id)
}

async function load(): Promise<void> {
  try {
    const [, list] = await Promise.all([
      catalog.loadTricks(),
      api.get<TrickGoal[]>('/trick-goals/'),
    ])
    goals.value = list
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loaded.value = true
  }
}

async function run(action: () => Promise<void>): Promise<void> {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}

function toggleTrick(trick: Trick): Promise<void> {
  return run(async () => {
    const existing = goalFor(trick)
    if (existing) {
      await api.delete(`/trick-goals/${existing.id}/`)
      goals.value = goals.value.filter((goal) => goal.id !== existing.id)
    } else {
      goals.value = [await api.post<TrickGoal>('/trick-goals/', { trick: trick.id }), ...goals.value]
    }
  })
}

function addCustom(): Promise<void> {
  const name = customName.value.trim()
  if (!name) return Promise.resolve()
  return run(async () => {
    goals.value = [await api.post<TrickGoal>('/trick-goals/', { custom_name: name }), ...goals.value]
    customName.value = ''
  })
}

function setStatus(goal: TrickGoal, status: TrickGoalStatus): Promise<void> {
  return run(async () => {
    const updated = await api.patch<TrickGoal>(`/trick-goals/${goal.id}/`, { status })
    goals.value = goals.value.map((item) => (item.id === goal.id ? updated : item))
  })
}

function remove(goal: TrickGoal): Promise<void> {
  return run(async () => {
    await api.delete(`/trick-goals/${goal.id}/`)
    goals.value = goals.value.filter((item) => item.id !== goal.id)
  })
}

function formatDate(iso: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function styleName(style: Style): string {
  return STYLES.find((item) => item.value === style)?.label ?? style
}

onMounted(load)
</script>

<template>
  <div class="trick-goals">
    <p
      class="muted"
      aria-live="polite"
    >
      Working on {{ workingOn.length }} of {{ MAX_WORKING_ON }} tricks.
    </p>
    <div
      v-if="error"
      class="alert alert-error"
      role="alert"
    >
      {{ error }}
    </div>

    <p
      v-if="!loaded"
      class="muted"
    >
      Loading tricks…
    </p>

    <section
      v-for="group in tricksByStyle"
      :key="group.style.value"
      class="group"
    >
      <h3>{{ styleName(group.style.value) }}</h3>
      <div class="chips">
        <button
          v-for="trick in group.tricks"
          :key="trick.id"
          type="button"
          class="chip"
          :aria-pressed="goalFor(trick) !== undefined"
          :disabled="busy || (atLimit && goalFor(trick) === undefined)"
          @click="toggleTrick(trick)"
        >
          {{ trick.name }}
        </button>
      </div>
    </section>

    <form
      class="custom"
      @submit.prevent="addCustom"
    >
      <div class="field">
        <label for="custom-trick">Something else?</label>
        <div class="custom-row">
          <input
            id="custom-trick"
            v-model="customName"
            type="text"
            maxlength="50"
            placeholder="e.g. Wildcat"
            :disabled="atLimit"
          >
          <button
            type="submit"
            class="btn btn-secondary"
            :disabled="busy || atLimit || !customName.trim()"
          >
            Add
          </button>
        </div>
      </div>
    </form>

    <section
      v-if="goals.length"
      class="list"
    >
      <h3>Your goals</h3>
      <ul>
        <li
          v-for="goal in workingOn"
          :key="goal.id"
        >
          <span>{{ goal.name }}</span>
          <span class="actions">
            <button
              type="button"
              class="btn btn-secondary small"
              :disabled="busy"
              @click="setStatus(goal, 'landed')"
            >
              Landed it
            </button>
            <button
              type="button"
              class="btn-link"
              :disabled="busy"
              :aria-label="`Remove ${goal.name}`"
              @click="remove(goal)"
            >
              Remove
            </button>
          </span>
        </li>
        <li
          v-for="goal in landed"
          :key="goal.id"
          class="landed"
        >
          <span>
            <span class="landed-badge">Landed</span> {{ goal.name }}
            <span class="muted">· {{ goal.landed_at ? formatDate(goal.landed_at) : '' }}</span>
          </span>
          <span class="actions">
            <button
              type="button"
              class="btn-link"
              :disabled="busy || atLimit"
              @click="setStatus(goal, 'working_on')"
            >
              Still working on it
            </button>
          </span>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.group {
  margin-bottom: var(--space-5);
}

.group h3 {
  font-size: var(--text-base);
  color: var(--color-muted);
}

.custom-row {
  display: flex;
  gap: var(--space-2);
}

.custom-row input {
  flex: 1;
  min-width: 0;
}

.list ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.list li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-3) 0;
  border-bottom: 1px solid var(--color-border-subtle);
}

.actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.small {
  min-height: 36px;
  padding: 0 var(--space-3);
  font-size: var(--text-sm);
}

.btn-link {
  min-height: var(--tap-size);
  font: inherit;
  cursor: pointer;
}

.landed-badge {
  display: inline-block;
  padding: 0 var(--space-2);
  border-radius: var(--radius-pill);
  background: var(--color-success);
  color: var(--color-bg);
  font-size: var(--text-sm);
  font-weight: 700;
}

.chip:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>
