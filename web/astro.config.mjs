import { defineConfig } from 'astro/config'

export default defineConfig({
  site: 'https://jmjhocquard.github.io',
  base: '/miso-01',
  trailingSlash: 'always',
  devToolbar: { enabled: false },
  build: { inlineStylesheets: 'auto', assets: 'a' },
  vite: { build: { target: 'es2022', chunkSizeWarningLimit: 900 } },
})
