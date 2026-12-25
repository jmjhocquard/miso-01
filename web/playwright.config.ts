import { defineConfig, devices } from '@playwright/test'

// Local: tests the production build. SITE=https://... tests a published copy instead.
const site = process.env.SITE
const local = 'http://127.0.0.1:4173/miso-01/'
// SOFT=1 draws on the processor, for a computer whose graphics card is busy with other work
const soft = !!process.env.SOFT || process.platform !== 'win32'
const card = { args: soft ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-gpu-compositing'] : ['--ignore-gpu-blocklist', '--use-angle=d3d11'] }

export default defineConfig({
  testDir: 'e2e',
  testMatch: '*.e2e.ts',
  outputDir: 'test-results',
  // a build server draws in software: slow, but it has to work all the same
  timeout: process.env.CI || soft ? 300_000 : 90_000,
  expect: { timeout: process.env.CI || soft ? 60_000 : 15_000 },
  workers: Number(process.env.WORKERS ?? 1),
  reporter: [['list'], ['json', { outputFile: 'test-results/report.json' }]],
  use: { baseURL: site ?? local, screenshot: 'only-on-failure' },
  webServer: site ? undefined : { command: 'npm run preview -- --host 127.0.0.1', url: local, reuseExistingServer: true },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1440, height: 900 }, launchOptions: card } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'], viewport: { width: 1440, height: 900 }, launchOptions: soft ? { firefoxUserPrefs: { 'webgl.angle.force-warp': true, 'gfx.webrender.software': true, 'webgl.force-enabled': true } } : {} } },
    { name: 'webkit', use: { ...devices['Desktop Safari'], viewport: { width: 1440, height: 900 } } },
    // emulated: window, touch and user agent of the device on this computer's hardware. Not a test on the device
    { name: 'phone-android', use: { ...devices['Pixel 7'], launchOptions: card } },
    { name: 'phone-iphone', use: { ...devices['iPhone 14'] } },
  ],
})
