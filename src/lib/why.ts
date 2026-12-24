// The "Why" and "His game against the league" sections as data, so the rules can be tested on every card.
// Each driver pushes the verdict one way by the rule written above it. Numbers only show where he ranks.
import { achilles, forPlayer, lastName, money, stats, years, type Card } from './data';

export type Effect = 'helps' | 'hurts' | 'neutral';
type Driver = { id: 'pay' | 'path' | 'health' | 'option'; label: string; effect: Effect; text: string };
/** `pctile` is his rank among players with 1,000 or more minutes, when the number has one. */
type LeagueNumber = { label: string; text: string; pctile?: number };

const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
const achillesCases = new Set(achilles.map((r) => r.player)).size;

export function why(card: Card): { drivers: Driver[]; numbers: LeagueNumber[] } {
  const seasons = forPlayer(stats, card.player);
  const last = seasons.at(-1);
  if (!last) return { drivers: [], numbers: [] };
  const deal = forPlayer(years, card.player);
  const ahead = deal.filter((y) => y.p50_M != null);
  const he = lastName(card.player);
  const worth = last.worth_M ?? 0;
  const drivers: Driver[] = [];

  // Pay: helps when last season's worth already covers the average salary still to come.
  if (ahead.length) {
    const from = ahead[0];
    const to = ahead[ahead.length - 1];
    const avgPay = mean(ahead.map((y) => y.salary_M));
    const helps = worth >= avgPay;
    const span = ahead.length > 1 ? `${from.season} to ${to.season}` : from.season;
    const change =
      Math.abs(to.salary_M - from.salary_M) >= 2
        ? `, ${to.salary_M > from.salary_M ? 'rising' : 'falling'} from ${money(from.salary_M)} to ${money(to.salary_M)}`
        : '';
    drivers.push({
      id: 'pay',
      label: 'Pay vs production',
      effect: helps ? 'helps' : 'hurts',
      text:
        `In ${last.season} ${he} produced like the No. ${last.prod_rank} player in the league, worth about ${money(worth)}.` +
        (helps
          ? ` That already covers the ${money(avgPay)} a season the rest of the deal pays (${span}${change}).`
          : ` But the rest of the deal pays ${money(avgPay)} a season (${span}${change}), so he has to produce more than that to earn it.`),
    });
  } else {
    const helps = card.banked_M >= 0;
    drivers.push({
      id: 'pay',
      label: 'Pay vs production',
      effect: helps ? 'helps' : 'hurts',
      text: `Every season of this deal has been played. In total ${he} produced ${money(Math.abs(card.banked_M))} ${helps ? 'more' : 'less'} than he was paid.`,
    });
  }

  // Similar players: helps when the middle case holds within 10% or rises over the deal.
  if (ahead.length > 1) {
    const from = ahead[0].p50_M!;
    const to = ahead[ahead.length - 1].p50_M!;
    const helps = to >= from * 0.9;
    const move = to > from * 1.1 ? 'improved' : helps ? 'held steady' : 'declined';
    const cooler =
      !card.achilles_adjusted && from < worth * 0.85
        ? ` Next season's middle case is below last season's ${money(worth)} because similar players usually didn't fully repeat a season that strong.`
        : '';
    drivers.push({
      id: 'path',
      label: 'Where similar players went',
      effect: helps ? 'helps' : 'hurts',
      text: `Players most like him at ${card.age} usually ${move}: his middle case goes from ${money(from)} in ${ahead[0].season} to ${money(to)} in ${ahead[ahead.length - 1].season}.${cooler}`,
    });
  }

  // Health: a torn Achilles or under 55 games a season hurts, 65 or more helps.
  const games = seasons.slice(-3).map((r) => r.gp);
  const avgGames = Math.round(mean(games));
  drivers.push({
    id: 'health',
    label: 'Health',
    effect: card.achilles_adjusted || avgGames < 55 ? 'hurts' : avgGames >= 65 ? 'helps' : 'neutral',
    text: card.achilles_adjusted
      ? `He's coming back from a torn Achilles. The forecast is lowered using what happened to ${achillesCases} past players after the same injury.`
      : `He played ${avgGames} of 82 games a season over the last ${games.length} seasons.`,
  });

  // Options: a player option hurts the team, because he leaves when he's worth more. A team option helps.
  const options = deal.filter((y) => y.option);
  if (options.length) {
    const his = options.find((y) => y.option === 'PO');
    drivers.push({
      id: 'option',
      label: his ? 'Player option' : 'Team option',
      effect: his ? 'hurts' : 'helps',
      text: his
        ? `He can opt out before ${his.season}. If he's playing well he'll leave for a raise, so the team keeps less of the upside.`
        : `The team can drop ${options[0].season} if he's not worth it, which limits the downside.`,
    });
  }

  const numbers: LeagueNumber[] = [];
  if (last.ts != null && last.ts_pct != null)
    numbers.push({
      label: 'Scoring efficiency',
      text: `True shooting ${(100 * last.ts).toFixed(1)}%: better than ${last.ts_pct}% of regular players.`,
      pctile: last.ts_pct,
    });
  if (last.usg_pct != null)
    numbers.push({
      label: 'Role',
      text: `Uses ${last.usg} plays per 36 minutes: more than ${last.usg_pct}% of regular players.`,
      pctile: last.usg_pct,
    });
  if (last.stocks36_pct != null)
    numbers.push({
      label: 'Defense (box score only)',
      text: `${last.stocks36} steals plus blocks per 36 minutes: more than ${last.stocks36_pct}% of regular players.`,
      pctile: last.stocks36_pct,
    });
  const before = seasons.at(-2);
  if (last.worth_M != null && before?.worth_M != null) {
    const change = last.worth_M - before.worth_M;
    numbers.push({
      label: 'Last season vs the one before',
      text:
        Math.abs(change) < 2
          ? `His value held steady (within $2M) from ${before.season} to ${last.season}.`
          : `His value ${change > 0 ? 'rose' : 'fell'} by ${money(Math.abs(change))} from ${before.season} to ${last.season}.`,
    });
  }
  return { drivers, numbers };
}
