/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// In development the Vue app runs on :5173 and Django on :8000. The proxy keeps both on
// one origin, so session cookies and CSRF work exactly like in production.
// Keep the browser's Host header (changeOrigin: false). Vite's string shorthand would set it to
// localhost:8000, and Django's CSRF check would then reject the localhost:5173 Origin.
const DJANGO = { target: 'http://localhost:8000', changeOrigin: false }

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': DJANGO,
      '/admin': DJANGO,
      '/static': DJANGO,
    },
  },
  build: {
    sourcemap: false,
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.ts'],
  },
})
