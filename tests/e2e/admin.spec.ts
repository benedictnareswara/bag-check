import { test, expect } from '@playwright/test';
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';

// Loads the real admin app with our config.yml. The script normally comes from unpkg; here it is served from
// node_modules so the test runs offline and checks the exact version the page asks for.
const dist = path.resolve('node_modules/@sveltia/cms/dist');
const version = JSON.parse(readFileSync('node_modules/@sveltia/cms/package.json', 'utf8')).version;

test('admin page pins the installed Sveltia CMS version', () => {
  const html = readFileSync('public/admin/index.html', 'utf8');
  expect(html).toContain(`https://unpkg.com/@sveltia/cms@${version}/dist/sveltia-cms.js`);
});

test('admin loads the config without errors and shows sign-in', async ({ page }) => {
  await page.route('https://unpkg.com/@sveltia/cms@*/dist/**', (route) => {
    const rel = new URL(route.request().url()).pathname.replace(/^\/@sveltia\/cms@[^/]+\/dist\//, '');
    const file = path.join(dist, rel);
    if (!file.startsWith(dist) || !existsSync(file)) return route.fulfill({ status: 404 });
    return route.fulfill({
      body: readFileSync(file),
      contentType: file.endsWith('.css') ? 'text/css' : 'text/javascript',
    });
  });
  await page.goto('admin/');
  await expect(page.getByText(/sign in/i).first()).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText(/error in the CMS configuration/i)).toHaveCount(0);
});
