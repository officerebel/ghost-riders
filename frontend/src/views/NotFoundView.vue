<script setup lang="ts">
import GhostLogo from '@/components/GhostLogo.vue'
</script>

<template>
  <div class="page center">
    <GhostLogo class="ghost" />
    <h1>Nobody here</h1>
    <p class="muted">
      This page vanished like a ghost after last lift.
    </p>
    <RouterLink
      to="/"
      class="btn btn-secondary"
    >
      Back to the start
    </RouterLink>
  </div>
</template>

<style scoped>
.center {
  text-align: center;
}

.ghost {
  width: 5rem;
  height: 5rem;
  opacity: 0.4;
}
</style>
