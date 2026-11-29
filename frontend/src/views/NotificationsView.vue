<script setup lang="ts">
import { onMounted } from 'vue'

import type { AppNotification } from '@/api/types'
import { useNotificationsStore } from '@/stores/notifications'

const notifications = useNotificationsStore()

onMounted(() => notifications.refresh())

/**
 * Plain words and a link for each kind (task 11.7). The links point at the check-in detail
 * page (`/checkins/:id`, task 11.5) and the requests page (`/requests`, task 11.6).
 */
function describe(n: AppNotification): { text: string; to: string | null } {
  const checkin = n.payload.checkin_id ? `/checkins/${n.payload.checkin_id}` : null
  switch (n.kind) {
    case 'new_match':
      return { text: 'Someone new rides at the same time as you.', to: checkin }
    case 'ride_request':
      return { text: 'A rider asked to ride with you.', to: '/requests' }
    case 'request_accepted':
      return { text: 'Your ride request was accepted. Your crew is ready.', to: checkin }
    case 'checkin_cancelled':
      return { text: 'A crew member cancelled their session.', to: checkin }
    case 'session_feedback':
      return { text: 'Did your session happen? Tell us and mark the tricks you landed.', to: '/requests' }
    case 'landing_claimed':
      return {
        text: 'A crew member says they landed the trick of the month. Saw it? Give them a ♥.',
        to: n.payload.checkin_id ? `/checkins/${n.payload.checkin_id}/crew` : null,
      }
    case 'landing_confirmed':
      return {
        text: 'Your crew confirmed your trick of the month. Badge earned!',
        to: '/profile',
      }
    default:
      return { text: 'Something changed in your sessions.', to: null }
  }
}

const timeFormat = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
})

function when(iso: string): string {
  return timeFormat.format(new Date(iso))
}

function open(n: AppNotification): void {
  if (n.read_at === null) void notifications.markRead([n.id]).catch(() => undefined)
}
</script>

<template>
  <div class="page">
    <div class="head">
      <h1>Alerts</h1>
      <button
        v-if="notifications.unreadCount > 0"
        type="button"
        class="btn btn-secondary"
        data-test="mark-all"
        @click="notifications.markRead().catch(() => undefined)"
      >
        Mark all as read
      </button>
    </div>

    <p v-if="!notifications.loaded">
      Loading…
    </p>
    <p
      v-else-if="notifications.items.length === 0"
      class="muted"
    >
      Nothing yet. When someone matches your check-in or asks to ride with you, it shows up here.
    </p>
    <ul
      v-else
      class="list"
    >
      <li
        v-for="n in notifications.items"
        :key="n.id"
        class="card item"
        :class="{ unread: n.read_at === null }"
        data-test="notification"
      >
        <span
          v-if="n.read_at === null"
          class="sr-only"
        >Unread: </span>
        <RouterLink
          v-if="describe(n).to"
          :to="describe(n).to!"
          @click="open(n)"
        >
          {{ describe(n).text }}
        </RouterLink>
        <span v-else>{{ describe(n).text }}</span>
        <time
          class="muted"
          :datetime="n.created_at"
        >{{ when(n.created_at) }}</time>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}

.head h1 {
  margin: 0;
}

.list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: var(--space-3);
}

.item {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-4);
}

/* Unread is shown by a thick border and bold text, not by colour alone. */
.item.unread {
  border-left: 4px solid var(--color-orange);
  font-weight: 600;
}

time {
  font-size: var(--text-sm);
  font-weight: 400;
}
</style>
