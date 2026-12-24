// What an offer is worth, worked out from a player's 80 possible futures. Kept free of the DOM so it can be tested.
// The same sums as risk_card in model/riskcard/card.py.

export type Option = '' | 'PO' | 'TO';
export type Offer = {
  /** First salary, in $M. */
  start: number;
  years: number;
  /** Yearly raise, as a share of the first salary. */
  raise: number;
  /** Who decides on the last season. */
  option: Option;
};
export type Futures = {
  /** How much each future counts: more for futures taken from players more like him. */
  weights: number[];
  /** What he's worth, by season, then future, in tenths of a % of the cap. */
  worth: number[][];
};

export const RAISES = [0.08, 0.05, 0, -0.05, -0.08];
export const MAX_YEARS = 5;

export const salaries = ({ start, years, raise }: Offer) =>
  Array.from({ length: years }, (_, i) => start * (1 + raise * i));
export const total = (offer: Offer) => sum(salaries(offer));
const sum = (xs: number[]) => xs.reduce((a, b) => a + b, 0);

/** The value with the given share of the weight below it. */
export function quantile(values: number[], weights: number[], q: number): number {
  const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const all = sum(weights);
  let below = 0;
  let last: [number, number] | null = null;
  for (const i of order) {
    const at = (below + weights[i] / 2) / all;
    if (at >= q) return last ? last[1] + ((values[i] - last[1]) * (q - last[0])) / (at - last[0]) : values[i];
    below += weights[i];
    last = [at, values[i]];
  }
  return last![1];
}

/** What one season says to expect of the next: a weighted straight-line fit across the futures. */
function outlook(before: number[], after: number[], weights: number[]): number[] {
  const all = sum(weights);
  const mean = (xs: number[]) => sum(xs.map((x, i) => x * weights[i])) / all;
  const [x, y] = [mean(before), mean(after)];
  const spread = mean(before.map((b) => (b - x) ** 2));
  const slope = spread > 0 ? mean(before.map((b, i) => (b - x) * (after[i] - y))) / spread : 0;
  return before.map((b) => y + slope * (b - x));
}

export function judge({ weights, worth }: Futures, offer: Offer, caps: number[]) {
  const pay = salaries(offer);
  const value = pay.map((_, y) => worth[y].map((w) => (w * caps[y]) / 1000));
  const all = sum(weights);
  const share = (test: (future: number) => boolean) => sum(weights.filter((_, i) => test(i))) / all;

  // An option is decided before its season, on what the season before says about it: the player leaves if he's
  // expected to be worth more than it pays, the team lets him go if less.
  const last = offer.years - 1;
  let gone = weights.map(() => false);
  if (offer.option && last > 0) {
    const next = outlook(value[last - 1], value[last], weights);
    gone = next.map((v) => (offer.option === 'PO' ? v > pay[last] : v < pay[last]));
  }
  const gain = weights.map((_, i) => sum(pay.map((p, y) => (y === last && gone[i] ? 0 : value[y][i] - p))));
  return {
    chance: share((i) => gain[i] >= 0),
    /** Worth minus pay over the deal in the bad, middle and good case, in $M. */
    cases: [0.1, 0.5, 0.9].map((q) => quantile(gain, weights, q)),
    /** The same, averaged over every future. */
    average: sum(gain.map((g, i) => g * weights[i])) / all,
    seasons: pay.map((salary, y) => ({ salary, chance: share((i) => value[y][i] >= salary) })),
    /** Chance the last season isn't played out. */
    ends: share((i) => gone[i]),
  };
}

/** The middle and the middle half of a plain list. */
export const spread = (xs: number[]) => {
  const even = xs.map(() => 1);
  return [0.25, 0.5, 0.75].map((q) => quantile(xs, even, q));
};

/** A first salary to a tenth of a million, inside what a player can be offered. */
export const allowed = (start: number, min: number, max: number) =>
  Math.min(max, Math.max(min, Math.round(start * 10) / 10));

/** The offer to open on: four years with 5% raises, or two for a player of 35 or older. */
export const usualOffer = (start: number, age: number): Offer => ({
  start,
  years: age >= 35 ? 2 : 4,
  raise: 0.05,
  option: '',
});

/** The offer a link describes, kept inside what the page allows. */
export function fromLink(search: string, usual: Offer, min: number, max: number): Offer {
  const q = new URLSearchParams(search);
  const number = (key: string, or: number) => (q.get(key) ? Number(q.get(key)) : or);
  const years = number('years', usual.years);
  const raise = number('raise', usual.raise * 100) / 100;
  const option = q.get('option') as Option | null;
  const start = number('pay', usual.start);
  return {
    start: Number.isFinite(start) ? Math.min(max, Math.max(min, start)) : usual.start,
    years: Number.isInteger(years) && years >= 1 && years <= MAX_YEARS ? years : usual.years,
    raise: RAISES.includes(raise) ? raise : usual.raise,
    option: option === 'PO' || option === 'TO' ? option : '',
  };
}

export const toLink = (slug: string, o: Offer) => {
  const q = new URLSearchParams({
    p: slug,
    pay: String(o.start),
    years: String(o.years),
    raise: String(o.raise * 100),
  });
  if (o.option) q.set('option', o.option);
  return `?${q}`;
};
