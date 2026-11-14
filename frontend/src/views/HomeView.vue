<script setup lang="ts">
import GhostLogo from '@/components/GhostLogo.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <div class="page">
    <h1>Hey {{ auth.me?.display_name }}</h1>
    <div class="card empty">
      <GhostLogo class="ghost" />
      <p>
        Your profile is ready. Checking in and finding riders for tonight arrive in the next
        update.
      </p>
      <RouterLink
        to="/profile"
        class="btn btn-secondary"
      >
        Edit profile and trick goals
      </RouterLink>
    </div>
  </div>
</template>

<style scoped>
.empty {
  text-align: center;
}

.ghost {
  width: 4rem;
  height: 4rem;
  opacity: 0.4;
}

@media (prefers-reduced-motion: no-preference) {
  .ghost {
    animation: float 4s ease-in-out infinite;
  }
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-6px);
  }
}
</style>
