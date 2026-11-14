<script setup lang="ts">
// Requirement 7.5: safety tips before the rider's first ride request. The server records
// that they saw them when the request is sent with `safety_tips_accepted: true`.
import { onMounted, ref } from 'vue'

const emit = defineEmits<{ accept: []; cancel: [] }>()
const dialog = ref<HTMLDialogElement | null>(null)

onMounted(() => dialog.value?.showModal())

function close(accepted: boolean): void {
  dialog.value?.close()
  if (accepted) emit('accept')
  else emit('cancel')
}
</script>

<template>
  <dialog
    ref="dialog"
    class="tips"
    aria-labelledby="tips-title"
    @cancel.prevent="close(false)"
  >
    <h2 id="tips-title">
      Before you ride with someone new
    </h2>
    <ul>
      <li>Meet at the lift base or another busy spot inside the venue.</li>
      <li>Tell a friend who you're meeting and when.</li>
      <li>Ride at your own level. Saying no is always fine.</li>
      <li>Keep chat in the app you chose. Don't share more than you want to.</li>
      <li>If something feels off, block or report the rider. We review every report.</li>
    </ul>
    <div class="tips-actions">
      <button
        type="button"
        class="btn btn-primary"
        data-test="tips-accept"
        @click="close(true)"
      >
        Got it, send my request
      </button>
      <button
        type="button"
        class="btn btn-secondary"
        @click="close(false)"
      >
        Not now
      </button>
    </div>
  </dialog>
</template>

<style scoped>
.tips {
  max-width: min(32rem, calc(100vw - 2rem));
  padding: var(--space-5);
  border: 1px solid var(--color-border-subtle);
  border-radius: var(--radius);
  background: var(--color-surface);
  color: var(--color-text);
}

.tips::backdrop {
  background: rgb(15 23 42 / 50%);
}

.tips ul {
  padding-left: 1.2rem;
}

.tips li + li {
  margin-top: var(--space-2);
}

.tips-actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
</style>
