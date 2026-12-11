import { cards as allCards, comps, btDeals, fa2027 } from './data';
import { isBig } from './words';

// Fun facts only use big deals, so a small rookie-scale contract never tops a list.
const cards = allCards.filter(isBig);

export type Fact = { id: string; kicker: string; headline: string; player?: string; detail: string };
const top = <T>(arr: T[], f: (x: T) => number) => [...arr].sort((a, b) => f(b) - f(a))[0];
const M = (v: number) => `$${Math.round(Math.abs(v))}M`;

export function facts(): Fact[] {
  const out: Fact[] = [];
  const fresh = cards.filter((c) => +c.seasons.slice(0, 4) >= 2025);
  const best = top(fresh.length ? fresh : cards, (c) => c.p_worth_it + c.surplus_p50_M / 1e4);
  out.push({
    id: 'best-bet',
    kicker: 'Safest bet',
    headline: `${Math.round(100 * best.p_worth_it)}%`,
    player: best.player,
    detail: `Of deals starting in 2025-26 or later, ${best.player}'s has the best chance of paying off.`,
  });
  const worst = top(cards, (c) => -c.p_worth_it - c.surplus_p50_M / 1e4);
  out.push({
    id: 'toughest',
    kicker: 'Toughest contract',
    headline: `${M(worst.surplus_p50_M)} short`,
    player: worst.player,
    detail: `In the middle outcome, ${worst.player}'s deal pays about ${M(worst.surplus_p50_M)} more than he produces.`,
  });
  const banked = top(
    cards.filter((c) => c.player !== best.player),
    (c) => c.banked_M,
  );
  out.push({
    id: 'banked',
    kicker: 'Already paid off',
    headline: `+${M(banked.banked_M)}`,
    player: banked.player,
    detail: `${banked.player} has already produced that much more than he's been paid on this deal.`,
  });
  const spread = top(cards, (c) => c.surplus_p90_M - c.surplus_p10_M);
  out.push({
    id: 'gamble',
    kicker: 'Biggest gamble',
    headline: `${M(spread.surplus_p90_M - spread.surplus_p10_M)} range`,
    player: spread.player,
    detail: `The gap between ${spread.player}'s good and bad cases is the widest of any deal.`,
  });
  const up = top(cards, (c) => c.surplus_p90_M);
  out.push({
    id: 'jackpot',
    kicker: 'Best-case jackpot',
    headline: `+${M(up.surplus_p90_M)}`,
    player: up.player,
    detail: `If things go well (1 in 10), ${up.player}'s deal returns this much extra value.`,
  });
  const counts = new Map<string, number>();
  comps.forEach((r) => counts.set(r.comp, (counts.get(r.comp) ?? 0) + 1));
  const common = [...counts].sort((a, b) => b[1] - a[1])[0];
  if (common)
    out.push({
      id: 'comp',
      kicker: 'Most common comparison',
      headline: common[0],
      detail: `Shows up among the closest past players for ${common[1]} different contracts.`,
    });
  const twin = comps.filter((r) => r.rank === 1).sort((a, b) => b.similarity - a.similarity)[0];
  if (twin)
    out.push({
      id: 'twin',
      kicker: 'Closest statistical twin',
      headline: twin.comp,
      player: twin.player,
      detail: `${twin.comp} (${twin.comp_season}, age ${twin.comp_age}) is ${twin.player}'s closest match, at ${twin.similarity} out of 100.`,
    });
  const miss = top(btDeals, (r) => Math.abs(r.actual_surplus_M - r.projected_surplus_M));
  if (miss)
    out.push({
      id: 'miss',
      kicker: 'Biggest backtest miss',
      headline: miss.deal,
      detail: `The model projected a ${M(miss.projected_surplus_M)} ${miss.projected_surplus_M >= 0 ? 'surplus' : 'shortfall'}. It ended at ${miss.actual_surplus_M >= 0 ? '+' : '−'}${M(miss.actual_surplus_M)}.`,
    });
  const pay = fa2027[0];
  if (pay)
    out.push({
      id: 'payday',
      kicker: 'Biggest 2027 payday',
      headline: `$${Math.round(pay.four_year_p50_M)}M`,
      detail: `${pay.player} projects to be worth this over four seasons from 2027-28.`,
    });
  return out;
}
