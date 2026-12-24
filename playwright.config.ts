import { defineConfig, devices } from '@playwright/test';
import { SITE_URL } from './site.mjs';

const local = `http://127.0.0.1:4321${new URL(SITE_URL).pathname}`;

// Locally, PW_CHROMIUM can point at an already-installed Chromium.
const exe = process.env.PW_CHROMIUM ? { launchOptions: { executablePath: process.env.PW_CHROMIUM } } : {};

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: local, trace: 'off' },
  webServer: {
    command: 'npm run preview -- --host 127.0.0.1 --port 4321',
    url: local,
    reuseExistingServer: true,
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'], ...exe } },
    { name: 'phone', use: { ...devices['Pixel 7'], ...exe } },
    ...(process.env.CI ? [{ name: 'webkit', use: { ...devices['iPhone 14'] } }] : []),
  ],
});
