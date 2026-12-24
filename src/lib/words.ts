// Plain-language sentences for a risk card. Every card's lead must make sense on its own.
import { dots, forPlayer, lastName, longDate, money, seasonNow, teamName, type Card } from './data';

const perYear = (c: Card) => {
  const [first, last] = c.seasons.split(' to ').map((s) => +s.slice(0, 4));
  return c.total_M / (last - first + 1);
};

/** Featured deals, and any deal paying $20M or more a year. */
export const isBig = (c: Card) => c.featured || perYear(c) >= 20;

const goodFutures = (c: Card) => forPlayer(dots, c.player).filter((d) => d.surplus_M >= 0).length;

const versusPay = (surplus: number) =>
  Math.abs(surplus) < 1
    ? 'worth about what he is paid'
    : `worth ${money(Math.abs(surplus))} ${surplus > 0 ? 'more' : 'less'} than he's paid`;

/** The card in three sentences: how often it pays off, the middle result, and the two 1-in-10 cases. */
export function summary(c: Card) {
  const n = goodFutures(c);
  const count = n === 20 ? 'all 20' : n === 0 ? 'none of 20' : `${n} of 20`;
  return {
    lead: `In ${count} possible futures, ${lastName(c.player)} gives the ${teamName(c.team)} more than they pay him.`,
    middle: `In the middle case he ends up ${versusPay(c.surplus_p50_M)} over the ${c.featured ? 'deal' : 'rest of the deal'}.`,
    cases: `In a bad case (1 in 10) he's ${versusPay(c.surplus_p10_M)}. In a good case (1 in 10) he's ${versusPay(c.surplus_p90_M)}.`,
  };
}

// The backtest checks players who had played this share of the games or less apart from the rest (inside_hurt).
const FEW_GAMES = 0.4;

/** A caution for those players: in the test they beat the good case too often. */
export function fewGames(c: Card) {
  const { gp, team_games } = c.now;
  if (gp > FEW_GAMES * team_games) return null;
  return `He has played ${gp || 'none'} of his team's ${team_games} games this season. Past players who had missed that many beat our good case too often, so his chance may be too low.`;
}

/** Which seasons a card's forecast starts from. Null when every season of the deal has been played. */
export function basis(c: Card) {
  if (!c.projected_from) return null;
  return c.projected_from === seasonNow.season
    ? `this season's games through ${longDate(seasonNow.fetched)} and the two seasons before it`
    : `${c.projected_from} and the two seasons before it`;
}
