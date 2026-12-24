/** Lower case without accents, so typing "jokic" finds Jokić. Used at build time and in the browser. */
export const fold = (s: string) =>
  s
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim();
