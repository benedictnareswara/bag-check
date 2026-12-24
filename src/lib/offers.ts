// The players the offer page can price, and the past deals it compares them with.
import raw from '../data/offers.json';
import { slug } from './data';
import type { Futures } from './offer';

/** A past deal. `pay` is its first salary in % of the cap; `back` is worth per $1 paid, null before a season is over. */
export type PastDeal = { name: string; began: string; pay: number; back: number | null; over: boolean };
export type Target = Futures & {
  name: string;
  team: string;
  /** In the first season of the offer. */
  age: number;
  salary_M: number | null;
  /** What he's already owed in the first season of the offer, if anything, and who decides on it. */
  next_M: number | null;
  next_option: string;
  /** Seasons in the league by the time the offer starts, and the most it can start at. */
  service: number;
  max_share: number;
  max_M: number;
  similar: number[];
};

export const targets = raw.players as Target[];
export const deals = raw.deals as Record<string, PastDeal>;
export const { seasons, caps_M: caps, min_M: min, too_few: tooFew, test, checks } = raw;
const slugs = new Set(targets.map((t) => slug(t.name)));
/** Free to sign for the first season of the offer: nothing signed for it yet, or a player option on it. */
export const isFree = (t: Target) => t.next_M == null || t.next_option === 'PO';
export const canOffer = (playerSlug: string) => slugs.has(playerSlug);
