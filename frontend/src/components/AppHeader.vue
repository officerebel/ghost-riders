<script setup lang="ts">
import { onBeforeUnmount, watch } from 'vue'
import { useRouter } from 'vue-router'

import GhostLogo from '@/components/GhostLogo.vue'
import { useAuthStore } from '@/stores/auth'
import { useNotificationsStore } from '@/stores/notifications'

const auth = useAuthStore()
const notifications = useNotificationsStore()
const router = useRouter()

// Task 11.7: poll for notifications while someone is logged in.
watch(
  () => auth.isLoggedIn,
  (loggedIn) => (loggedIn ? notifications.start() : notifications.stop()),
  { immediate: true },
)
onBeforeUnmount(() => notifications.stop())

async function logout(): Promise<void> {
  await auth.logout().catch(() => undefined)
  await router.push({ name: 'landing' })
}
</script>

<template>
  <header class="header">
    <RouterLink
      :to="auth.isLoggedIn ? '/home' : '/'"
      class="brand"
    >
      <GhostLogo class="brand-logo" />
      <span>Ghost Riders</span>
    </RouterLink>
    <nav aria-label="Main">
      <template v-if="auth.isLoggedIn">
        <RouterLink to="/home">
          Day
        </RouterLink>
        <RouterLink to="/requests">
          Requests
        </RouterLink>
        <RouterLink to="/profile">
          Profile
        </RouterLink>
        <RouterLink
          to="/notifications"
          class="alerts-link"
          data-test="alerts-link"
        >
          Alerts
          <span
            v-if="notifications.unreadCount > 0"
            class="badge"
            aria-hidden="true"
          >{{ notifications.unreadCount > 9 ? '9+' : notifications.unreadCount }}</span>
          <span
            v-if="notifications.unreadCount > 0"
            class="sr-only"
          >, {{ notifications.unreadCount }} unread</span>
        </RouterLink>
        <RouterLink to="/settings">
          Settings
        </RouterLink>
        <button
          type="button"
          class="btn-link"
          @click="logout"
        >
          Log out
        </button>
      </template>
      <template v-else-if="auth.loaded">
        <RouterLink to="/login">
          Log in
        </RouterLink>
        <RouterLink
          to="/signup"
          class="btn btn-primary nav-cta"
        >
          Sign up
        </RouterLink>
      </template>
    </nav>
  </header>
</template>

<style scoped>
.header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--color-border-subtle);
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-text);
  font-family: var(--font-display);
  font-weight: 700;
  font-size: var(--text-lg);
  text-decoration: none;
  min-height: var(--tap-size);
}

.brand-logo {
  width: 2rem;
  height: 2rem;
}

nav {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  align-items: center;
  column-gap: var(--space-3);
}

.alerts-link {
  gap: var(--space-1);
}

/* Orange on white text: 5.2:1, meets WCAG AA. */
.badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.4rem;
  height: 1.4rem;
  padding: 0 0.3rem;
  border-radius: 999px;
  background: var(--color-orange);
  color: var(--color-on-orange);
  font-size: 0.8rem;
  font-weight: 700;
  line-height: 1;
}

nav a:not(.btn) {
  display: inline-flex;
  align-items: center;
  min-height: var(--tap-size);
  color: var(--color-text);
  text-decoration: none;
}

nav a.router-link-active:not(.btn) {
  color: var(--color-orange);
  text-decoration: underline;
}

.btn-link {
  min-height: var(--tap-size);
  font: inherit;
  cursor: pointer;
}

.nav-cta {
  padding: 0 var(--space-4);
}

@media (max-width: 400px) {
  .brand span {
    display: none;
  }
}
</style>
