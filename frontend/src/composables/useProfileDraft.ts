import { onMounted, ref } from 'vue'

import { errorMessage, fieldErrors } from '@/api/client'
import type { ProfileUpdate, Venue } from '@/api/types'
import type { ProfileDraft } from '@/components/ProfileFields.vue'
import { useCatalogStore } from '@/stores/catalog'
import { useProfileStore } from '@/stores/profile'

/** Loads the rider's profile into an editable draft and saves (part of) it. */
export function useProfileDraft() {
  const profiles = useProfileStore()
  const catalog = useCatalogStore()

  const draft = ref<ProfileDraft>({
    home_venue: null,
    level: null,
    styles: [],
    age_band: '',
    bio: '',
    contact_link: '',
  })
  const venues = ref<Venue[]>([])
  const errors = ref<Record<string, string[]>>({})
  const error = ref('')
  const loading = ref(true)
  const saving = ref(false)

  onMounted(async () => {
    try {
      const [profile, venueList] = await Promise.all([profiles.load(true), catalog.loadVenues()])
      venues.value = venueList
      draft.value = {
        home_venue: profile.home_venue,
        level: profile.level,
        styles: [...profile.styles],
        age_band: profile.age_band,
        bio: profile.bio,
        contact_link: profile.contact_link,
      }
    } catch (err) {
      error.value = errorMessage(err)
    } finally {
      loading.value = false
    }
  })

  async function save(fields: Array<keyof ProfileDraft>): Promise<boolean> {
    errors.value = {}
    error.value = ''
    saving.value = true
    const changes: ProfileUpdate = {}
    for (const field of fields) {
      Object.assign(changes, { [field]: draft.value[field] })
    }
    try {
      await profiles.update(changes)
      return true
    } catch (err) {
      errors.value = fieldErrors(err)
      if (!Object.keys(errors.value).length) error.value = errorMessage(err)
      return false
    } finally {
      saving.value = false
    }
  }

  return { draft, venues, errors, error, loading, saving, save, profiles }
}
