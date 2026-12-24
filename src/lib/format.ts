// How numbers are written on the site. Free of data, so scripts in the browser can use it too.

export const money = (m: number | null | undefined, signed = false) => {
  if (m == null || Number.isNaN(m)) return '–';
  const v = Math.round(m);
  if (v === 0) return '$0';
  const s = Math.abs(v) >= 1000 ? `$${(Math.abs(v) / 1000).toFixed(2)}B` : `$${Math.abs(v)}M`;
  if (!signed) return v < 0 ? `−${s}` : s;
  return v > 0 ? `+${s}` : v < 0 ? `−${s}` : s;
};
/** Per-game stats always show one decimal, as box scores do: 26.0, not 26. */
export const stat = (x: number | null | undefined) => (x == null ? '–' : x.toFixed(1));
const percent = (p: number) => Math.round(100 * p);
export const pct = (p: number) => `${percent(p)}%`;
/** A forecast chance. It comes from a few dozen past players, so it never claims to be certain. */
export const chance = (p: number) => (p > 0.99 ? '>99%' : p < 0.01 ? '<1%' : pct(p));

export type Verdict = { key: 'yes' | 'flip' | 'no'; label: string; mark: string };
/** Labels and colours go by the percentage shown, so a 39.6% that reads 40% counts as 40%. */
export const verdict = (p: number): Verdict =>
  percent(p) >= 60
    ? { key: 'yes', label: 'Likely worth it', mark: '▲' }
    : percent(p) >= 40
      ? { key: 'flip', label: 'Coin flip', mark: '◆' }
      : { key: 'no', label: 'Unlikely to pay off', mark: '▼' };

/** A cell's colour, 1 (80% or more) to 5 (under 20%). */
export const shade = (p: number) => 5 - Math.min(4, Math.floor(percent(p) / 20));

/** 2027 as 2026-27: the data names a season by the year it ends. */
export const seasonLabel = (endYear: number) => `${endYear - 1}-${String(endYear).slice(2)}`;
