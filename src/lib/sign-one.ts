// Rules for the Sign One game, kept free of the DOM so they can be tested.

export type Deal = {
  name: string;
  from: string;
  to: string;
  years: number;
  before: string;
  /** The team that signed him. */
  team: string;
  age: number;
  ppg: number;
  rpg: number;
  apg: number;
  paid: number;
  worth: number;
  /** What the model expected back per dollar, before the deal started. */
  model: number;
  /** Where the terms of the deal were reported. */
  source: string;
};
export type Round = [string, string];
/** Which games were played, and whether each round was right. Keyed by game number. */
export type Results = Record<string, boolean[]>;

export const ROUNDS = 5;
const DAY = 86_400_000;

/** Game number for a calendar date. Game 1 is the start date; everyone gets the new game at their own midnight. */
export function gameNumber(start: string, today: Date): number {
  const [y, m, d] = start.split('-').map(Number);
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.max(1, Math.round((now - Date.UTC(y, m - 1, d)) / DAY) + 1);
}

/** The game a link asks for, or today's. A game from the future falls back to today's. */
export function requestedGame(search: string, today: number): number {
  const n = Number(new URLSearchParams(search).get('n'));
  return Number.isInteger(n) && n >= 1 && n <= today ? n : today;
}

export const roundsFor = (days: Round[][], game: number): Round[] => days[(game - 1) % days.length];

export const returned = (d: Deal) => d.worth / d.paid;
export const betterOf = (a: Deal, b: Deal): 0 | 1 => (returned(a) >= returned(b) ? 0 : 1);
export const modelPick = (a: Deal, b: Deal): 0 | 1 => (a.model >= b.model ? 0 : 1);

export const perDollar = (d: Deal) => `$${returned(d).toFixed(2)}`;

/** Finished games in a row, counting back from today, or from yesterday if today's isn't finished yet. */
export function streak(results: Results, today: number): number {
  const done = (n: number) => results[n]?.length === ROUNDS;
  let n = done(today) ? today : today - 1;
  let count = 0;
  while (n >= 1 && done(n)) {
    count++;
    n--;
  }
  return count;
}

export const right = (marks: boolean[]) => marks.filter(Boolean).length;

export function shareText(game: number, marks: boolean[], model: number): string {
  return `Sign One ${game}: I got ${right(marks)} of ${ROUNDS}, the model got ${model}.\n${marks.map((m) => (m ? '▲' : '▼')).join('')}`;
}

const OUTLETS: Record<string, string> = {
  'hoopsrumors.com': 'Hoops Rumors',
  'cbssports.com': 'CBS Sports',
  'nba.com': 'NBA.com',
  'slamonline.com': 'SLAM',
};
export const outlet = (source: string) => {
  const host = new URL(source).hostname.replace(/^www\./, '');
  return OUTLETS[host] ?? host;
};
