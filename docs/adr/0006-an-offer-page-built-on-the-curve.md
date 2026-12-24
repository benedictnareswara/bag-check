# 6. An offer page built on the whole curve, not one price

Date: 2026-12-24. Status: accepted.

## Context

A front office asks a different question from a fan: not "was this deal worth it" but "what should we offer". The obvious
page prints a fair price. We tested that price first.

## Evidence

- On 467 past deals the middle case missed what a player turned out to be worth by $16.5M a deal. A lookup on recent worth
  and age missed by $16.7M, and what teams paid by $20.5M. So our price is no better than something anyone can do in a
  spreadsheet.
- The range holds up: deals bought at or under the middle case paid off 64% of the time, and those at over 1.5 times it 16%.
- What similar players signed for does better than the lookup, by a little. The middle first salary of the 15 most similar
  signers before a deal missed the real one by 3.8% of the cap, against 4.2% (609 deals from 2016-17 on). It comes in low
  for stars, and on deals starting at 24% of the cap or more the lookup does as well (6.7% against 6.8%, 91 deals).

## Decision

- The page shows the chance at every starting salary, and leaves the choice of price to the reader.
- Next to it, the range where similar players' deals started, and each of those deals with what it gave back.
- Players the league has too few of are left out: LeBron James at 43 had 10 past players to compare with, not 80.
- Players who can sign in 2027 come first. For anyone already signed, the page calls the offer a what-if.
- Offers stay inside the league's rules for length, raises and maximum salary. Awards that raise a player's maximum aren't in
  our data, so the page says it leaves them out.
- The browser does the sums (`src/lib/offer.ts`) from each player's 80 paths. `export_offers.py` works out three offers with
  the model's own code, and a unit test holds the page to them.

## Limits

Option values are untested, because salary records don't show options. Tax, aprons, fit and medical reports aren't in it.
