<script setup lang="ts">
import GhostLogo from '@/components/GhostLogo.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
</script>

<template>
  <div class="page landing">
    <section class="hero">
      <GhostLogo class="hero-ghost" />
      <h1>Stop riding alone.</h1>
      <p class="pitch">
        AI can teach you a trick. It can't ride the lift with you.
      </p>
      <p class="muted">
        Ghost Riders shows who else is riding SnowWorld when you are, at your level,
        working on the same tricks. Say hi, ride together, land it.
      </p>
      <RouterLink
        v-if="!auth.isLoggedIn"
        to="/signup"
        class="btn btn-primary"
      >
        Find your crew
      </RouterLink>
      <RouterLink
        v-else
        to="/home"
        class="btn btn-primary"
      >
        Go to your night
      </RouterLink>
    </section>

    <section
      class="steps"
      aria-labelledby="how-title"
    >
      <h2 id="how-title">
        How it works
      </h2>
      <ol>
        <li class="card">
          <strong>Tell us how you ride.</strong>
          <span class="muted">Level, style and the tricks you're working on.</span>
        </li>
        <li class="card">
          <strong>Check in.</strong>
          <span class="muted">Pick the venue and the time you'll be on the slope.</span>
        </li>
        <li class="card">
          <strong>Meet your crew.</strong>
          <span class="muted">
            See riders who overlap with you. Contact details are only shared when you both say yes.
          </span>
        </li>
      </ol>
    </section>
  </div>
</template>

<style scoped>
.hero {
  text-align: center;
  padding: var(--space-6) 0;
}

.hero-ghost {
  width: 6rem;
  height: 6rem;
  margin-bottom: var(--space-4);
  filter: drop-shadow(var(--shadow-glow));
}

.pitch {
  font-size: var(--text-lg);
  color: var(--color-ice);
}

@media (prefers-reduced-motion: no-preference) {
  .hero-ghost {
    animation: float 4s ease-in-out infinite;
  }
}

@keyframes float {
  0%,
  100% {
    transform: translateY(0);
  }

  50% {
    transform: translateY(-8px);
  }
}

.steps ol {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: var(--space-3);
  counter-reset: step;
}

.steps li {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding-left: var(--space-8);
  position: relative;
  counter-increment: step;
}

.steps li::before {
  content: counter(step);
  position: absolute;
  left: var(--space-5);
  top: var(--space-5);
  color: var(--color-orange);
  font-weight: 700;
  font-size: var(--text-lg);
}
</style>
