import { bt, model, pct } from './data';

export const GLOSSARY = {
  verdict: {
    term: 'Verdict',
    short:
      'Our call on the whole contract: likely worth it (6 or more in 10), a coin flip (4 to 6 in 10), or unlikely (under 4 in 10).',
    long: 'We play out 20 equally likely futures for the player. The verdict is how many of them end with the team getting more value than it pays: 12 or more of 20 is "likely worth it", 8 to 11 is a "coin flip", and fewer than 8 is "unlikely to pay off".',
  },
  futures: {
    term: 'Possible futures',
    short: 'We play out 20 equally likely ways his next seasons could go, based on what happened to similar players.',
    long: `Each dot on a card is one of 20 equally likely outcomes for the whole contract. They come from what happened after the ${model.comps} most similar seasons by past players about his age: some got better, some held steady, some declined or got hurt.`,
  },
  worth: {
    term: "What he's worth",
    short: 'What teams usually pay for the production he gives in a season, in dollars.',
    long: 'We score each season by how much a player produces above a replacement-level player, using box-score stats, minutes and how his team does while he plays. Then we look at what teams usually pay veterans for that much production. For stars, it is at least their share of what the league spends, because max-contract rules cap their pay.',
  },
  value_vs_pay: {
    term: "Worth more or less than he's paid",
    short: "What he's worth minus his salary, added up over the contract. Above zero means the team got a good deal.",
    long: 'For each season we take what his production is worth and subtract his salary, then add up the seasons of the contract. A positive number means the team gets more than it pays for.',
  },
  likely: {
    term: 'Middle case',
    short: 'The middle of the 20 possible futures: half turn out better, half worse.',
    long: 'The middle case is the median of the 20 possible futures. It is our single best guess, but the real result is often well above or below it, so we always show the bad and good cases too.',
  },
  cases: {
    term: 'Bad case and good case',
    short: 'Results so bad (or so good) that only about 1 future in 10 is worse (or better).',
    long: `The bad case is the 10th percentile and the good case is the 90th. Together they mark the likely range: about 8 in 10 real results should land between them. In our tests on past contracts, ${pct(bt.inside)} did.`,
  },
  range: {
    term: 'Likely range',
    short: `Where about 8 in 10 results should land for a season. On past contracts, ${pct(bt.inside)} did.`,
    long: 'The shaded bar on each season shows the range between the bad case and the good case for that season.',
  },
  similar: {
    term: 'Players most like him',
    short: 'Past players who, at the same age, had the most similar production, role and size.',
    long: 'We compare players at about the same age (within two years) on production and its trend, minutes, possessions used and height. Salary is not used, so a bigger contract cannot make a player look better. Their next seasons are what the possible futures are built from. The ones we name are also the closest in assists, rebounds and blocks. The match score is out of 100.',
  },
  options: {
    term: 'Player and team options',
    short: 'A final season the player (PO) or team (TO) can choose to cancel.',
    long: 'In each possible future, a player opts out if he is worth more than his salary, and a team declines its option if he is worth less. Seasons after that point do not count for or against the deal.',
  },
} as const;

let termCount = 0;
/** Unique, build-stable id for a popover. */
export const termId = (id: string) => `t-${id}-${++termCount}`;
