<script setup lang="ts">
// Task 11.6: incoming and outgoing ride requests (Requirements 6.1–6.3). A declined request
// is shown to its sender only as "Not this time".
import { computed, onMounted, ref } from 'vue'

import { errorMessage } from '@/api/client'
import { listRideRequests, respondToRideRequest } from '@/api/sessions'
import type { RideRequest } from '@/api/types'
import RiderCard from '@/components/RiderCard.vue'
import { formatDay } from '@/components/dayTimeline'

const STATUS_LABEL: Record<RideRequest['status'], string> = {
  pending: 'Waiting for an answer',
  accepted: 'Accepted, you are a crew',
  declined: 'You said not this time',
  not_this_time: 'Not this time',
  cancelled: 'Cancelled',
}

const status = ref<'loading' | 'ready' | 'error'>('loading')
const loadError = ref('')
const requests = ref<RideRequest[]>([])
const busy = ref<number | null>(null)
const actionError = ref('')

const incoming = computed(() => requests.value.filter((r) => r.direction === 'incoming'))
const outgoing = computed(() => requests.value.filter((r) => r.direction === 'outgoing'))

async function load(): Promise<void> {
  status.value = 'loading'
  try {
    requests.value = await listRideRequests()
    status.value = 'ready'
  } catch (error) {
    loadError.value = errorMessage(error)
    status.value = 'error'
  }
}

async function act(request: RideRequest, action: 'accept' | 'decline' | 'withdraw'): Promise<void> {
  busy.value = request.id
  actionError.value = ''
  try {
    const updated = await respondToRideRequest(request.id, action)
    requests.value = requests.value.map((r) => (r.id === updated.id ? updated : r))
  } catch (error) {
    actionError.value = errorMessage(error)
    await load()
  } finally {
    busy.value = null
  }
}

const when = (r: RideRequest) => `${formatDay(r.date)}, ${r.overlap_start}–${r.overlap_end}`

onMounted(load)
</script>

<template>
  <div class="page">
    <h1>Ride requests</h1>

    <p v-if="status === 'loading'">
      Loading…
    </p>
    <div
      v-else-if="status === 'error'"
      class="alert alert-error"
      role="alert"
    >
      Couldn't load your requests. {{ loadError }}
    </div>

    <template v-else>
      <div
        v-if="actionError"
        class="alert alert-error"
        role="alert"
      >
        {{ actionError }}
      </div>

      <section aria-labelledby="incoming-heading">
        <h2 id="incoming-heading">
          For you
        </h2>
        <p
          v-if="incoming.length === 0"
          class="muted"
          data-test="no-incoming"
        >
          No requests for you right now.
        </p>
        <ul
          v-else
          class="list"
        >
          <li
            v-for="r in incoming"
            :key="r.id"
            data-test="incoming"
          >
            <RiderCard
              :rider-id="r.other_rider.id"
              :name="r.other_rider.display_name"
              :is-demo="r.other_rider.is_demo"
              :level="r.other_rider.level"
              :styles="r.other_rider.styles"
              :age-band="r.other_rider.age_band"
              :in-crew="r.status === 'accepted'"
              :time-label="when(r)"
            >
              <p
                v-if="r.message"
                class="message"
              >
                “{{ r.message }}”
              </p>
              <template #actions>
                <template v-if="r.status === 'pending'">
                  <button
                    type="button"
                    class="btn btn-primary"
                    :disabled="busy === r.id"
                    data-test="accept"
                    @click="act(r, 'accept')"
                  >
                    Ride together
                  </button>
                  <button
                    type="button"
                    class="btn btn-secondary"
                    :disabled="busy === r.id"
                    data-test="decline"
                    @click="act(r, 'decline')"
                  >
                    Not this time
                  </button>
                </template>
                <template v-else>
                  <span class="state">{{ STATUS_LABEL[r.status] }}</span>
                  <RouterLink
                    v-if="r.status === 'accepted'"
                    :to="`/checkins/${r.my_checkin}/crew`"
                  >
                    See your crew
                  </RouterLink>
                </template>
              </template>
            </RiderCard>
          </li>
        </ul>
      </section>

      <section aria-labelledby="outgoing-heading">
        <h2 id="outgoing-heading">
          Sent by you
        </h2>
        <p
          v-if="outgoing.length === 0"
          class="muted"
          data-test="no-outgoing"
        >
          You haven't asked anyone yet. Open a check-in on your day to see who rides when you do.
        </p>
        <ul
          v-else
          class="list"
        >
          <li
            v-for="r in outgoing"
            :key="r.id"
            data-test="outgoing"
          >
            <RiderCard
              :rider-id="r.other_rider.id"
              :name="r.other_rider.display_name"
              :is-demo="r.other_rider.is_demo"
              :level="r.other_rider.level"
              :styles="r.other_rider.styles"
              :age-band="r.other_rider.age_band"
              :in-crew="r.status === 'accepted'"
              :time-label="when(r)"
            >
              <template #actions>
                <span
                  class="state"
                  data-test="status"
                >{{ STATUS_LABEL[r.status] }}</span>
                <button
                  v-if="r.status === 'pending'"
                  type="button"
                  class="btn-link"
                  :disabled="busy === r.id"
                  data-test="withdraw"
                  @click="act(r, 'withdraw')"
                >
                  Withdraw
                </button>
                <RouterLink
                  v-if="r.status === 'accepted'"
                  :to="`/checkins/${r.my_checkin}/crew`"
                >
                  See your crew
                </RouterLink>
              </template>
            </RiderCard>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
section + section {
  margin-top: var(--space-6, 2rem);
}

.list {
  display: grid;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.message {
  margin: 0;
  font-style: italic;
}

.state {
  font-weight: 600;
}
</style>
