import { cards as allCards, comps, btDeals, chance, money } from './data';
import { priced } from './offers';
import { isBig } from './words';

export type Fact = { label: string; headline: string; player?: string; detail: string };

const top = <T>(rows: T[], score: (row: T) => number) => rows.reduce((a, b) => (score(b) > score(a) ? b : a));
const size = (m: number) => money(Math.abs(m));
const result = (m: number) => `${size(m)} ${m >= 0 ? 'ahead' : 'behind'}`;

export function facts(): Fact[] {
  // Only big deals, so a small rookie-scale contract never tops a list. `cards` is sorted best chance first.
  const cards = allCards.filter(isBig);
  const best = cards.find((c) => +c.seasons.slice(0, 4) >= 2025)!;
  const worst = top(cards, (c) => -c.surplus_p50_M);
  const banked = top(
    cards.filter((c) => c !== best),
    (c) => c.banked_M,
  );
  const widest = top(cards, (c) => c.surplus_p90_M - c.surplus_p10_M);
  const upside = top(cards, (c) => c.surplus_p90_M);
  const twin = top(
    comps.filter((r) => r.rank === 1),
    (r) => r.similarity,
  );
  const miss = top(btDeals, (r) => Math.abs(r.actual_surplus_M - r.projected_surplus_M));
  const payday = priced.find((p) => p.next_M == null)!;

  const timesUsed = new Map<string, number>();
  for (const r of comps) timesUsed.set(r.comp, (timesUsed.get(r.comp) ?? 0) + 1);
  const [common, times] = top([...timesUsed], ([, n]) => n);

  return [
    {
      label: 'Safest bet',
      headline: chance(best.p_worth_it),
      player: best.player,
      detail: `Of deals starting in 2025-26 or later, ${best.player}'s has the best chance of paying off.`,
    },
    {
      label: 'Toughest contract',
      headline: `${size(worst.surplus_p50_M)} short`,
      player: worst.player,
      detail: `In the middle case, ${worst.player}'s deal pays ${size(worst.surplus_p50_M)} more than he's worth.`,
    },
    {
      label: 'Already paid off',
      headline: money(banked.banked_M, true),
      player: banked.player,
      detail: `${banked.player} has already been worth that much more than he's been paid on this deal.`,
    },
    {
      label: 'Biggest gamble',
      headline: `${size(widest.surplus_p90_M - widest.surplus_p10_M)} range`,
      player: widest.player,
      detail: `The gap between ${widest.player}'s good and bad cases is the widest of any deal.`,
    },
    {
      label: 'Biggest upside',
      headline: money(upside.surplus_p90_M, true),
      player: upside.player,
      detail: `In a good case (1 in 10), ${upside.player} is worth this much more than he's paid.`,
    },
    {
      label: 'Most common comparison',
      headline: common,
      detail: `One of the closest past players for ${times} different contracts.`,
    },
    {
      label: 'Closest statistical twin',
      headline: twin.comp,
      player: twin.player,
      detail: `${twin.comp} (${twin.comp_season}, age ${twin.comp_age}) is ${twin.player}'s closest match, at ${twin.similarity} out of 100.`,
    },
    {
      label: 'Biggest miss on a past deal',
      headline: miss.deal,
      detail: `The model had the team coming out ${result(miss.projected_surplus_M)}. It ended ${result(miss.actual_surplus_M)}.`,
    },
    {
      label: 'Biggest 2027 payday',
      headline: money(payday.total),
      detail: `What ${payday.name} would get over four years at the price similar players signed for, the most of any free agent.`,
    },
  ];
}
