<script setup lang="ts">
import { CONTACT_EMAIL } from '@/contact'
</script>

<template>
  <div class="page prose">
    <h1>Privacy and terms</h1>
    <p class="muted">
      Version 2026-11-30. Ghost Riders is run by Luxerebels, a company registered in the
      Netherlands. Questions about your data or this app?
      Email <a :href="`mailto:${CONTACT_EMAIL}`">{{ CONTACT_EMAIL }}</a>.
    </p>

    <h2>What we store</h2>
    <ul>
      <li>Your email address and password (stored as a secure hash), to log you in.</li>
      <li>Your display name, home venue, level, styles, age range, bio and trick goals, to match you with other riders.</li>
      <li>Your check-ins (venue, date and time), to find riders who overlap with you.</li>
      <li>Your contact link, which is only shown to riders whose ride request you accepted (or who accepted yours).</li>
      <li>When you confirmed you are 18 or older and accepted these terms.</li>
    </ul>
    <p>
      We never ask for your date of birth, location, photos or phone contacts.
      There are no analytics, advertising or tracking cookies. The only cookies keep you logged
      in and protect forms against forgery.
    </p>

    <h2>Who can see what</h2>
    <p>
      Other riders see your display name, level, styles, age range, trick goals and when you're
      riding. They never see your email address. Your contact link stays hidden until a ride
      request between you is accepted.
    </p>

    <h2>Where and how long</h2>
    <p>
      All data is stored on servers in the EU (Hetzner, Germany or Finland). When you delete your
      account, your profile, goals, check-ins and requests are removed straight away, and your
      account itself within 30 days. Data linked to an open safety report is kept until that report
      is handled.
    </p>

    <h2>Your rights</h2>
    <p>
      You can download all your data or delete your account at any time in
      <RouterLink to="/settings">Settings</RouterLink>. Under the GDPR you can also ask us to
      correct your data or object to how we use it by emailing
      <a :href="`mailto:${CONTACT_EMAIL}`">{{ CONTACT_EMAIL }}</a>, and you can complain to the
      Dutch Data Protection Authority (Autoriteit Persoonsgegevens).
    </p>

    <h2>Riding together</h2>
    <ul>
      <li>Ghost Riders is for adults (18+) only.</li>
      <li>You meet other riders at your own risk. Meet in public places, such as the lift base, and tell a friend where you are.</li>
      <li>Follow the venue's rules. Ghost Riders is not a ski school and riders are not instructors.</li>
      <li>Harassment, fake profiles and unsafe behaviour lead to suspension. Use block and report if something feels wrong.</li>
    </ul>
    <p>
      Ghost Riders is not affiliated with or endorsed by SnowWorld or any other venue.
    </p>
  </div>
</template>

<style scoped>
.prose h2 {
  margin-top: var(--space-6);
}

.prose ul {
  padding-left: var(--space-5);
  margin: 0 0 var(--space-4);
}

.prose li {
  margin-bottom: var(--space-2);
}
</style>
