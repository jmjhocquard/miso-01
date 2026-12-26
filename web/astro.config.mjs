import { defineConfig } from 'astro/config'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  site: 'https://jmjhocquard.github.io',
  base: '/miso-01',
  trailingSlash: 'always',
  devToolbar: { enabled: false },
  build: { inlineStylesheets: 'auto', assets: 'a' },
  // addresses of earlier versions
  redirects: { '/playground': '/miso-01/studio/', '/process': '/miso-01/' },
  vite: { plugins: [tailwindcss()], build: { target: 'es2022', chunkSizeWarningLimit: 900 } },
})
