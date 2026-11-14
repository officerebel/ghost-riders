<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'

import { errorMessage, fieldErrors } from '@/api/client'
import FormField from '@/components/FormField.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const form = reactive({
  email: '',
  password: '',
  display_name: '',
  adult_confirmed: false,
  terms_accepted: false,
})
const errors = ref<Record<string, string[]>>({})
const error = ref('')
const busy = ref(false)

async function submit(): Promise<void> {
  errors.value = {}
  error.value = ''
  if (!form.adult_confirmed) errors.value.adult_confirmed = ['You must be 18 or older to join.']
  if (!form.terms_accepted) errors.value.terms_accepted = ['Please accept the privacy notice and terms.']
  if (Object.keys(errors.value).length) return

  busy.value = true
  try {
    await auth.signup({ ...form })
    await router.push({ name: 'onboarding' })
  } catch (err) {
    errors.value = fieldErrors(err)
    if (!Object.keys(errors.value).length) error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="card">
      <h1>Join the crew</h1>
      <p class="muted">
        Takes a minute. You'll set up your riding profile next.
      </p>
      <div
        v-if="error"
        class="alert alert-error"
        role="alert"
      >
        {{ error }}
      </div>
      <form
        novalidate
        @submit.prevent="submit"
      >
        <FormField
          v-model="form.display_name"
          label="Display name"
          autocomplete="nickname"
          hint="Other riders see this name."
          :maxlength="30"
          :errors="errors.display_name"
          required
        />
        <FormField
          v-model="form.email"
          label="Email"
          type="email"
          inputmode="email"
          autocomplete="email"
          hint="Never shown to other riders."
          :errors="errors.email"
          required
        />
        <FormField
          v-model="form.password"
          label="Password"
          type="password"
          autocomplete="new-password"
          hint="At least 10 characters."
          :errors="errors.password"
          required
        />

        <div class="check">
          <input
            id="adult"
            v-model="form.adult_confirmed"
            type="checkbox"
            :aria-invalid="errors.adult_confirmed ? 'true' : undefined"
            aria-describedby="adult-error"
          >
          <label for="adult">I am 18 or older.</label>
        </div>
        <p
          v-if="errors.adult_confirmed"
          id="adult-error"
          class="field-error check-error"
        >
          {{ errors.adult_confirmed.join(' ') }}
        </p>

        <div class="check">
          <input
            id="terms"
            v-model="form.terms_accepted"
            type="checkbox"
            :aria-invalid="errors.terms_accepted ? 'true' : undefined"
            aria-describedby="terms-error"
          >
          <label for="terms">
            I accept the
            <RouterLink
              to="/privacy"
              target="_blank"
            >privacy notice and terms</RouterLink>.
          </label>
        </div>
        <p
          v-if="errors.terms_accepted"
          id="terms-error"
          class="field-error check-error"
        >
          {{ errors.terms_accepted.join(' ') }}
        </p>

        <button
          type="submit"
          class="btn btn-primary btn-block"
          :disabled="busy"
        >
          {{ busy ? 'Creating account…' : 'Create account' }}
        </button>
      </form>
      <p class="switch">
        Already riding with us? <RouterLink to="/login">
          Log in
        </RouterLink>
      </p>
    </div>
  </div>
</template>

<style scoped>
.check-error {
  margin: calc(-1 * var(--space-3)) 0 var(--space-4) calc(1.25rem + var(--space-3));
}

.switch {
  margin: var(--space-4) 0 0;
  text-align: center;
}
</style>
