// The "Why" and "His game against the league" sections as data, so the rules can be tested on every card.
// Each driver pushes the verdict one way by the rule written above it. Numbers only show where he ranks.
import { achilles, btMidseason, forPlayer, lastName, money, pct, stat, stats, years, type Card } from './data';
import { allDefense } from './defenders';

export type Effect = 'helps' | 'hurts' | 'neutral';
type Driver = {
  id: 'pay' | 'path' | 'health' | 'option' | 'defense' | 'record';
  label: string;
  effect: Effect;
  text: string;
  source?: string;
};
/** `pctile` is his rank among regular players, when the number has one. */
type LeagueNumber = { label: string; text: string; pctile?: number };

const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
const achillesCases = new Set(achilles.map((r) => r.player)).size;
/** Fewer games than this and the season says little about how good he is. */
const FEW_GAMES = 10;
const SHORT_SEASON = 30;

export function why(card: Card): { drivers: Driver[]; numbers: LeagueNumber[]; basis: string } {
  const seasons = forPlayer(stats, card.player);
  const last = seasons.at(-1);
  const deal = forPlayer(years, card.player);
  const ahead = deal.filter((y) => y.p50_M != null);
  const he = lastName(card.player);
  const { now } = card;
  const drivers: Driver[] = [];

  // Pay: helps when his worth covers the average salary still to come. That's this season's worth, or next season's
  // when he has hardly played.
  const [first, next] = ahead;
  const end = ahead[ahead.length - 1];
  const hurt = now.gp < FEW_GAMES;
  const judged = hurt && next ? next : first;
  const avgPay = mean(ahead.map((y) => y.salary_M));
  const covers = judged.p50_M! >= avgPay;
  const span = ahead.length > 1 ? `${first.season} to ${end.season}` : first.season;
  const change =
    Math.abs(end.salary_M - first.salary_M) >= 2
      ? `, ${end.salary_M > first.salary_M ? 'rising' : 'falling'} from ${money(first.salary_M)} to ${money(end.salary_M)}`
      : '';
  drivers.push({
    id: 'pay',
    label: 'Pay vs production',
    effect: covers ? 'helps' : 'hurts',
    text:
      (hurt
        ? `${he} has played ${now.gp || 'none'} of his team's ${now.team_games} games this season. In the middle case, ${judged.season} is worth ${money(judged.p50_M)}.`
        : `${he} is having the No. ${now.prod_rank} season in the league, on course to be worth about ${money(judged.p50_M)}.`) +
      (covers
        ? ` That covers the ${money(avgPay)} a season the rest of the deal pays (${span}${change}).`
        : ` But the rest of the deal pays ${money(avgPay)} a season (${span}${change}).`),
  });

  // Similar players: helps when the middle case holds within 10% or rises over the deal. Starts at the season judged
  // above, so games missed this season don't look like a coming improvement.
  if (end !== judged) {
    const from = judged.p50_M!;
    const to = end.p50_M!;
    const helps = to >= from * 0.9;
    const move = to > from * 1.1 ? 'improved' : helps ? 'held steady' : 'declined';
    const cooler =
      judged === first && next.p50_M! < from * 0.85
        ? ` Most of them didn't keep up a season this strong, so ${next.season} is already lower.`
        : '';
    drivers.push({
      id: 'path',
      label: 'Where similar players went',
      effect: helps ? 'helps' : 'hurts',
      text: `Players most like him at ${card.age} usually ${move}: his middle case goes from ${money(from)} in ${judged.season} to ${money(to)} in ${end.season}.${cooler}`,
    });
  }

  // Health: a torn Achilles, missing 4 in 10 games this season or under 55 games a season before it hurts. 65 or more
  // a season helps.
  const games = seasons.slice(-3).map((r) => r.gp);
  const avgGames = Math.round(games.length ? mean(games) : (82 * now.gp) / now.team_games);
  const thisSeason = `${now.gp} of ${now.team_games} games this season`;
  drivers.push({
    id: 'health',
    label: 'Health',
    effect:
      card.achilles_adjusted || now.gp / now.team_games < 0.6 || avgGames < 55
        ? 'hurts'
        : avgGames >= 65
          ? 'helps'
          : 'neutral',
    text: card.achilles_adjusted
      ? `He's coming back from a torn Achilles. The forecast is lowered using what happened to ${achillesCases} past players after the same injury.`
      : games.length
        ? `He has played ${thisSeason}. Before that he averaged ${avgGames} of 82 over ${games.length === 1 ? 'one season' : `${games.length} seasons`}.`
        : `He has played ${thisSeason}, his first.`,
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

  // Defense: the stats miss much of it, so say so for players voted among the best at it.
  const honour = allDefense(card.player);
  if (honour)
    drivers.push({
      id: 'defense',
      label: 'Defense',
      effect: 'neutral',
      text: `He made the ${honour.season} All-Defensive Team. These stats miss much of what defenders do, so his chance is probably too low.`,
      source: honour.source,
    });

  // Our record: doubtful chances on big, long deals have been too low.
  const { big_and_doubtful: past } = btMidseason.running;
  if (deal.length >= 4 && card.total_M >= 100 && card.p_worth_it >= 0.05 && card.p_worth_it <= 0.4)
    drivers.push({
      id: 'record',
      label: 'Our record',
      effect: 'neutral',
      text: `We've been too hard on big, long deals. When we gave them 5% to 40%, ${pct(past.actual)} paid off and we expected ${pct(past.predicted)}.`,
    });

  // His numbers come from this season once he has played enough, else from his last season of 30 games or more.
  const recent = now.ts != null ? now : seasons.findLast((s) => s.gp >= SHORT_SEASON);
  const numbers: LeagueNumber[] = [];
  if (recent?.ts != null)
    numbers.push({
      label: 'Scoring efficiency',
      text: `True shooting ${(100 * recent.ts).toFixed(1)}%: better than ${recent.ts_pct}% of regular players.`,
      pctile: recent.ts_pct!,
    });
  if (recent?.usg_pct != null)
    numbers.push({
      label: 'Role',
      text: `Uses ${stat(recent.usg)} plays per 36 minutes: more than ${recent.usg_pct}% of regular players.`,
      pctile: recent.usg_pct,
    });
  if (recent?.stocks36_pct != null)
    numbers.push({
      label: 'Defense (box score only)',
      text: `${stat(recent.stocks36)} steals plus blocks per 36 minutes: more than ${recent.stocks36_pct}% of regular players.`,
      pctile: recent.stocks36_pct,
    });
  if (last?.worth_M != null && !hurt)
    numbers.push({
      label: 'Against last season',
      text:
        `In ${last.season} he was worth ${money(last.worth_M)}` +
        (last.gp < SHORT_SEASON ? `, when he played only ${last.gp} games.` : '.'),
    });
  return {
    drivers,
    numbers,
    basis:
      recent === now
        ? 'This season so far, next to regular players.'
        : `In ${recent?.season}, next to regular players.`,
  };
}
