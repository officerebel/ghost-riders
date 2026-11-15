<script setup lang="ts">
import { CONTACT_EMAIL } from '@/contact'
</script>

<template>
  <footer class="footer">
    <p>
      Made by <a
        href="https://luxerebels.com"
        rel="noopener"
      >Luxerebels</a>.
      Not affiliated with or endorsed by SnowWorld or any other venue.
    </p>
    <p>
      Questions? <a :href="`mailto:${CONTACT_EMAIL}`">{{ CONTACT_EMAIL }}</a>
      ·
      <RouterLink to="/privacy">
        Privacy and terms
      </RouterLink>
    </p>
  </footer>
</template>

<style scoped>
.footer {
  padding: var(--space-5) var(--space-4);
  border-top: 1px solid var(--color-border-subtle);
  color: var(--color-muted);
  font-size: var(--text-sm);
  text-align: center;
}

.footer p {
  margin: 0 0 var(--space-2);
}
</style>
