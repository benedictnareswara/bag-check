// How numbers are written on the site. Free of data, so scripts in the browser can use it too.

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

export type Verdict = { key: 'yes' | 'flip' | 'no'; label: string; mark: string };
export const verdict = (p: number): Verdict =>
  p >= 0.6
    ? { key: 'yes', label: 'Likely worth it', mark: '▲' }
    : p >= 0.4
      ? { key: 'flip', label: 'Coin flip', mark: '◆' }
      : { key: 'no', label: 'Unlikely to pay off', mark: '▼' };

/** 2027 as 2026-27: the data names a season by the year it ends. */
export const seasonLabel = (endYear: number) => `${endYear - 1}-${String(endYear).slice(2)}`;
