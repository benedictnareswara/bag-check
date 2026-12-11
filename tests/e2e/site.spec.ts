import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const pages = [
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
  await page.getByRole('button', { name: 'All' }).click();
  await page.getByPlaceholder('Find a player or team').fill('brunson');
  await expect(rows).toHaveCount(1);
  await rows.first().getByRole('link').first().click();
  await expect(page.locator('h1')).toHaveText('Jalen Brunson');
});

test('page does not scroll sideways at 320 px', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  for (const p of ['', 'players/jalen-brunson/']) {
    await page.goto(p);
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
  }
});
