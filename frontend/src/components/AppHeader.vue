<script setup lang="ts">
import { useRouter } from 'vue-router'

import GhostLogo from '@/components/GhostLogo.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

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
          Night
        </RouterLink>
        <RouterLink to="/profile">
          Profile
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
  align-items: center;
  gap: var(--space-3);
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
