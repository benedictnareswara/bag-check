// The players the offer page can price, and the past deals it compares them with.
import raw from '../data/offers.json';
import { slug, url } from './data';
import { allowed, judge, spread, total, usualOffer, type Futures } from './offer';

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
  /** RFA: nothing signed, and he can be a restricted free agent, so his team could match an offer. */
  next_option: '' | 'PO' | 'TO' | 'RFA';
  /** Seasons in the league by the time the offer starts, and the most it can start at. */
  service: number;
  max_share: number;
  max_M: number;
  /** Similar players' deals are probably too low a guide: few signers near his age were this good. */
  low: boolean;
  similar: number[];
};

export const targets = raw.players as Target[];
export const deals = raw.deals as Record<string, PastDeal>;
/** `test`: the similar deals' price against the real one. `chances`: the chance at that price against what happened. */
export const { seasons, caps_M: caps, min_M: min, test, chances, checks } = raw;
/** Every team's payroll for the first season of the offer, and what the league holds it against. */
export const { payrolls, lines } = raw;
/** Says who can't be priced, for the pages that list everyone else. */
export const leftOut = raw.too_few.length
  ? `${new Intl.ListFormat('en').format(raw.too_few)} ${raw.too_few.length > 1 ? 'are' : 'is'} left out, because too few players have lasted that long to compare with.`
  : '';
const slugs = new Set(targets.map((t) => slug(t.name)));
/** Free to sign for the first season of the offer: nothing signed for it yet, or a player option on it. */
export const isFree = (t: Target) => t.next_M == null || t.next_option === 'PO';
export const canOffer = (playerSlug: string) => slugs.has(playerSlug);

/** Every player at the price similar players signed for, highest first. `similarPay` is where the middle half of
 * similar deals started, `cases` is his worth over the deal. */
export const priced = targets
  .map((t) => {
    const [low, middle, high] = spread(t.similar.map((id) => (deals[id].pay * caps[0]) / 100));
    const offer = usualOffer(allowed(middle, min, t.max_M), t.age);
    return {
      ...t,
      page: url(`/offer/?p=${slug(t.name)}`),
      start: offer.start,
      similarPay: [low, high],
      years: offer.years,
      total: total(offer),
      chance: judge(t, offer, caps).chance,
      cases: judge(t, { ...offer, start: 0 }, caps).cases,
    };
  })
  .sort((a, b) => b.start - a.start);
export type Priced = (typeof priced)[number];
