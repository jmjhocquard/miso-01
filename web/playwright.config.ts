import { defineConfig, devices } from '@playwright/test'

// Local: tests the production build. SITE=https://... tests a published copy instead.
const site = process.env.SITE
const gpu = { args: ['--ignore-gpu-blocklist', ...(process.platform === 'win32' ? ['--use-angle=d3d11'] : ['--enable-unsafe-swiftshader'])] }
const everywhere = /site\.spec|access\.spec/

export default defineConfig({
  testDir: 'tests',
  outputDir: 'test-results',
  // a build server draws in software, which is slow but has to work all the same
  timeout: process.env.CI ? 300_000 : 90_000,
  expect: { timeout: process.env.CI ? 60_000 : 20_000 },
  workers: Number(process.env.WORKERS ?? 2),
  reporter: [['list'], ['json', { outputFile: 'test-results/report.json' }]],
  use: { baseURL: site ?? 'http://127.0.0.1:4173/miso-01/', screenshot: 'only-on-failure' },
  webServer: site ? undefined : { command: 'npm run preview -- --host 127.0.0.1', url: 'http://127.0.0.1:4173/miso-01/', reuseExistingServer: true },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 }, launchOptions: gpu } },
    { name: 'firefox', testMatch: everywhere, use: { ...devices['Desktop Firefox'], viewport: { width: 1440, height: 900 } } },
    { name: 'webkit', testMatch: everywhere, use: { ...devices['Desktop Safari'], viewport: { width: 1440, height: 900 } } },
    // emulated: viewport, touch and user agent of the device, on this computer's hardware
    { name: 'tablet', testMatch: everywhere, use: { ...devices['iPad (gen 7)'], defaultBrowserType: 'chromium', browserName: 'chromium', launchOptions: gpu } },
    { name: 'phone-android', testMatch: everywhere, use: { ...devices['Pixel 7'], launchOptions: gpu } },
    { name: 'phone-iphone', testMatch: everywhere, use: { ...devices['iPhone 14'] } },
  ],
})
