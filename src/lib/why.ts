// The "Why" panel as data, so its logic can be tested on every card.
// Drivers: things that push the verdict, each labeled helps / hurts / neutral by one rule stated here.
// Numbers: league comparisons shown as plain percentiles, with no arrow.
import { forPlayer, lastName, stats, years, type Card } from './data';

export type Effect = 'helps' | 'hurts' | 'neutral';
export type Driver = {
  id: 'pay' | 'path' | 'health' | 'option';
  label: string;
  effect: Effect;
  text: string;
  data: Record<string, number | string | boolean>;
};
export type Stat = { id: string; label: string; text: string; pctile: number };

const M = (v: number) => `$${Math.round(Math.abs(v))}M`;
const mean = (xs: number[]) => xs.reduce((a, b) => a + b, 0) / xs.length;
export const EFFECT_LABEL: Record<Effect, string> = {
  helps: 'Helps the deal',
  hurts: 'Hurts the deal',
  neutral: 'Neutral',
};

export function why(card: Card) {
  const rows = forPlayer(stats, card.player);
  const S = rows[rows.length - 1];
  const P = rows[rows.length - 2];
  const yrs = forPlayer(years, card.player);
  const future = yrs.filter((y) => y.p50_M != null);
  const he = lastName(card.player);
  const drivers: Driver[] = [];
  const numbers: Stat[] = [];
  if (!S) return { drivers, numbers, season: null as string | null };

  // 1. Pay vs production. Helps when last season's worth already covers the average remaining salary.
  const worth = S.worth_M ?? 0;
  if (future.length) {
    const pays = future.map((y) => y.salary_M);
    const avgPay = mean(pays);
    const span = future.length > 1 ? `${future[0].season} to ${future[future.length - 1].season}` : future[0].season;
    const shape =
      future.length > 1 && Math.abs(pays[pays.length - 1] - pays[0]) >= 2
        ? `, ${pays[pays.length - 1] > pays[0] ? 'rising' : 'falling'} from ${M(pays[0])} to ${M(pays[pays.length - 1])}`
        : '';
    const helps = worth >= avgPay;
    const fact = `In ${S.season} ${he} produced like the No. ${S.prod_rank} player in the league, worth about ${M(worth)}.`;
    const deal = helps
      ? ` That already covers the ${M(avgPay)} a season the rest of the deal pays (${span}${shape}).`
      : ` But the rest of the deal pays ${M(avgPay)} a season (${span}${shape}), so he has to produce more than that to earn it.`;
    drivers.push({
      id: 'pay',
      label: 'Pay vs production',
      effect: helps ? 'helps' : 'hurts',
      text: fact + deal,
      data: { worth, avgPay, helps },
    });
  } else {
    const helps = card.banked_M >= 0;
    drivers.push({
      id: 'pay',
      label: 'Pay vs production',
      effect: helps ? 'helps' : 'hurts',
      text: `Every season of this deal has been played. In total ${he} produced ${M(card.banked_M)} ${helps ? 'more' : 'less'} than he was paid.`,
      data: { banked: card.banked_M, helps },
    });
  }

  // 2. Where similar players went. Helps when the best guess holds within 10% or rises over the deal.
  if (future.length >= 2) {
    const a = future[0].p50_M!;
    const b = future[future.length - 1].p50_M!;
    const helps = b >= a * 0.9;
    const move = b > a * 1.1 ? 'improved' : helps ? 'held steady' : 'declined';
    let text = `Players most like him at ${card.age} usually ${move}: our best guess goes from ${M(a)} in ${future[0].season} to ${M(b)} in ${future[future.length - 1].season}.`;
    if (!card.achilles_adjusted && a < worth * 0.85)
      text += ` Next season's guess is below last season's ${M(worth)} because similar players usually didn't fully repeat a season that strong.`;
    drivers.push({
      id: 'path',
      label: 'Where similar players went',
      effect: helps ? 'helps' : 'hurts',
      text,
      data: { from: a, to: b, helps },
    });
  }

  // 3. Health. Achilles recovery hurts; 65+ games a season helps; under 55 hurts; otherwise neutral.
  const gp = rows.slice(-3).map((r) => r.gp);
  const avgGp = Math.round(mean(gp));
  const effect: Effect = card.achilles_adjusted ? 'hurts' : avgGp >= 65 ? 'helps' : avgGp < 55 ? 'hurts' : 'neutral';
  drivers.push({
    id: 'health',
    label: 'Health',
    effect,
    text: card.achilles_adjusted
      ? `He's coming back from a torn Achilles. The forecast is lowered using what happened to 10 past players after the same injury.`
      : `He played ${avgGp} of 82 games a season over the last ${gp.length} seasons.`,
    data: { avgGp, achilles: card.achilles_adjusted },
  });

  // 4. Options on featured cards. A player option hurts the team (he can leave when he's worth more); a team option helps.
  const opts = yrs.filter((y) => y.option);
  if (opts.length) {
    const po = opts.some((y) => y.option === 'PO');
    drivers.push({
      id: 'option',
      label: po ? 'Player option' : 'Team option',
      effect: po ? 'hurts' : 'helps',
      text: po
        ? `He can opt out before ${opts[0].season}. If he's playing well he'll leave for a raise, so the team keeps less of the upside.`
        : `The team can drop ${opts[0].season} if he's not worth it, which limits the downside.`,
      data: { po },
    });
  }

  // League comparisons: no arrows, just where he stands among regular players (1,000+ minutes).
  if (S.ts_pct != null && S.ts != null)
    numbers.push({
      id: 'ts',
      label: 'Scoring efficiency',
      text: `True shooting ${(100 * S.ts).toFixed(1)}%: better than ${S.ts_pct}% of regular players.`,
      pctile: S.ts_pct,
    });
  if (S.usg_pct != null)
    numbers.push({
      id: 'usg',
      label: 'Role',
      text: `Uses ${S.usg}% of his team's plays while on the floor: more than ${S.usg_pct}% of regular players.`,
      pctile: S.usg_pct,
    });
  if (S.stocks36_pct != null)
    numbers.push({
      id: 'def',
      label: 'Defense (box score only)',
      text: `${S.stocks36} steals plus blocks per 36 minutes: more than ${S.stocks36_pct}% of regular players.`,
      pctile: S.stocks36_pct,
    });
  if (P && S.worth_M != null && P.worth_M != null) {
    const d = S.worth_M - P.worth_M;
    const steady = Math.abs(d) < 2;
    numbers.push({
      id: 'trend',
      label: 'Last season vs the one before',
      text: steady
        ? `His value held steady (within $2M) from ${P.season} to ${S.season}.`
        : `His value ${d > 0 ? 'rose' : 'fell'} by ${M(d)} from ${P.season} to ${S.season}.`,
      pctile: -1,
    });
  }
  return { drivers, numbers, season: S.season };
}
