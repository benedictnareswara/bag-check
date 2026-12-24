import { describe, expect, it } from 'vitest';
import { cards, forPlayer, money, stats, years } from '../../src/lib/data';
import { why } from '../../src/lib/why';

describe('Why panel on every card', () => {
  for (const card of cards) {
    it(card.player, () => {
      const { drivers, numbers } = why(card);
      expect(drivers.length).toBeGreaterThan(0);
      const rows = forPlayer(stats, card.player);
      const S = rows[rows.length - 1];
      const future = forPlayer(years, card.player).filter((y) => y.p50_M != null);

      const pay = drivers.find((d) => d.id === 'pay')!;
      if (future.length) {
        const avg = future.reduce((s, y) => s + y.salary_M, 0) / future.length;
        // Arrow follows the numbers in its own sentence.
        expect(pay.effect).toBe((S.worth_M ?? 0) >= avg ? 'helps' : 'hurts');
        expect(pay.text).toContain(money(S.worth_M ?? 0));
        expect(pay.text).toContain(money(avg));
        expect(pay.text).toContain(future[0].season);
        // "But" appears exactly when the pay item hurts the deal.
        expect(pay.text.includes(' But ')).toBe(pay.effect === 'hurts');
      }

      const path = drivers.find((d) => d.id === 'path');
      if (future.length >= 2) {
        const a = future[0].p50_M!;
        const b = future[future.length - 1].p50_M!;
        expect(path!.effect).toBe(b >= a * 0.9 ? 'helps' : 'hurts');
        expect(path!.text).toContain(money(a));
        expect(path!.text).toContain(money(b));
        if (path!.text.includes('declined')) expect(path!.effect).toBe('hurts');
        if (path!.text.includes('improved') || path!.text.includes('held steady')) expect(path!.effect).toBe('helps');
      }

      for (const n of numbers) {
        if (n.pctile == null) continue;
        expect(n.pctile).toBeGreaterThanOrEqual(0);
        expect(n.pctile).toBeLessThanOrEqual(100);
        expect(n.text).toContain(`${n.pctile}%`);
      }
    });
  }
});
