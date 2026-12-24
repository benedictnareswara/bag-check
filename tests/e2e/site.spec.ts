import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const pages = [
  'players/',
  'players/amen-thompson/',
  'teams/hou/',
  '',
  'players/jalen-brunson/',
  'teams/',
  'teams/nyk/',
  'free-agency-2027/',
  'fun-facts/',
  'last-words/',
  'scorecard/',
  'method/',
  'about/',
  'glossary/',
  'contracts/',
  'sign-one/',
  'this-week/',
  'players/jaylen-brown/',
];

for (const p of pages) {
  test(`/${p} loads, has one h1 and no accessibility violations`, async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (e) => errors.push(e.message));
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });
    await page.goto(p);
    await expect(page.locator('h1')).toHaveCount(1);
    const axe = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
      .analyze();
    expect(axe.violations.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([]);
    expect(errors).toEqual([]);
  });
}

test('board filters by verdict and search', async ({ page }) => {
  await page.goto('');
  const rows = page.locator('[data-board] tbody tr:visible');
  const total = await rows.count();
  await page.getByRole('button', { name: /Unlikely/ }).click();
  const unlikely = await rows.count();
  expect(unlikely).toBeGreaterThan(0);
  expect(unlikely).toBeLessThan(total);
  await page.getByRole('button', { name: 'All', exact: true }).click();
  await page.getByPlaceholder('Find a player or team').fill('brunson');
  await expect(rows).toHaveCount(1);
  await page.getByPlaceholder('Find a player or team').fill('jokic');
  await expect(rows.first()).toContainText('Jokić');
  await page.getByPlaceholder('Find a player or team').fill('brunson');
  await rows.first().getByRole('link').first().click();
  await expect(page.locator('h1')).toHaveText('Jalen Brunson');
});

test('page does not scroll sideways at 320 px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  for (const p of [
    '',
    'sign-one/',
    'this-week/',
    'players/jalen-brunson/',
    'players/shai-gilgeous-alexander/',
    'teams/hou/',
  ]) {
    await page.goto(p);
    const wide = await page.evaluate(() => {
      const w = document.documentElement.clientWidth;
      return [...document.querySelectorAll('body *')]
        .filter((el) => !el.closest('.tbl-wrap, .nav') && el.getBoundingClientRect().right > w + 1)
        .slice(0, 5)
        .map(
          (el) => `${el.tagName.toLowerCase()}.${el.className} right=${Math.round(el.getBoundingClientRect().right)}`,
        );
    });
    expect(wide, `/${p}`).toEqual([]);
  }
});

test('header search finds a player by name without accents', async ({ page }) => {
  await page.goto('');
  const box = page.getByRole('combobox', { name: 'Search players' });
  await box.fill('doncic');
  await expect(page.getByRole('option').first()).toContainText('Luka');
  await box.press('Enter');
  await expect(page.locator('h1')).toContainText('Luka');
});

test('players list filters by team', async ({ page }) => {
  await page.goto('players/');
  await page.getByLabel('Team').selectOption('NYK');
  const rows = page.locator('tbody tr:visible');
  expect(await rows.count()).toBeGreaterThan(8);
  for (const t of await rows.locator('td:nth-child(2)').allTextContents()) expect(t).toBe('NYK');
});

for (const scheme of ['light', 'dark'] as const) {
  test(`all text is at least 13 px (${scheme})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme });
    for (const p of ['', 'players/jaylen-brown/', 'players/jalen-brunson/', 'scorecard/', 'method/', 'glossary/']) {
      await page.goto(p);
      await page.evaluate(() => document.querySelectorAll('details').forEach((d) => (d.open = true)));
      const small = await page.evaluate(() => {
        const out: string[] = [];
        const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let n = walk.nextNode(); n; n = walk.nextNode()) {
          const el = n.parentElement;
          if (!el || !n.textContent?.trim() || el.closest('.sr, [hidden], [popover], title, script, style')) continue;
          const r = el.getBoundingClientRect();
          if (!r.width || !r.height || getComputedStyle(el).visibility === 'hidden') continue;
          let px = parseFloat(getComputedStyle(el).fontSize);
          const svg = el.closest('svg');
          const m = svg && el instanceof SVGGraphicsElement ? el.getScreenCTM() : null;
          if (m) px *= Math.hypot(m.a, m.b);
          if (px < 12.9) out.push(`${px.toFixed(1)}px "${n.textContent.trim().slice(0, 30)}"`);
        }
        return out.slice(0, 8);
      });
      expect(small, p || 'home').toEqual([]);
    }
  });
}
