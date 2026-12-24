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
- What similar players signed for is the better guide to price. At first we matched signers on our own measure of worth, and
  Davion Mitchell came out at $24M, above Tyler Herro. Teams pay for points and minutes too: points per game tracks first
  salaries better (correlation 0.81) than our worth does (0.78). So deals are now matched on the price a player's numbers
  usually bring (`usual_price` in `signings.py`), then on height, assists, rebounds and blocks.
- The middle first salary of the 15 matched deals missed the real one by 3.4% of the cap (609 deals from 2016-17 on, each
  matched only with earlier ones). Matching on worth missed by 3.8%, and points per game and age alone by 4.0%. The gain over
  points and age is 0.4 to 0.9 points (95%, resampling players). It holds in both halves (4.1% against 4.6% through 2020-21,
  2.9% against 3.6% after), on fifth-season deals (3.0% against 3.4%) and after seasons of 40 games or fewer (3.5% against
  3.9%). On deals starting at 24% of the cap or more it misses by 5.0%, nearly always low.
- 45% of real first salaries landed in the middle half of the matched deals, so the range is shown beside the price.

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
