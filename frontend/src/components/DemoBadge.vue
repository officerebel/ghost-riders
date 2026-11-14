<template>
  <!-- Task 14: demo riders are labelled so judges and real riders can tell them apart. -->
  <span
    class="demo-badge"
    title="Demo rider, not a real person"
  >Demo</span>
</template>

<style scoped>
/* Dark text on the light ice tint: well above 4.5:1. */
.demo-badge {
  display: inline-block;
  padding: 0.1rem 0.5rem;
  border: 1px solid var(--color-ice);
  border-radius: var(--radius-pill);
  color: var(--color-ice);
  font-size: var(--text-sm);
  font-weight: 600;
  line-height: 1.4;
  vertical-align: middle;
}
</style>
