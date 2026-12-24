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
  usually bring (`usual_price` in `signings.py`), then on height, assists, rebounds and blocks. Mitchell's own price is
  still shaky: it runs from $13M to $20M with other reasonable settings, while Herro's stays between $36M and $39M.
- The middle first salary of the 15 matched deals missed the real one by 3.4% of the cap (608 deals from 2016-17 on, each
  matched only with earlier ones). Matching on worth missed by 3.8%, and points per game and age alone by 4.0%. The gain over
  points and age is 0.4 to 0.9 points (95%, resampling players). It holds in both halves (4.1% against 4.6% through 2020-21,
  2.9% against 3.6% after), on fifth-season deals (3.0% against 3.4%) and after seasons of 40 games or fewer (3.5% against
  3.9%). On deals starting at 24% of the cap or more it misses by 5.0%, nearly always low.
- The usual price alone misses by 3.5%, about the same. The matched deals are there so a reader can check the names. They don't
  add accuracy.
- Some players are better than nearly everyone who signed near their age, so their matches are lesser players. Where a
  player's usual price beats his matches' by 3% of the cap or more, the middle deal was too low on 30 of 34 past deals, by
  4.6% of the cap on average. The pages mark those prices as probably low. Kevin Durant is one. We picked the 3% after
  seeing these deals.
- The test covers multi-year deals only, so it can't see players who settle for one cheap year. Gary Trent Jr. in 2024 is
  priced at 18% of the cap and signed for one year near the minimum.
- The chance at that price holds up. Each summer from 2015 on, we priced everyone with 500 minutes as the site prices him,
  whatever he signed next. That makes 2,138 offers to 572 players that would be over by now: four-year ones up to summer 2022
  and two-year ones, for older players, up to 2024. The forecast expected 30% to pay off and 31% did (95% interval for
  the gap, resampling players: 1 point under to 4 over). It fits at every level: 5% expected and 7% paid off for chances under
  10%, 49% and 49% from 40% to 60%, 87% and 91% over 80%.
- The lookup on worth and age is nearly as good there too: a Brier score of 0.179 against 0.167, and 0.214 for guessing the
  average. All of that gain comes from deals starting by 2018-19. Since then it's 0.168 against 0.165, which could be chance.
- 45% of real first salaries landed in the middle half of the matched deals, so the range is shown beside the price.

- Payrolls: our 2027-28 totals match Armchair GM's team pages, apart from rookie options teams declined in October that it
  still lists, Austin Reaves's salary, and pages saved before a trade or signing. ESPN's Bobby Marks named nine teams that could have cap room in 2027
  (https://africa.espn.com/nba/story/_/id/49522331/nba-free-agency-2027-preview-bobby-marks-stars-teams-salary-cap-extension-decisions).
  All nine have room in ours. The two we add, Charlotte and Denver, made room by declining an option and trading Aaron
  Gordon.

## Decision

- The page shows the chance at every starting salary, and leaves the choice of price to the reader.
- Next to it, the range where similar players' deals started, and each of those deals with what it gave back.
- Players the league has too few of are left out: LeBron James at 43 had 10 past players to compare with, not 80.
- Players who can sign in 2027 come first. For anyone already signed, the page calls the offer a what-if.
- Offers stay inside the league's rules for length, raises and maximum salary. Awards that raise a player's maximum aren't in
  our data, so the page says it leaves them out.
- The browser does the sums (`src/lib/offer.ts`) from each player's 80 paths. `export_offers.py` works out three offers with
  the model's own code, and a unit test holds the page to them.
- The page adds the offer to his team's 2027-28 payroll, fills the roster to 14 with minimum players, and sets the total
  against the luxury tax line and both aprons. It also lists the teams with the cap room to pay him, with every option counted and with none.
- Players Hoops Rumors lists as possible restricted free agents are marked `RFA` in the contracts file, so the page can say
  that their team could match an offer.

## Limits

Cap room assumes a team lets its free agents go. The lower figure counts every option, the higher one none, and which
options are picked up is anyone's guess in December. Non-guaranteed seasons count in full. The dead money
(`model/data/sources/dead_money_2027-28.csv`) was collected by hand on December 24, 2026, so refresh it with the contracts.

The prices ignore Bird rights, which limit what a team over the cap can pay its own player. Bobby Marks puts Minnesota's
largest offer to Jonathan Kuminga in 2027 at $7.2M to start, where similar players' deals say about $21M.

Option values are untested, because salary records don't show options. The tax bill itself, fit and medical reports
aren't in it.
