import playersRaw from '../data/players.json';
import profilesRaw from '../data/profiles.json';
import overridesRaw from '../../content/players.json';
import { cards, slug, type Card } from './data';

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
  /** Written in the admin view. Most players have none. */
  bio: string | null;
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
/** "shooting guard and small forward" as a box score has it: SG/SF. */
export const shortPosition = (position: string | null) =>
  position
    ?.split(' and ')
    .map((p) =>
      p
        .split(' ')
        .map((word) => word[0].toUpperCase())
        .join(''),
    )
    .join('/');
const cleanPosition = (ps: string[] = []) => {
  const known = ps.map((p) => p.toLowerCase()).filter((p) => p in POS || p === 'guard' || p === 'forward');
  // "forward" adds nothing next to "power forward".
  const exact = known.filter((p) => !known.some((q) => q.endsWith(` ${p}`)));
  return exact.length ? exact.slice(0, 2).join(' and ') : null;
};

// Wikidata's "educated at" mixes high schools in with colleges. Keep the colleges; the last one is the most recent.
export const collegeFrom = (places: string[] = []) =>
  places
    .filter((s) => /university|college|institute of technology|\btech$/i.test(s) && !/school|academy|\bprep/i.test(s))
    .at(-1) ?? null;

/** "6-2 point guard, 29. Villanova University. Drafted in 2018." Skips whatever isn't known. */
export function describe(p: Pick<Player, 'height_in' | 'position' | 'age' | 'college' | 'draft' | 'country'>): string {
  const who = [feet(p.height_in), p.position].filter(Boolean).join(' ');
  const pick = p.draft?.pick ? ` ${ordinal(p.draft.pick)}` : '';
  return [
    who ? [who, p.age].filter(Boolean).join(', ') : p.age && `${p.age} years old`,
    p.college,
    p.draft?.year && `Drafted${pick} in ${p.draft.year}`,
    p.country && !/united states/i.test(p.country) && `From ${p.country}`,
  ]
    .filter(Boolean)
    .map((part) => `${part}.`)
    .join(' ')
    .replace(/^./, (ch) => ch.toUpperCase());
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
  return {
    ...raw,
    now: (raw.now as Season | null) ?? null,
    position: o?.position ?? cleanPosition(f.positions),
    college: collegeFrom(f.colleges),
    country: f.country ?? null,
    draft: f.draft_team ? { team: f.draft_team, year: f.draft_year ?? null, pick: f.draft_pick ?? null } : null,
    photo,
    bio: o?.bio?.trim() || null,
    card: cardBySlug.get(raw.slug) ?? null,
  };
});

export const playerBySlug = new Map(players.map((p) => [p.slug, p]));
export const roster = (team: string) => players.filter((p) => p.active && p.team === team);
