import { describe, expect, it } from 'vitest';
import { lines, payrolls, targets } from '../../src/lib/offers';
import { mostUnder, room, whoCouldPay, withHim, without, type Payroll } from '../../src/lib/payroll';

const league = { ...lines, cap: 100, tax: 120, first_apron: 130, second_apron: 140, mid_level: 10, minimum: 2 };
const team = (signed: number, pay_M: number, waived_M = 0): Payroll => ({
  signed,
  pay_M,
  waived_M,
  options: 0,
  options_M: 0,
});

describe('payroll sums', () => {
  it('fills the roster to 14 with minimum players', () => {
    expect(withHim(team(9, 80, 5), 20, league)).toEqual({ fill: 4, fill_M: 8, total: 113 });
    expect(withHim(team(14, 80), 20, league).total).toBe(100);
  });
  it('leaves out what he is already due, so a new offer replaces it', () => {
    expect(without(team(10, 90), 15)).toEqual(team(9, 75));
    expect(without(team(10, 90), null)).toEqual(team(10, 90));
  });
  it('finds the most he can start at under a line', () => {
    const most = mostUnder(team(9, 80), league.first_apron, league);
    expect(withHim(team(9, 80), most, league).total).toBeLessThanOrEqual(league.first_apron);
    expect(withHim(team(9, 80), most + 0.1, league).total).toBeGreaterThan(league.first_apron);
  });
  it('charges a team under the cap for each player it is short of 12', () => {
    expect(room(team(11, 60, 5), league)).toBe(35);
    expect(room(team(9, 60), league)).toBeCloseTo(40 - 2 * league.rookie_minimum);
  });
  it('splits the other teams into those with room and those with only the mid-level exception', () => {
    const teams = {
      A: team(13, 70),
      B: team(13, 95),
      C: team(13, 125),
      D: team(13, 50),
      E: { ...team(13, 95), options: 1, options_M: 30 },
    };
    const found = whoCouldPay(teams, 10, league);
    expect(found.under.map((t) => t.team)).toEqual(['D', 'A']);
    expect(found.maybe.map((t) => t.team)).toEqual(['E']);
    expect(found.midLevel).toBe(1);
    expect(whoCouldPay(teams, 11, league).midLevel).toBe(0);
  });
});

describe('payroll data', () => {
  it('has a payroll for every team with a player to make an offer to', () => {
    expect(Object.keys(payrolls)).toHaveLength(30);
    for (const t of targets) expect(payrolls, t.name).toHaveProperty(t.team);
  });
  it('knows whose team could match an offer', () => {
    const status = (name: string) => targets.find((t) => t.name === name)!.next_option;
    expect(status('Anthony Black')).toBe('RFA');
    expect(status('Isaiah Collier')).toBe('');
    for (const t of targets.filter((t) => t.next_option === 'RFA')) expect(t.next_M, t.name).toBeNull();
  });
  it('keeps the lines in order', () => {
    expect(lines.cap).toBeLessThan(lines.tax);
    expect(lines.tax).toBeLessThan(lines.first_apron);
    expect(lines.first_apron).toBeLessThan(lines.second_apron);
  });
});
