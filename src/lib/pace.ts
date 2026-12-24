// This season's worth against this season's pay, sorted into the lists on the This week page.
import raw from '../data/season_pace.json';

export type Pace = {
  pid: number;
  name: string;
  team: string;
  gp: number;
  salary_M: number;
  worth_M: number;
  /** Worth at the previous update. Null for a player who hadn't played yet. */
  was_M: number | null;
};

export const BIG_PAY_M = 20;
export const gap = (p: Pace) => p.worth_M - p.salary_M;
export const change = (p: Pace) => (p.was_M == null ? 0 : p.worth_M - p.was_M);

const top = (rows: Pace[], score: (p: Pace) => number, n: number) =>
  rows
    .filter((p) => score(p) > 0)
    .sort((a, b) => score(b) - score(a))
    .slice(0, n);

/** Players who missed more than half the games are left out: for them the gap is about injury, not play. */
export function lists(players: Pace[], games: number) {
  const regulars = players.filter((p) => p.gp >= games / 2);
  const big = regulars.filter((p) => p.salary_M >= BIG_PAY_M);
  return {
    big: big.length,
    earning: big.filter((p) => gap(p) >= 0).length,
    above: top(big, gap, 8),
    below: top(big, (p) => -gap(p), 8),
    bargains: top(
      regulars.filter((p) => p.salary_M < BIG_PAY_M),
      gap,
      8,
    ),
    up: top(regulars, change, 5),
    down: top(regulars, (p) => -change(p), 5),
  };
}

export const season = raw as { season: string; as_of: string; since: string; games: number; players: Pace[] };

export const shortDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
