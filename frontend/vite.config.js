import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // Unit tests (npm test) run in a fake browser (jsdom) with Vitest.
  test: {
    environment: 'jsdom',
    setupFiles: ['src/test/setup.js'],
    restoreMocks: true,
  },
})
