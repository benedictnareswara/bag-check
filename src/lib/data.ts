import { fold } from './fold';
export * from './format';
import cardsRaw from '../data/cards.json';
import yearsRaw from '../data/card_years.json';
import compsRaw from '../data/comps.json';
import dotsRaw from '../data/dots.json';
import quotesRaw from '../data/quotes.json';
import statsRaw from '../data/player_stats.json';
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

/** 2026-12-21 as "December 21, 2026". */
export const longDate = (iso: string) =>
  new Date(iso).toLocaleDateString('en-US', { dateStyle: 'long', timeZone: 'UTC' });

export const TEAMS: Record<string, { name: string; color: string; trim: string }> = {
  ATL: { name: 'Atlanta Hawks', color: '#C8102E', trim: '#FDB927' },
  BOS: { name: 'Boston Celtics', color: '#007A33', trim: '#BA9653' },
  BKN: { name: 'Brooklyn Nets', color: '#000000', trim: '#FFFFFF' },
  CHA: { name: 'Charlotte Hornets', color: '#1D1160', trim: '#00A3AD' },
  CHI: { name: 'Chicago Bulls', color: '#A6192E', trim: '#FFFFFF' },
  CLE: { name: 'Cleveland Cavaliers', color: '#860038', trim: '#FDBB30' },
  DAL: { name: 'Dallas Mavericks', color: '#00538C', trim: '#B8C4CA' },
  DEN: { name: 'Denver Nuggets', color: '#0E2240', trim: '#FEC524' },
  DET: { name: 'Detroit Pistons', color: '#1D428A', trim: '#C8102E' },
  GSW: { name: 'Golden State Warriors', color: '#1D428A', trim: '#FFC72C' },
  HOU: { name: 'Houston Rockets', color: '#BA0C2F', trim: '#C4CED4' },
  IND: { name: 'Indiana Pacers', color: '#002D62', trim: '#FDBB30' },
  LAC: { name: 'LA Clippers', color: '#1D428A', trim: '#C8102E' },
  LAL: { name: 'Los Angeles Lakers', color: '#552583', trim: '#FDB927' },
  MEM: { name: 'Memphis Grizzlies', color: '#12173F', trim: '#5D76A9' },
  MIA: { name: 'Miami Heat', color: '#98002E', trim: '#F9A01B' },
  MIL: { name: 'Milwaukee Bucks', color: '#00471B', trim: '#EEE1C6' },
  MIN: { name: 'Minnesota Timberwolves', color: '#0C2340', trim: '#78BE20' },
  NOP: { name: 'New Orleans Pelicans', color: '#0C2340', trim: '#C8A15A' },
  NYK: { name: 'New York Knicks', color: '#006BB6', trim: '#F58426' },
  OKC: { name: 'Oklahoma City Thunder', color: '#007AC1', trim: '#EF3B24' },
  ORL: { name: 'Orlando Magic', color: '#0077C0', trim: '#C4CED4' },
  PHI: { name: 'Philadelphia 76ers', color: '#006BB6', trim: '#ED174C' },
  PHX: { name: 'Phoenix Suns', color: '#1D1160', trim: '#E56020' },
  POR: { name: 'Portland Trail Blazers', color: '#C8102E', trim: '#FFFFFF' },
  SAC: { name: 'Sacramento Kings', color: '#5A2D81', trim: '#A7B0B5' },
  SAS: { name: 'San Antonio Spurs', color: '#000000', trim: '#C4CED4' },
  TOR: { name: 'Toronto Raptors', color: '#A6192E', trim: '#FFFFFF' },
  UTA: { name: 'Utah Jazz', color: '#002B5C', trim: '#F9A01B' },
  WAS: { name: 'Washington Wizards', color: '#002B5C', trim: '#E31837' },
};
export const teamName = (t: string) => TEAMS[t]?.name ?? t;
export const teamColor = (t: string) => TEAMS[t]?.color ?? '#3d3a35';
export const teamTrim = (t: string) => TEAMS[t]?.trim ?? '#fff';
/** The team's two colours, as CSS variables for any slab. */
export const teamStyle = (t: string) => `--team:${teamColor(t)};--trim:${teamTrim(t)}`;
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
