<script setup lang="ts">
import { ref } from 'vue'

import { api, errorMessage, fieldErrors } from '@/api/client'
import FormField from '@/components/FormField.vue'

const email = ref('')
const sent = ref('')
const error = ref('')
const errors = ref<Record<string, string[]>>({})
const busy = ref(false)

async function submit(): Promise<void> {
  error.value = ''
  errors.value = {}
  busy.value = true
  try {
    const response = await api.post<{ detail: string }>('/auth/password-reset/', { email: email.value })
    sent.value = response.detail
  } catch (err) {
    errors.value = fieldErrors(err)
    if (!errors.value.email) error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h1>Forgot your password?</h1>
      <div
        v-if="sent"
        class="alert alert-success"
        role="status"
      >
        {{ sent }} The link works once and expires in 1 hour.
      </div>
      <template v-else>
        <p class="muted">
          Enter your email and we'll send you a link to choose a new password.
        </p>
        <div
          v-if="error"
          class="alert alert-error"
          role="alert"
        >
          {{ error }}
        </div>
        <form @submit.prevent="submit">
          <FormField
            v-model="email"
            label="Email"
            type="email"
            inputmode="email"
            autocomplete="email"
            :errors="errors.email"
            required
          />
          <button
            type="submit"
            class="btn btn-primary btn-block"
            :disabled="busy"
          >
            Send reset link
          </button>
        </form>
      </template>
      <p class="back">
        <RouterLink to="/login">
          Back to log in
        </RouterLink>
      </p>
    </div>
  </div>
</template>

<style scoped>
.back {
  margin: var(--space-4) 0 0;
  text-align: center;
}
</style>
