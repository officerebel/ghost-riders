import { defineStore } from 'pinia'
import { ref } from 'vue'

/** A one-off confirmation ("Check-in saved.") shown on the next page the rider lands on. */
export const useFlashStore = defineStore('flash', () => {
  const message = ref('')

  function show(text: string): void {
    message.value = text
  }

  /** Read the message once and clear it, so it isn't shown again on the next visit. */
  function take(): string {
    const text = message.value
    message.value = ''
    return text
  }

  return { message, show, take }
})
