<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { errorMessage } from '@/api/client'
import FormField from '@/components/FormField.vue'
import { safeNext } from '@/router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit(): Promise<void> {
  error.value = ''
  busy.value = true
  try {
    await auth.login(email.value, password.value)
    await router.push(safeNext(route.query.next))
  } catch (err) {
    error.value = errorMessage(err)
    password.value = ''
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h1>Welcome back</h1>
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
          required
        />
        <FormField
          v-model="password"
          label="Password"
          type="password"
          autocomplete="current-password"
          required
        />
        <button
          type="submit"
          class="btn btn-primary btn-block"
          :disabled="busy"
        >
          {{ busy ? 'Logging in…' : 'Log in' }}
        </button>
      </form>
      <p class="links">
        <RouterLink to="/forgot-password">
          Forgot your password?
        </RouterLink>
        <span>New here? <RouterLink to="/signup">Sign up</RouterLink></span>
      </p>
    </div>
  </div>
</template>

<style scoped>
.links {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-4) 0 0;
}
</style>
