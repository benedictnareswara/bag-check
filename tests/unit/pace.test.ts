import { describe, expect, it } from 'vitest';
import { gap, lists, season, shortDate, type Pace } from '../../src/lib/pace';

const player = (name: string, p: Partial<Pace>): Pace => ({
  pid: 1,
  name,
  team: 'NYK',
  gp: 30,
  salary_M: 30,
  worth_M: 30,
  was_M: 30,
  ...p,
});

describe('This week lists', () => {
  const rows = [
    player('star', { worth_M: 60, was_M: 55 }),
    player('bust', { worth_M: 5, was_M: 12 }),
    player('bargain', { salary_M: 3, worth_M: 25, was_M: 25 }),
    player('hurt', { gp: 14, worth_M: 2, was_M: 20 }),
    player('new', { salary_M: 2, worth_M: 4, was_M: null }),
  ];
  const l = lists(rows, 30);
  const names = (ps: Pace[]) => ps.map((p) => p.name);

  it('sorts big contracts by the gap between worth and pay', () => {
    expect(names(l.above)).toEqual(['star']);
    expect(names(l.below)).toEqual(['bust']);
    expect([l.earning, l.big]).toEqual([1, 2]);
  });
  it('keeps small contracts in their own list', () => expect(names(l.bargains)).toEqual(['bargain', 'new']));
  it('leaves out players who missed more than half the games', () => {
    expect(names([...l.above, ...l.below, ...l.up, ...l.down])).not.toContain('hurt');
  });
  it('only calls it a move when there is an earlier figure', () => {
    expect(names(l.up)).toEqual(['star']);
    expect(names(l.down)).toEqual(['bust']);
  });
  it('formats dates without shifting the day', () => expect(shortDate('2026-12-21')).toBe('December 21'));
});

describe('This week data', () => {
  it('fills every list from the current stats', () => {
    const l = lists(season.players, season.games);
    for (const rows of [l.above, l.below, l.bargains]) expect(rows.length).toBeGreaterThan(3);
    for (const p of l.above) expect(gap(p)).toBeGreaterThan(0);
  });
  it('compares two different weeks', () => expect(season.since < season.as_of).toBe(true));
});
