// Turn "WhatsApp + phone number" or "Instagram + username" into the https contact link the
// API stores, and back. Riders don't have to know what wa.me or ig.me links look like.

export type ContactApp = 'whatsapp' | 'instagram' | 'other' | 'none'

export interface ContactParts {
  app: ContactApp
  /** Phone number, username or full link, as the rider typed it. */
  value: string
}

const WHATSAPP = /^https:\/\/wa\.me\/(\d+)\/?$/i
const INSTAGRAM = /^https:\/\/(?:ig\.me\/m|(?:www\.)?instagram\.com)\/([\w.]+)\/?$/i
const USERNAME = /^[A-Za-z0-9._]{1,30}$/

export function parseContactLink(link: string): ContactParts {
  const trimmed = link.trim()
  if (!trimmed) return { app: 'none', value: '' }
  const wa = WHATSAPP.exec(trimmed)
  if (wa?.[1]) return { app: 'whatsapp', value: `+${wa[1]}` }
  const ig = INSTAGRAM.exec(trimmed)
  if (ig?.[1]) return { app: 'instagram', value: ig[1] }
  return { app: 'other', value: trimmed }
}

/**
 * Digits in international format for wa.me: "06 1234 5678" (Dutch mobile) becomes
 * "31612345678"; "+31 6 ..." and "0031 6 ..." work too. Null when it can't be a number.
 */
export function whatsappDigits(input: string): string | null {
  let digits = input.trim().replace(/[\s().-]/g, '')
  if (digits.startsWith('+')) digits = digits.slice(1)
  else if (digits.startsWith('00')) digits = digits.slice(2)
  else if (digits.startsWith('0')) digits = `31${digits.slice(1)}`
  return /^\d{8,15}$/.test(digits) ? digits : null
}

export function instagramName(input: string): string | null {
  const name = input.trim().replace(/^@/, '')
  return USERNAME.test(name) ? name : null
}

/** The link to store. When the input isn't valid it is returned as typed, so the server's
 *  https check rejects it with a field error instead of silently clearing the link. */
export function buildContactLink(parts: ContactParts): string {
  switch (parts.app) {
    case 'none':
      return ''
    case 'whatsapp': {
      const digits = whatsappDigits(parts.value)
      return digits ? `https://wa.me/${digits}` : parts.value.trim()
    }
    case 'instagram': {
      const name = instagramName(parts.value)
      // ig.me opens a direct message instead of the profile.
      return name ? `https://ig.me/m/${name}` : parts.value.trim()
    }
    default:
      return parts.value.trim()
  }
}

export function contactProblem(parts: ContactParts): string {
  if (parts.app === 'whatsapp' && parts.value && !whatsappDigits(parts.value)) {
    return 'Type your mobile number, for example 06 1234 5678 or +31 6 1234 5678.'
  }
  if (parts.app === 'instagram' && parts.value && !instagramName(parts.value)) {
    return 'Type your Instagram username, for example @luxerebels.'
  }
  return ''
}
