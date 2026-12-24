import { describe, expect, it } from 'vitest';
import {
  fromLink,
  judge,
  quantile,
  salaries,
  spread,
  toLink,
  total,
  usualOffer,
  type Futures,
  type Offer,
} from '../../src/lib/offer';
import { caps, checks, deals, min, priced, targets } from '../../src/lib/offers';

const offer: Offer = { start: 20, years: 4, raise: 0.05, option: '' };
const find = (name: string) => targets.find((t) => t.name === name)!;

describe('offer sums', () => {
  it('raises by a share of the first salary, as contracts do', () => {
    expect(salaries(offer)).toEqual([20, 21, 22, 23]);
    expect(total(offer)).toBe(86);
  });
  it('takes weighted quantiles', () => {
    expect(quantile([3, 1, 2], [1, 1, 1], 0.5)).toBe(2);
    expect(quantile([1, 2], [1, 3], 0.99)).toBe(2);
    expect(spread([1, 2, 3, 4, 5])[1]).toBe(3);
  });
  it('counts a future as worth it when it covers the whole deal, not every season', () => {
    // Two futures, each 10% of the cap one season and 20% the other.
    const player: Futures = {
      weights: [1, 1],
      worth: [
        [100, 200],
        [200, 100],
      ],
    };
    const r = judge(player, { start: 15, years: 2, raise: 0, option: '' }, [100, 100]);
    expect(r.chance).toBe(1);
    expect(r.seasons.map((s) => s.chance)).toEqual([0.5, 0.5]);
  });
  it('makes a player option cost the team and a team option pay it', () => {
    // He stays as good, or as bad, as he was the season before.
    const player: Futures = {
      weights: [1, 1],
      worth: [
        [50, 250],
        [50, 250],
      ],
    };
    const terms = { start: 15, years: 2, raise: 0 };
    const middle = (option: Offer['option']) => judge(player, { ...terms, option }, [100, 100]).cases;
    expect(middle('PO')[2]).toBeLessThan(middle('')[2]);
    expect(middle('TO')[0]).toBeGreaterThan(middle('')[0]);
  });
});

describe('offer data', () => {
  it('gives the same answers as the model', () => {
    expect(checks.length).toBeGreaterThan(2);
    for (const c of checks) {
      const r = judge(find(c.player), { ...c, option: c.option as Offer['option'] }, caps);
      expect(Math.abs(r.chance - c.chance), c.player).toBeLessThan(0.02);
      r.seasons.forEach((s, i) => expect(Math.abs(s.chance - c.by_season[i]), c.player).toBeLessThan(0.02));
    }
  });
  it('never gets likelier to pay off as the price goes up', () => {
    for (const t of targets) {
      const chances = [min, (min + t.max_M) / 2, t.max_M].map((start) => judge(t, { ...offer, start }, caps).chance);
      expect([...chances].sort((a, b) => b - a)).toEqual(chances);
    }
  });
  it('keeps every offer inside the maximum for his seasons in the league', () => {
    for (const t of targets) {
      const share = t.service >= 10 ? 35 : t.service >= 7 ? 30 : 25;
      expect(t.max_share).toBe(share);
      expect(t.max_M).toBeCloseTo(Math.max((share * caps[0]) / 100, 1.05 * (t.salary_M ?? 0), t.next_M ?? 0), 0);
    }
  });
  it('has 80 futures over five seasons, and 15 similar deals that are not his own', () => {
    for (const t of targets) {
      expect(t.worth).toHaveLength(caps.length);
      for (const season of t.worth) expect(season).toHaveLength(t.weights.length);
      expect(t.weights).toHaveLength(80);
      expect(t.similar).toHaveLength(15);
      for (const id of t.similar) expect(deals[id].name).not.toBe(t.name);
    }
  });
});

describe('options', () => {
  it('cost the team when the player holds them and pay it when the team does, for nearly everyone', () => {
    const terms = { start: 20, years: 4, raise: 0.05 };
    const average = (t: Futures, option: Offer['option']) => judge(t, { ...terms, option }, caps).average;
    const right = targets.filter(
      (t) => average(t, 'PO') <= average(t, '') + 0.1 && average(t, 'TO') >= average(t, '') - 0.1,
    );
    expect(right.length / targets.length).toBeGreaterThan(0.9);
  });
});

describe('offer links', () => {
  it('survives the trip through an address', () => {
    const o: Offer = { start: 31.5, years: 5, raise: 0.08, option: 'PO' };
    expect(fromLink(toLink('someone', o), offer, 8.8, 60)).toEqual(o);
  });
  it('pulls a nonsense link back inside the rules', () => {
    const o = fromLink('?pay=900&years=12&raise=50&option=XX', offer, 8.8, 60);
    expect(o).toEqual({ ...offer, start: 60 });
    expect(fromLink('?pay=abc', offer, 8.8, 60).start).toBe(20);
  });
});

describe('free agents', () => {
  it('are priced at the offer their page opens on, highest first', () => {
    const herro = priced.find((p) => p.name === 'Tyler Herro')!;
    const shown = judge(herro, usualOffer(herro.start, herro.age), caps);
    expect(herro.chance).toBe(shown.chance);
    expect(herro.cases[1] - herro.total).toBeCloseTo(shown.cases[1], 6);
    expect(priced.every((p, i) => i === 0 || p.start <= priced[i - 1].start)).toBe(true);
    expect(priced.every((p) => p.start >= min && p.start <= p.max_M)).toBe(true);
    // A price at the usual maximum can't be too low.
    expect(priced.filter((p) => p.low).every((p) => p.start < (p.max_share * caps[0]) / 100)).toBe(true);
  });
});
