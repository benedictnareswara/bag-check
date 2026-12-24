import playersRaw from '../data/players.json';
import profilesRaw from '../data/profiles.json';
import overridesRaw from '../../content/players.json';
import { cards, slug, stat, teamName, type Card } from './data';

type Season = (typeof playersRaw)[number]['seasons'][number];
export type Photo = {
  file: string;
  width?: number;
  height?: number;
  author: string;
  license: string;
  license_url?: string | null;
  source_url?: string | null;
};
type Facts = {
  wikidata?: string;
  positions?: string[];
  colleges?: string[];
  country?: string | null;
  draft_team?: string | null;
  draft_year?: number | null;
  draft_pick?: number | null;
  photo?: Photo;
};
type Override = {
  name: string;
  bio?: string;
  position?: string;
  photo?: string;
  photo_author?: string;
  photo_license?: string;
  photo_license_url?: string;
  photo_source?: string;
  hide_photo?: boolean;
};

export type Player = {
  pid: number;
  name: string;
  slug: string;
  team: string;
  active: boolean;
  age: number | null;
  height_in: number | null;
  birthdate: string | null;
  first_season: string;
  career: {
    gp: number;
    ppg: number | null;
    rpg: number | null;
    apg: number | null;
    spg: number | null;
    bpg: number | null;
  };
  seasons: Season[];
  now: Season | null;
  position: string | null;
  college: string | null;
  country: string | null;
  draft: { team: string; year: number | null; pick: number | null } | null;
  photo: Photo | null;
  bio: string;
  bioIsCustom: boolean;
  card: Card | null;
};

const profiles = profilesRaw as Record<string, Facts>;
const overrides = new Map((overridesRaw.players as Override[]).map((o) => [slug(o.name), o]));
const cardBySlug = new Map(cards.map((c) => [slug(c.player), c]));

export const feet = (inches: number | null) => (inches ? `${Math.floor(inches / 12)}-${inches % 12}` : null);
const ordinal = (n: number) => {
  const s = ['th', 'st', 'nd', 'rd'];
  const v = n % 100;
  return n + (s[(v - 20) % 10] || s[v] || s[0]);
};
const POS: Record<string, string> = {
  'point guard': 'guard',
  'shooting guard': 'guard',
  'small forward': 'forward',
  'power forward': 'forward',
  center: 'center',
};
const cleanPosition = (ps: string[] = []) => {
  const known = ps.map((p) => p.toLowerCase()).filter((p) => p in POS || p === 'guard' || p === 'forward');
  return known.length ? known.slice(0, 2).join(' and ') : null;
};

// Wikidata's "educated at" mixes high schools in with colleges. Keep the colleges; the last one is the most recent.
export const collegeFrom = (places: string[] = []) =>
  places
    .filter((s) => /university|college|institute of technology|\btech$/i.test(s) && !/school|academy|\bprep/i.test(s))
    .at(-1) ?? null;

export function bioFor(p: Omit<Player, 'bio' | 'bioIsCustom'>): string {
  const parts: string[] = [];
  const h = feet(p.height_in);
  const role = p.position ?? 'player';
  parts.push(
    `${p.name} is a ${h ? `${h} ` : ''}${role} ${p.active ? 'for' : 'who last played for'} the ${teamName(p.team)}.`,
  );
  if (p.draft?.year && p.draft.pick) {
    parts.push(
      `He was picked ${ordinal(p.draft.pick)} in the ${p.draft.year} draft by the ${p.draft.team}${p.college ? `, out of ${p.college}` : ''}.`,
    );
  } else if (p.college) {
    parts.push(`He played college basketball at ${p.college}.`);
  }
  if (p.country && !/united states/i.test(p.country)) parts.push(`He is from ${p.country}.`);
  const last = p.seasons[p.seasons.length - 1];
  if (last && last.gp)
    parts.push(
      `In ${last.season} he averaged ${stat(last.ppg)} points, ${stat(last.rpg)} rebounds and ${stat(last.apg)} assists in ${last.gp} games.`,
    );
  if (p.now && p.now.gp)
    parts.push(
      `So far in ${p.now.season}, he's averaging ${stat(p.now.ppg)} points, ${stat(p.now.rpg)} rebounds and ${stat(p.now.apg)} assists in ${p.now.gp} games.`,
    );
  return parts.join(' ');
}

export const players: Player[] = playersRaw.map((raw) => {
  const f = profiles[String(raw.pid)] ?? {};
  const o = overrides.get(raw.slug);
  let photo: Photo | null = f.photo ?? null;
  if (o?.hide_photo) photo = null;
  if (o?.photo && o.photo_author && o.photo_license)
    photo = {
      file: o.photo.replace(/^\/(bag-check\/)?/, ''),
      author: o.photo_author,
      license: o.photo_license,
      license_url: o.photo_license_url,
      source_url: o.photo_source,
    };
  const base = {
    ...raw,
    now: (raw.now as Season | null) ?? null,
    position: o?.position ?? cleanPosition(f.positions),
    college: collegeFrom(f.colleges),
    country: f.country ?? null,
    draft: f.draft_team ? { team: f.draft_team, year: f.draft_year ?? null, pick: f.draft_pick ?? null } : null,
    photo,
    card: cardBySlug.get(raw.slug) ?? null,
  };
  const custom = o?.bio?.trim();
  return { ...base, bio: custom || bioFor(base), bioIsCustom: Boolean(custom) };
});

export const playerBySlug = new Map(players.map((p) => [p.slug, p]));
export const roster = (team: string) => players.filter((p) => p.active && p.team === team);
