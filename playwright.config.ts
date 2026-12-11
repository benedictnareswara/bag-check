import { defineConfig, devices } from '@playwright/test';

// Locally, PW_CHROMIUM can point at an already-installed Chromium.
const exe = process.env.PW_CHROMIUM ? { launchOptions: { executablePath: process.env.PW_CHROMIUM } } : {};

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: 'http://127.0.0.1:4321/bag-check/', trace: 'off' },
  webServer: {
    command: 'npm run preview -- --host 127.0.0.1 --port 4321',
    url: 'http://127.0.0.1:4321/bag-check/',
    reuseExistingServer: true,
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], ...exe } },
    { name: 'phone', use: { ...devices['Pixel 7'], ...exe } },
    ...(process.env.CI ? [{ name: 'webkit', use: { ...devices['iPhone 14'] } }] : []),
  ],
});
