import { describe, expect, it } from 'vitest';
import raw from '../../src/data/sign_one.json';
import {
  ROUNDS,
  betterOf,
  gameNumber,
  modelPick,
  requestedGame,
  returned,
  shareText,
  streak,
  type Deal,
  type Round,
} from '../../src/lib/sign-one';

const deals = raw.deals as Record<string, Deal>;
const days = raw.days as Round[][];

describe('Sign One data', () => {
  it('has five rounds every day, with no player twice in a day', () => {
    for (const day of days) {
      expect(day).toHaveLength(ROUNDS);
      const names = day.flat().map((id) => deals[id].name);
      expect(new Set(names).size).toBe(ROUNDS * 2);
    }
  });
  it('only pairs deals that started together, for similar yearly pay, with a clear answer', () => {
    for (const [a, b] of days.flat().map((r) => r.map((id) => deals[id]))) {
      const pay = [a.paid / a.years, b.paid / b.years];
      expect(a.from).toBe(b.from);
      expect(Math.max(...pay) / Math.min(...pay)).toBeLessThanOrEqual(1.35);
      expect(Math.abs(returned(a) - returned(b))).toBeGreaterThan(0.24);
    }
  });
  it('gives every deal a source', () => {
    for (const d of Object.values(deals)) expect(d.source).toMatch(/^https:\/\//);
  });
});

describe('Sign One rules', () => {
  const deal = (worth: number, model: number) => ({ paid: 100, worth, model }) as Deal;

  it('opens a new game at local midnight and starts at game 1', () => {
    expect(gameNumber('2026-12-28', new Date(2026, 11, 28, 0, 1))).toBe(1);
    expect(gameNumber('2026-12-28', new Date(2026, 11, 28, 23, 59))).toBe(1);
    expect(gameNumber('2026-12-28', new Date(2027, 0, 1))).toBe(5);
    expect(gameNumber('2026-12-28', new Date(2026, 11, 1))).toBe(1);
  });
  it('opens the game in the link, but not one from the future', () => {
    expect(requestedGame('?n=3', 8)).toBe(3);
    for (const bad of ['', '?n=9', '?n=0', '?n=-1', '?n=2.5', '?n=x']) expect(requestedGame(bad, 8)).toBe(8);
  });
  it('scores the player and the model by return per dollar', () => {
    expect(betterOf(deal(120, 0.5), deal(80, 0.9))).toBe(0);
    expect(modelPick(deal(120, 0.5), deal(80, 0.9))).toBe(1);
  });
  it('counts a streak from today, or from yesterday until today is finished', () => {
    const done = Array(ROUNDS).fill(true);
    expect(streak({ 5: done, 6: done, 7: done }, 7)).toBe(3);
    expect(streak({ 5: done, 6: done, 7: [true] }, 7)).toBe(2);
    expect(streak({ 4: done, 6: done }, 7)).toBe(1);
    expect(streak({ 5: done }, 7)).toBe(0);
  });
  it('writes a result that gives no answers away', () => {
    expect(shareText(12, [true, true, false, true, true], 3)).toBe(
      'Sign One 12: I got 4 of 5, the model got 3.\n▲▲▼▲▲',
    );
  });
});
