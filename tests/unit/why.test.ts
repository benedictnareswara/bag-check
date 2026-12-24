import { describe, expect, it } from 'vitest';
import { cards, forPlayer, money, years } from '../../src/lib/data';
import { allDefense } from '../../src/lib/defenders';
import { why } from '../../src/lib/why';

describe('Why panel on every card', () => {
  for (const card of cards) {
    it(card.player, () => {
      const { drivers, numbers, basis } = why(card);
      const future = forPlayer(years, card.player).filter((y) => y.p50_M != null);
      const [first, next] = future;
      const end = future[future.length - 1];
      // A player who has hardly played is judged on next season instead.
      const judged = card.now.gp < 10 && next ? next : first;

      const pay = drivers.find((d) => d.id === 'pay')!;
      const avg = future.reduce((s, y) => s + y.salary_M, 0) / future.length;
      // Arrow follows the numbers in its own sentence.
      expect(pay.effect).toBe(judged.p50_M! >= avg ? 'helps' : 'hurts');
      expect(pay.text).toContain(money(judged.p50_M));
      expect(pay.text).toContain(money(avg));
      expect(pay.text).toContain(first.season);
      // "But" appears exactly when the pay item hurts the deal.
      expect(pay.text.includes(' But ')).toBe(pay.effect === 'hurts');

      const path = drivers.find((d) => d.id === 'path');
      expect(path != null).toBe(end !== judged);
      if (path) {
        expect(path.effect).toBe(end.p50_M! >= judged.p50_M! * 0.9 ? 'helps' : 'hurts');
        expect(path.text).toContain(money(judged.p50_M));
        expect(path.text).toContain(money(end.p50_M));
        if (path.text.includes('declined')) expect(path.effect).toBe('hurts');
        if (path.text.includes('improved') || path.text.includes('held steady')) expect(path.effect).toBe('helps');
      }

      // Percentiles never come from a handful of games, and the page says which season they're from.
      if (numbers.some((n) => n.pctile != null)) expect(basis).toMatch(/^(This season so far|In \d{4}-\d{2}),/);
      for (const n of numbers) {
        if (n.pctile == null) continue;
        expect(n.pctile).toBeGreaterThanOrEqual(0);
        expect(n.pctile).toBeLessThanOrEqual(100);
        expect(n.text).toContain(`${n.pctile}%`);
      }
    });
  }
});

describe('All-Defensive note', () => {
  it('uses the latest team a player made', () => {
    expect(allDefense('Dyson Daniels')?.season).toBe('2025-26');
    expect(allDefense('Evan Mobley')?.season).toBe('2024-25');
    expect(allDefense('Trae Young')).toBeUndefined();
  });
});
