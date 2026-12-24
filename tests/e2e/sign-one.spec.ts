import { test, expect, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const deals = (page: Page) => page.locator('[data-deal]');
const next = (page: Page) => page.locator('[data-next]');

async function playRounds(page: Page, count: number) {
  for (let i = 0; i < count; i++) {
    await deals(page).first().click();
    await next(page).click();
  }
}

test('plays a full game, remembers it, and shares a result without answers', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'share', { value: undefined });
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText: async (t: string) => void ((window as unknown as { copied: string }).copied = t) },
    });
  });
  await page.goto('sign-one/');
  await expect(page.getByText('Round 1 of 5')).toBeVisible();
  await playRounds(page, 5);

  const score = page.getByRole('heading', { name: /You got \d of 5/ });
  await expect(score).toBeFocused();
  await expect(page.locator('[data-recap] li')).toHaveCount(5);

  await page.getByRole('button', { name: 'Share your result' }).click();
  const copied = await page.evaluate(() => (window as unknown as { copied: string }).copied);
  expect(copied).toMatch(
    /^Sign One \d+: I got \d of 5, the model got \d\.\n[▲▼]{5}\nhttps:\/\/\S+\/sign-one\/\?n=\d+$/,
  );

  await page.reload();
  await expect(score).toBeVisible();
});

test('a round cannot be answered twice, even after a reload', async ({ page }) => {
  await page.goto('sign-one/');
  await deals(page).first().click();
  const verdict = await page.locator('[data-say]').textContent();
  await deals(page).nth(1).click({ force: true });
  await expect(page.locator('[data-say]')).toHaveText(verdict!);
  await page.reload();
  await expect(page.getByText('Round 2 of 5')).toBeVisible();
});

test('can be played with the keyboard', async ({ page }) => {
  await page.goto('sign-one/');
  await deals(page).nth(1).focus();
  await page.keyboard.press('Enter');
  await expect(next(page)).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByText('Round 2 of 5')).toBeVisible();
  await expect(deals(page).first()).toBeFocused();
});

test('still works when the browser refuses storage', async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, 'localStorage', {
      get() {
        throw new DOMException('denied', 'SecurityError');
      },
    });
  });
  await page.goto('sign-one/');
  await playRounds(page, 5);
  await expect(page.getByRole('heading', { name: /You got \d of 5/ })).toBeVisible();
});

test('says so when the game fails to load', async ({ page }) => {
  await page.route('**/sign-one.json', (r) => r.abort());
  await page.goto('sign-one/');
  await expect(page.getByText(/didn't load/)).toBeVisible();
});

for (const scheme of ['light', 'dark'] as const) {
  test(`answer and score have no accessibility violations (${scheme})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
    await page.goto('sign-one/');
    await deals(page).first().click();
    const check = async () =>
      expect(
        (await new AxeBuilder({ page }).analyze()).violations.map((v) => `${v.id}: ${v.nodes[0].html.slice(0, 90)}`),
      ).toEqual([]);
    await check();
    await next(page).click();
    await playRounds(page, 4);
    await check();
  });
}
