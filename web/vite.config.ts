import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The site lives under the repository name on GitHub Pages; BASE_PATH overrides it.
export default defineConfig({
  base: process.env.BASE_PATH ?? '/miso-01/',
  plugins: [react()],
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1100 },
  test: { include: ['src/**/*.test.ts'] },
} as Parameters<typeof defineConfig>[0])
