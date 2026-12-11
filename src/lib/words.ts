// Plain-language sentences for a risk card. Every card's lead must make sense on its own.
import { dots, forPlayer, lastName, teamName, verdict, type Card } from './data';

const M = (v: number) => `$${Math.round(Math.abs(v))}M`;
const seasonsLeft = (c: Card) => {
  const [a, b] = c.seasons.split(' to ').map((s) => +s.slice(0, 4));
  return b - a + 1;
};

export const perYear = (c: Card) => c.total_M / seasonsLeft(c);

export function goodFutures(c: Card) {
  return forPlayer(dots, c.player).filter((d) => d.surplus_M >= 0).length;
}

/** One sentence: the verdict in words plus the count of good futures. */
export function lead(c: Card) {
  const v = verdict(c.p_worth_it);
  const n = goodFutures(c);
  const team = teamName(c.team);
  const who = lastName(c.player);
  const count =
    n === 20
      ? `In all 20 possible futures, ${who} gives the ${team} more than they pay him`
      : n === 0
        ? `In none of 20 possible futures does ${who} give the ${team} as much as they pay him`
        : `In ${n} of 20 possible futures, ${who} gives the ${team} more than they pay him`;
  return { verdict: v.label, sentence: `${count}.` };
}

/** "Most likely" and the bad and good cases, in words. */
export function cases(c: Card) {
  const mid = c.surplus_p50_M;
  const word = (v: number) =>
    Math.abs(v) < 1 ? 'about what he is paid' : v > 0 ? `${M(v)} more than he's paid` : `${M(v)} less than he's paid`;
  return {
    likely: `Most likely, he'll be worth ${word(mid)} over the ${c.featured ? 'deal' : 'rest of the deal'}.`,
    bad: `Bad case (1 in 10): ${word(c.surplus_p10_M)}.`,
    good: `Good case (1 in 10): ${word(c.surplus_p90_M)}.`,
  };
}

/** Featured deals, and any deal paying 20M dollars or more a year. */
export const isBig = (c: Card) => !!c.featured || perYear(c) >= 20;
