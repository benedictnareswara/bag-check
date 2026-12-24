import { fold } from './fold';
import cardsRaw from '../data/cards.json';
import yearsRaw from '../data/card_years.json';
import compsRaw from '../data/comps.json';
import dotsRaw from '../data/dots.json';
import quotesRaw from '../data/quotes.json';
import statsRaw from '../data/player_stats.json';
import faRaw from '../data/fa2027.json';
import btSummaryRaw from '../data/bt_summary.json';
import btCoverageRaw from '../data/bt_coverage.json';
import btCalRaw from '../data/bt_calibration.json';
import btMidseasonRaw from '../data/bt_midseason.json';
import btDealsRaw from '../data/bt_deals.json';
import achillesRaw from '../data/achilles.json';
import modelRaw from '../data/model.json';
import nowRaw from '../data/season_now.json';

export type Card = (typeof cardsRaw)[number];
/** Best chance first; the bigger middle case breaks a tie. */
export const cards = [...cardsRaw].sort((a, b) => b.p_worth_it - a.p_worth_it || b.surplus_p50_M - a.surplus_p50_M);
export const years = yearsRaw;
export const comps = compsRaw;
export const dots = dotsRaw;
export const quotes = quotesRaw;
export const stats = statsRaw;
export const fa2027 = [...faRaw].sort((a, b) => b.four_year_p50_M - a.four_year_p50_M);
export const bt = btSummaryRaw[0];
export const btCoverage = btCoverageRaw;
export const btCalibration = btCalRaw;
/** The same test a third of the way into a season, which is where a December forecast stands. */
export const btMidseason = btMidseasonRaw;
export const btDeals = btDealsRaw;
export const achilles = achillesRaw;
export const model = modelRaw;
/** The season being played, and the date its stats were last read. */
export const seasonNow = nowRaw;
/** Which contracts get a card. Used wherever the site says what it covers. */
export const COVERAGE = `two or more seasons left and average pay of at least ${model.min_pay}% of the cap`;

export const slug = (s: string) =>
  fold(s)
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '');

const BASE = import.meta.env.BASE_URL.replace(/\/$/, '');
export const url = (path: string) => `${BASE}${path.startsWith('/') ? path : '/' + path}`;
export const playerUrl = (name: string) => url(`/players/${slug(name)}/`);
export const teamUrl = (abbr: string) => url(`/teams/${abbr.toLowerCase()}/`);

export const money = (m: number | null | undefined, signed = false) => {
  if (m == null || Number.isNaN(m)) return '–';
  const v = Math.round(m);
  if (v === 0) return '$0';
  const s = `$${Math.abs(v)}M`;
  if (!signed) return v < 0 ? `−${s}` : s;
  return v > 0 ? `+${s}` : v < 0 ? `−${s}` : s;
};
/** Per-game stats always show one decimal, as box scores do: 26.0, not 26. */
export const stat = (x: number | null | undefined) => (x == null ? '–' : x.toFixed(1));
export const pct = (p: number) => `${Math.round(100 * p)}%`;
/** A forecast chance. It comes from a few dozen past players, so it never claims to be certain. */
export const chance = (p: number) => (p > 0.99 ? '>99%' : p < 0.01 ? '<1%' : pct(p));

/** 2026-12-21 as "December 21, 2026". */
export const longDate = (iso: string) =>
  new Date(iso).toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' });

export type Verdict = { key: 'yes' | 'flip' | 'no'; label: string; mark: string };
export const verdict = (p: number): Verdict =>
  p >= 0.6
    ? { key: 'yes', label: 'Likely worth it', mark: '▲' }
    : p >= 0.4
      ? { key: 'flip', label: 'Coin flip', mark: '◆' }
      : { key: 'no', label: 'Unlikely to pay off', mark: '▼' };

export const TEAMS: Record<string, { name: string; color: string }> = {
  ATL: { name: 'Atlanta Hawks', color: '#C8102E' },
  BOS: { name: 'Boston Celtics', color: '#007A33' },
  BKN: { name: 'Brooklyn Nets', color: '#000000' },
  CHA: { name: 'Charlotte Hornets', color: '#1D1160' },
  CHI: { name: 'Chicago Bulls', color: '#A6192E' },
  CLE: { name: 'Cleveland Cavaliers', color: '#860038' },
  DAL: { name: 'Dallas Mavericks', color: '#00538C' },
  DEN: { name: 'Denver Nuggets', color: '#0E2240' },
  DET: { name: 'Detroit Pistons', color: '#1D428A' },
  GSW: { name: 'Golden State Warriors', color: '#1D428A' },
  HOU: { name: 'Houston Rockets', color: '#BA0C2F' },
  IND: { name: 'Indiana Pacers', color: '#002D62' },
  LAC: { name: 'LA Clippers', color: '#1D428A' },
  LAL: { name: 'Los Angeles Lakers', color: '#552583' },
  MEM: { name: 'Memphis Grizzlies', color: '#12173F' },
  MIA: { name: 'Miami Heat', color: '#98002E' },
  MIL: { name: 'Milwaukee Bucks', color: '#00471B' },
  MIN: { name: 'Minnesota Timberwolves', color: '#0C2340' },
  NOP: { name: 'New Orleans Pelicans', color: '#0C2340' },
  NYK: { name: 'New York Knicks', color: '#006BB6' },
  OKC: { name: 'Oklahoma City Thunder', color: '#007AC1' },
  ORL: { name: 'Orlando Magic', color: '#0077C0' },
  PHI: { name: 'Philadelphia 76ers', color: '#006BB6' },
  PHX: { name: 'Phoenix Suns', color: '#1D1160' },
  POR: { name: 'Portland Trail Blazers', color: '#C8102E' },
  SAC: { name: 'Sacramento Kings', color: '#5A2D81' },
  SAS: { name: 'San Antonio Spurs', color: '#000000' },
  TOR: { name: 'Toronto Raptors', color: '#A6192E' },
  UTA: { name: 'Utah Jazz', color: '#002B5C' },
  WAS: { name: 'Washington Wizards', color: '#002B5C' },
};
export const teamName = (t: string) => TEAMS[t]?.name ?? t;
export const teamColor = (t: string) => TEAMS[t]?.color ?? '#3d3a35';
const SUFFIX = /\s+(jr\.?|sr\.?|ii|iii|iv)$/i;
export const initials = (name: string) => {
  const parts = name
    .normalize('NFD')
    .replace(SUFFIX, '')
    .replace(/[^A-Za-z' -]/g, '')
    .split(/[\s-]+/)
    .filter(Boolean);
  return ((parts[0]?.[0] ?? '?') + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase();
};

export const forPlayer = <T extends { player: string }>(rows: T[], name: string) =>
  rows.filter((r) => r.player === name);
export const lastName = (name: string) => name.replace(SUFFIX, '').split(' ').slice(1).join(' ') || name;
