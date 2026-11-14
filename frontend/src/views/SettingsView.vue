<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { deleteAccount, exportMyData } from '@/api/account'
import { errorMessage, fieldErrors } from '@/api/client'
import { listBlocks, unblock, type BlockedRider } from '@/api/safety'
import FormField from '@/components/FormField.vue'
import { useAuthStore } from '@/stores/auth'

// Task 13.3: blocked riders, export, delete account and the privacy notice
// (Requirements 7.1, 8.2–8.4).

const auth = useAuthStore()
const router = useRouter()

const blocks = ref<BlockedRider[]>([])
const blocksLoaded = ref(false)
const blocksError = ref('')

const exporting = ref(false)
const exportError = ref('')

const confirmingDelete = ref(false)
const password = ref('')
const deleting = ref(false)
const deleteError = ref('')
const passwordErrors = ref<string[]>([])

async function loadBlocks(): Promise<void> {
  blocksError.value = ''
  try {
    blocks.value = await listBlocks()
  } catch (error) {
    blocksError.value = errorMessage(error)
  } finally {
    blocksLoaded.value = true
  }
}

async function removeBlock(block: BlockedRider): Promise<void> {
  blocksError.value = ''
  try {
    await unblock(block.id)
    blocks.value = blocks.value.filter((b) => b.id !== block.id)
  } catch (error) {
    blocksError.value = errorMessage(error)
  }
}

async function downloadExport(): Promise<void> {
  exporting.value = true
  exportError.value = ''
  try {
    const data = await exportMyData()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'ghost-riders-my-data.json'
    document.body.append(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  } catch (error) {
    exportError.value = errorMessage(error)
  } finally {
    exporting.value = false
  }
}

async function confirmDelete(): Promise<void> {
  deleting.value = true
  deleteError.value = ''
  passwordErrors.value = []
  try {
    await deleteAccount(password.value)
    password.value = ''
    auth.clearSession()
    await router.push({ name: 'landing' })
  } catch (error) {
    passwordErrors.value = fieldErrors(error).password ?? []
    if (passwordErrors.value.length === 0) deleteError.value = errorMessage(error)
  } finally {
    deleting.value = false
  }
}

function cancelDelete(): void {
  confirmingDelete.value = false
  password.value = ''
  passwordErrors.value = []
  deleteError.value = ''
}

onMounted(loadBlocks)
</script>

<template>
  <div class="page">
    <h1>Settings</h1>

    <section
      class="card"
      aria-labelledby="blocked-heading"
    >
      <h2 id="blocked-heading">
        Blocked riders
      </h2>
      <p class="muted">
        Blocked riders don't see you in their matches and can't send you ride requests. You don't see
        them either.
      </p>
      <div
        v-if="blocksError"
        class="alert alert-error"
        role="alert"
      >
        {{ blocksError }}
      </div>
      <p v-if="!blocksLoaded">
        Loading…
      </p>
      <p
        v-else-if="blocks.length === 0"
        data-test="no-blocks"
      >
        You haven't blocked anyone.
      </p>
      <ul
        v-else
        class="blocks"
      >
        <li
          v-for="block in blocks"
          :key="block.id"
          data-test="block"
        >
          <span>{{ block.display_name }}</span>
          <button
            type="button"
            class="btn btn-secondary"
            @click="removeBlock(block)"
          >
            Unblock <span class="sr-only">{{ block.display_name }}</span>
          </button>
        </li>
      </ul>
    </section>

    <section
      class="card"
      aria-labelledby="data-heading"
    >
      <h2 id="data-heading">
        Your data
      </h2>
      <p>
        Download everything Ghost Riders stores about you as a JSON file: your account, profile,
        trick goals, check-ins, ride requests, blocks, reports you made and alerts.
      </p>
      <div
        v-if="exportError"
        class="alert alert-error"
        role="alert"
      >
        {{ exportError }}
      </div>
      <button
        type="button"
        class="btn btn-secondary"
        :disabled="exporting"
        data-test="export"
        @click="downloadExport"
      >
        {{ exporting ? 'Preparing…' : 'Download my data' }}
      </button>
      <p class="privacy-link">
        <RouterLink to="/privacy">
          Read the privacy notice
        </RouterLink>
        to see what we store, why and for how long.
      </p>
    </section>

    <section
      class="card danger"
      aria-labelledby="delete-heading"
    >
      <h2 id="delete-heading">
        Delete account
      </h2>
      <p>
        This removes your profile, trick goals, check-ins, ride requests and contact link right away.
        Riders in your crews are told your session is cancelled. It can't be undone.
      </p>
      <button
        v-if="!confirmingDelete"
        type="button"
        class="btn btn-danger"
        data-test="start-delete"
        @click="confirmingDelete = true"
      >
        Delete my account
      </button>
      <form
        v-else
        data-test="delete-form"
        @submit.prevent="confirmDelete"
      >
        <div
          v-if="deleteError"
          class="alert alert-error"
          role="alert"
        >
          {{ deleteError }}
        </div>
        <FormField
          v-model="password"
          label="Your password"
          type="password"
          autocomplete="current-password"
          hint="Type your password to confirm."
          :errors="passwordErrors"
          required
        />
        <div class="actions">
          <button
            type="submit"
            class="btn btn-danger"
            :disabled="deleting || password.length === 0"
          >
            {{ deleting ? 'Deleting…' : 'Delete my account for good' }}
          </button>
          <button
            type="button"
            class="btn btn-secondary"
            @click="cancelDelete"
          >
            Keep my account
          </button>
        </div>
      </form>
    </section>
  </div>
</template>

<style scoped>
.card + .card {
  margin-top: var(--space-5);
}

.blocks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: var(--space-2);
}

.blocks li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
}

.privacy-link {
  margin: var(--space-4) 0 0;
}

.danger {
  border-color: var(--color-danger);
}

/* Red on white text: 6.5:1, meets WCAG AA. */
.btn-danger {
  background: var(--color-danger);
  color: var(--color-on-orange);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}
</style>
