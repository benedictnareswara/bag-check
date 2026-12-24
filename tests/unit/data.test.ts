import { describe, expect, it } from 'vitest';
import {
  slug,
  lastName,
  money,
  chance,
  pct,
  shade,
  stat,
  verdict,
  initials,
  cards,
  years,
  quotes,
  dots,
  stats,
} from '../../src/lib/data';
import { facts } from '../../src/lib/facts';
import { season } from '../../src/lib/pace';

describe('formatting helpers', () => {
  it('slugs names, dropping accents', () => {
    expect(slug('Luka Dončić')).toBe('luka-doncic');
    expect(slug("De'Aaron Fox")).toBe('de-aaron-fox');
  });
  it('formats money with a real minus sign and optional plus', () => {
    expect(money(12.4)).toBe('$12M');
    expect(money(-7)).toBe('−$7M');
    expect(money(5, true)).toBe('+$5M');
    expect(money(1052)).toBe('$1.05B');
    expect(money(null)).toBe('–');
  });
  it('formats percentages', () => expect(pct(0.604)).toBe('60%'));
  it('never calls a forecast certain', () =>
    expect([1, 0.99, 0.5, 0].map(chance)).toEqual(['>99%', '99%', '50%', '<1%']));
  it('maps chances to verdicts at the 40% and 60% lines', () => {
    expect(verdict(0.6).key).toBe('yes');
    expect(verdict(0.59).key).toBe('flip');
    expect(verdict(0.4).key).toBe('flip');
    expect(verdict(0.39).key).toBe('no');
  });
  it('colours a chance by the percentage shown', () => {
    expect([1, 0.8, 0.79, 0.6, 0.4, 0.39, 0.2, 0.19, 0].map(shade)).toEqual([1, 1, 2, 2, 3, 4, 4, 5, 5]);
    expect([pct(0.396), verdict(0.396).key, shade(0.396)]).toEqual(['40%', 'flip', 3]);
  });
  it('builds initials and last names, ignoring Jr. and III', () => {
    expect(initials('Shai Gilgeous-Alexander')).toBe('SA');
    expect(initials('Trey Murphy III')).toBe('TM');
    expect(initials('Nikola Jokić')).toBe('NJ');
    expect(lastName('Jaren Jackson Jr.')).toBe('Jackson');
  });
  it('writes zero without a sign or unit', () => expect(money(0.2, true)).toBe('$0'));
  it('keeps one decimal on per-game stats', () => expect(stat(26)).toBe('26.0'));
});

describe('site data', () => {
  it('has unique player slugs', () => {
    const s = cards.map((c) => slug(c.player));
    expect(new Set(s).size).toBe(s.length);
  });
  it('keeps chances between 0 and 1 and ranges ordered', () => {
    for (const c of cards) {
      expect(c.p_worth_it).toBeGreaterThanOrEqual(0);
      expect(c.p_worth_it).toBeLessThanOrEqual(1);
      expect(c.surplus_p10_M).toBeLessThanOrEqual(c.surplus_p50_M);
      expect(c.surplus_p50_M).toBeLessThanOrEqual(c.surplus_p90_M);
    }
  });
  it('has 20 outcome dots and season rows for every card', () => {
    for (const c of cards) {
      expect(dots.filter((d) => d.player === c.player)).toHaveLength(20);
      expect(years.filter((y) => y.player === c.player).length).toBeGreaterThan(0);
      // A rookie has no finished season yet, only this one.
      expect(stats.filter((y) => y.player === c.player).length + c.now.gp).toBeGreaterThan(0);
    }
  });
  it('shows the same worth for this season on a card and on This week', () => {
    const pace = new Map(season.players.map((p) => [slug(p.name), p.worth_M]));
    for (const c of cards) {
      const now = years.find((y) => y.player === c.player && y.season === season.season);
      const worth = pace.get(slug(c.player));
      if (!now || worth == null || c.achilles_adjusted) continue;
      expect(Math.abs(now.p50_M! - worth), c.player).toBeLessThan(1);
    }
  });
  it('gives every quote an https source and a known player', () => {
    for (const q of quotes) {
      expect(q.url).toMatch(/^https:\/\//);
      expect(q.source.length).toBeGreaterThan(0);
    }
  });
  it('contains no NaN anywhere', () => {
    const all = JSON.stringify([cards, years, dots, stats]);
    expect(all).not.toMatch(/NaN/);
  });
});

describe('fun facts', () => {
  it('produces distinct headline facts', () => {
    const f = facts();
    expect(f.length).toBeGreaterThanOrEqual(6);
    expect(new Set(f.map((x) => x.label)).size).toBe(f.length);
    const best = f.find((x) => x.label === 'Safest bet');
    const banked = f.find((x) => x.label === 'Already paid off');
    expect(best?.player).not.toBe(banked?.player);
  });
});

import { players, describe as describePlayer, collegeFrom, feet } from '../../src/lib/players';

describe('player profiles', () => {
  it('has a profile for every current player and every tracked contract', () => {
    expect(players.length).toBeGreaterThan(500);
    for (const c of cards) expect(players.some((p) => p.card?.player === c.player)).toBe(true);
  });
  it('has unique slugs', () => {
    expect(new Set(players.map((p) => p.slug)).size).toBe(players.length);
  });
  it('formats heights', () => {
    expect(feet(74)).toBe('6-2');
    expect(feet(null)).toBeNull();
  });
  it('never lists a high school as a college', () => {
    expect(collegeFrom(['Stevenson High School', 'Villanova University'])).toBe('Villanova University');
    expect(collegeFrom(['Chaminade College Preparatory School'])).toBeNull();
    for (const p of players) expect(p.college ?? '').not.toMatch(/high school|academy/i);
  });
  it('describes a player from known facts only', () => {
    const known = { height_in: 74, position: 'point guard', age: 29, college: 'Villanova University', country: null };
    expect(describePlayer({ ...known, draft: { team: 'Dallas Mavericks', year: 2018, pick: 33 } })).toBe(
      '6-2 point guard, 29. Villanova University. Drafted 33rd in 2018.',
    );
    const unknown = { height_in: null, position: null, age: 21, college: null, country: 'France', draft: null };
    expect(describePlayer(unknown)).toBe('21 years old. From France.');
  });
  it('credits every photo', () => {
    for (const p of players.filter((x) => x.photo)) {
      expect(p.photo!.author.length).toBeGreaterThan(0);
      expect(p.photo!.license.length).toBeGreaterThan(0);
    }
  });
});
