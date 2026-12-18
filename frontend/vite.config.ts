/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// In dev, the Django API runs on :8000 and Vite proxies /api to it, so the
// browser sees a single origin just like in production.
export default defineConfig({
  plugins: [react()],
  server: {
    // Listen on all interfaces so a phone on the same LAN can open http://<lan-ip>:5173.
    host: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
  build: {
    // MapLibre alone is ~1.1 MB minified (~300 kB gzip) and already sits in its own chunk.
    chunkSizeWarningLimit: 1200,
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
