<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'

import { api, errorMessage, fieldErrors } from '@/api/client'
import FormField from '@/components/FormField.vue'

const route = useRoute()
const uid = computed(() => (typeof route.query.uid === 'string' ? route.query.uid : ''))
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token : ''))

const password = ref('')
const done = ref(false)
const error = ref('')
const errors = ref<Record<string, string[]>>({})
const busy = ref(false)

async function submit(): Promise<void> {
  error.value = ''
  errors.value = {}
  busy.value = true
  try {
    await api.post('/auth/password-reset/confirm/', {
      uid: uid.value,
      token: token.value,
      new_password: password.value,
    })
    done.value = true
  } catch (err) {
    errors.value = fieldErrors(err)
    if (!errors.value.new_password) error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h1>Choose a new password</h1>
      <template v-if="done">
        <div
          class="alert alert-success"
          role="status"
        >
          Your password has been changed.
        </div>
        <RouterLink
          to="/login"
          class="btn btn-primary btn-block"
        >
          Log in
        </RouterLink>
      </template>
      <div
        v-else-if="!uid || !token"
        class="alert alert-error"
        role="alert"
      >
        This reset link is incomplete. <RouterLink to="/forgot-password">
          Request a new one
        </RouterLink>.
      </div>
      <template v-else>
        <div
          v-if="error"
          class="alert alert-error"
          role="alert"
        >
          {{ error }}
          <RouterLink to="/forgot-password">
            Request a new link
          </RouterLink>
        </div>
        <form @submit.prevent="submit">
          <FormField
            v-model="password"
            label="New password"
            type="password"
            autocomplete="new-password"
            hint="At least 10 characters."
            :errors="errors.new_password"
            required
          />
          <button
            type="submit"
            class="btn btn-primary btn-block"
            :disabled="busy"
          >
            Save new password
          </button>
        </form>
      </template>
    </div>
  </div>
</template>
