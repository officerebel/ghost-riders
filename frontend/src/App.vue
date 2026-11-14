<script setup lang="ts">
import AppFooter from '@/components/AppFooter.vue'
import AppHeader from '@/components/AppHeader.vue'
</script>

<template>
  <a
    class="skip-link"
    href="#main"
  >Skip to content</a>
  <AppHeader />
  <main
    id="main"
    tabindex="-1"
  >
    <RouterView />
  </main>
  <AppFooter />
</template>

<style>
#app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

main {
  flex: 1;
}

main:focus {
  outline: none;
}

.skip-link {
  position: absolute;
  left: var(--space-4);
  top: -3rem;
  padding: var(--space-2) var(--space-4);
  background: var(--color-orange);
  color: var(--color-on-orange);
  border-radius: 8px;
  z-index: 10;
}

.skip-link:focus {
  top: var(--space-2);
}
</style>
