import { createRouter, createWebHistory } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { useProfileStore } from '@/stores/profile'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    requiresAuth?: boolean
    guestOnly?: boolean
    requiresCompleteProfile?: boolean
  }
}

/** Only follow `?next=` to paths inside this app, never to other sites. */
export function safeNext(next: unknown, fallback = '/home'): string {
  if (typeof next !== 'string') return fallback
  if (!next.startsWith('/') || next.startsWith('//') || next.startsWith('/\\')) return fallback
  return next
}

export const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
    {
      path: '/',
      name: 'landing',
      component: () => import('@/views/LandingView.vue'),
      meta: { title: 'Find your crew' },
    },
    {
      path: '/signup',
      name: 'signup',
      component: () => import('@/views/SignupView.vue'),
      meta: { title: 'Sign up', guestOnly: true },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { title: 'Log in', guestOnly: true },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/views/ForgotPasswordView.vue'),
      meta: { title: 'Forgot password' },
    },
    {
      path: '/reset-password',
      name: 'reset-password',
      component: () => import('@/views/ResetPasswordView.vue'),
      meta: { title: 'Choose a new password' },
    },
    {
      path: '/privacy',
      name: 'privacy',
      component: () => import('@/views/PrivacyView.vue'),
      meta: { title: 'Privacy and terms' },
    },
    {
      path: '/onboarding',
      name: 'onboarding',
      component: () => import('@/views/OnboardingView.vue'),
      meta: { title: 'Set up your profile', requiresAuth: true },
    },
    {
      path: '/home',
      name: 'home',
      component: () => import('@/views/HomeView.vue'),
      meta: { title: 'Your day', requiresAuth: true, requiresCompleteProfile: true },
    },
    {
      path: '/checkins/new',
      name: 'checkin-new',
      component: () => import('@/views/CheckInView.vue'),
      meta: { title: 'Check in', requiresAuth: true, requiresCompleteProfile: true },
    },
    {
      path: '/checkins/:id(\\d+)/edit',
      name: 'checkin-edit',
      component: () => import('@/views/CheckInView.vue'),
      meta: { title: 'Edit check-in', requiresAuth: true },
    },
    {
      path: '/checkins/:id(\\d+)',
      name: 'checkin-detail',
      component: () => import('@/views/CheckInDetailView.vue'),
      meta: { title: 'Matches', requiresAuth: true },
    },
    {
      path: '/checkins/:id(\\d+)/crew',
      name: 'checkin-crew',
      component: () => import('@/views/CrewView.vue'),
      meta: { title: 'Your crew', requiresAuth: true },
    },
    {
      path: '/requests',
      name: 'requests',
      component: () => import('@/views/RequestsView.vue'),
      meta: { title: 'Ride requests', requiresAuth: true },
    },
    {
      path: '/profile',
      name: 'profile',
      component: () => import('@/views/ProfileView.vue'),
      meta: { title: 'Your profile', requiresAuth: true },
    },
    {
      path: '/notifications',
      name: 'notifications',
      component: () => import('@/views/NotificationsView.vue'),
      meta: { title: 'Alerts', requiresAuth: true },
    },
    {
      path: '/settings',
      name: 'settings',
      component: () => import('@/views/SettingsView.vue'),
      meta: { title: 'Settings', requiresAuth: true },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
      meta: { title: 'Not found' },
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.ensureLoaded()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login', query: { next: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return { name: 'home' }
  }
  if (to.meta.requiresCompleteProfile) {
    // Requirement 2.3: finish the profile before checking in.
    const profile = await useProfileStore()
      .load()
      .catch(() => null)
    if (profile && !profile.is_complete) return { name: 'onboarding' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · Ghost Riders` : 'Ghost Riders'
})
