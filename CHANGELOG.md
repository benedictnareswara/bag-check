# Changelog

## Unreleased

- Fixed two tests that stopped the first weekly update: they only passed on the dates they were written with.
- Contracts: Karl-Anthony Towns's extension is in. DeMar DeRozan, Drew Peterson and Gary Trent Jr. are out, after Denver, Chicago and Milwaukee let them go.
- The contract check also names players another team signed after a release.
- New look, like a TV basketball broadcast. Pages open in a dark arena with the title in heavy slanted capitals. Player and team pages carry the team's two colours, the home page introduces the five best chances like a starting lineup, and each contract row starts with a team plate.
- Large photos are tinted in the colour of the player's current team, because many show an old jersey.
- Player pages open with points, rebounds and assists. Rosters list the players with the most minutes first and use short positions (SG/SF).
- Amounts over $1,000M are written in billions.
- The weekly update reads stats from SportsDataverse, which publishes them daily under an open license, and compares them with two other copies. Teams come from NBA.com rosters, so trades and players who were cut show within a week.
- The update checks the new numbers before saving them, tries again on Tuesday and Wednesday if Monday fails, and opens an issue that says what went wrong. Until it's fixed the site keeps the last good numbers.
- "As of" dates are the day the stats were published, not the day we fetched them.
- Every page says how fresh its stats and contracts are.
- Contracts added for Jae'Sean Tate and Jonathan Isaac. Walter Clayton Jr. is out: Memphis cut him, and he's on a two-way deal in Dallas.
- The 2027 free agents page marks restricted free agents, whose teams can match an offer.
- The offer page shows what a deal does to the team's 2027-28 payroll, against the luxury tax line and both aprons, and which other teams would have the cap room to pay it. It also says when his own team could match an offer, and when other teams can't offer the terms.
- The Scorecard has a new test, the largest one: what became of 2,138 offers at the price similar players got.
- The free agents and offer pages say how their chances have done. Pricing everyone who played enough each summer from 2015 on makes 2,138 offers that would be over by now: 30% were expected to pay off, and 31% did.
- The offer page opens on Anthony Black, a restricted free agent in 2027: other teams can make him an offer, and Orlando can match it.
- Similar deals are matched on what teams pay for (points, minutes, assists, rebounds, blocks, age and worth), not mostly on our measure of worth. Davion Mitchell had come out at $24M, above Tyler Herro. The free agents page also shows the range similar deals started in, and marks prices that are probably too low.
- The offer page no longer says any team can give its own player a fifth year or 8% raises. That takes Bird rights.
- 2027 free agents are listed by what similar players signed for, with the chance each one is worth it. Players who can opt out have their own list.
- Search opens the player when you type a name and press Enter before the list has loaded.
- A card says so when its player has missed most of the season, because our ranges have been too narrow for those players.
- Make an offer: pick a player and a 2027-28 contract and see the chance he's worth it at every starting salary, the chance season by season, other lengths and options, and what the 15 most similar players signed for. That middle price missed the real first salary by 3.4% of the cap on 608 past deals, against 4.0% for points per game and age alone.
- Past deals known only by their total now use what was really paid each season. Spread evenly, Giannis Antetokounmpo's 2021 deal started at 41% of the cap, over the 35% maximum.
- Heights and birth dates now come from NBA.com rosters too (SportsDataverse). That filled in 349 missing heights, fixed ages that were a year low, and brought back 178 player-seasons that were left out for having no birth date.
- The similar players named on a page are also closest in size, possessions, assists, rebounds and blocks, each once. Before, Rudy Gobert's closest match was Mike Dunleavy.
- Players far below last season, usually because they're hurt, get a wider range for this season.
- Forecasts read this season's games, updated every week. On 370 past deals judged a third of the way into a season, that cut the Brier score from 0.214 to 0.194.
- A second test covers deals already running, as the cards on the site are: 546 past deals, 1,443 checks, Brier score 0.125 against 0.243 for guessing the average.
- The Scorecard shows a simple lookup on recent worth and age next to the model. On contracts it does almost as well, and the page says so. Claims about aging, options and fair salaries that weren't tested are gone.
- Players who lost last season to injury are judged on how they're playing now. Percentiles never come from a season of under 30 games.
- All-Defensive players' pages say that the stats miss much of their defense. Pages for big, long deals with a low chance say that such chances have been too low.
- This season's rookies on deals averaging 5% of the cap or more have a card. 173 contracts have one.
- Sign One: a daily game. Two past deals from the same season for similar yearly pay; pick the one that gave more back per dollar, against the model's pick. The 102 deals come from published contract terms, checked against salary records.
- This week: who is worth his 2026-27 salary so far, the best bargains, and who moved most since the last update.
- Links to the site now show a preview picture. Each player with a card gets his own, with his 20 futures.
- A share button on every risk card.
- The backtest was too easy, so its scores were too good. It compared players with others from later seasons and used a price curve fitted on every season. Now each forecast uses only seasons that were over when the deal began. The honest scores: 467 deals (was 246), Brier score 0.185 against 0.227 for guessing the average, a skill of 0.18 (the old test said 0.29), and 82% of seasons inside the 8-in-10 range.
- The Scorecard says where the model is weak: on worth-it-or-not alone it ties a simple fitted rule, on the 95 deals checked against news reports it does no better than guessing the average, and it is too harsh on some long deals.
- Fewer errors in the salary history: seasons that listed the next season's pay, pay listed after careers ended, and extensions merged into one deal. 95 of the test deals are checked against news reports and linked.
- Model v3. A regression gives the expected path and 80 similar players give the spread. Its error is 9% lower than v2's on seasons not used to choose its settings. A player's own salary is no longer an input.
- New impact rating in place of Game Score. Its weights are learned from 15,428 games and include the team's margin while a player is on the court. It predicts game margins better in 11 of 13 held-out seasons.
- Prices come from veterans only, because a scale sets rookie pay. Most players are worth more in dollars than before.
- Deals averaging under 5% of the cap no longer get a card: on past small deals the model did worse than guessing. 167 contracts have one.
- Options are decided on what the season just played says about the next one, not with hindsight. Rookie options for 2027-28 were settled in October, so they no longer count as open.
- Damian Lillard and Dejounte Murray get the Achilles adjustment.
- Fixed a unit error: the "typical miss" was a % of the cap a season but was printed as dollars per deal.
- This season's 64 rookies have player pages and roster spots.
- Contracts refreshed for 2026-27 (434 deals, as of December 24, 2026). The old file predated the summer, so it missed new deals and trades and counted options and qualifying offers as real pay.
- Player and team options are modeled on every card. An option for a season that has started counts as settled, so it no longer lets a player "leave" a deal he's playing on.
- Teams follow this season's stats file. Players without a team no longer show on a roster.
- 2027 free agents are players with nothing signed after 2026-27.
- The weekly data job reports contracts that look out of date.
- The Players list and rosters show this season's stats. Plays per 36 minutes is no longer called a share of the team's plays.
- A forecast chance stops at >99% and <1%. The All contracts page starts with the most worth over pay.

## 0.6.0 - 2026-12-24

- New look: black on white, one text font and one headline font. Colour now only means a team or how good a deal is.
- The contract board is a cap sheet: a cell for each season with the salary and the chance he's worth it. On phones the chance is visible without scrolling.
- Player pages say each thing once. The "short version" box, the how-to-read guide, the generated bio and the second stats table are gone.
- "Most likely" is now "middle case", because the number is a median.
- Colleges, initials and per-game decimals fixed; stats carry an NBA.com credit.

## 0.5.0 - 2026-12-12

- Model v2: forecasts recalibrated on the backtest. The 8-in-10 range now holds 81% of real seasons (was 78%), with misses split evenly above (9.8%) and below (9.1%). Brier score 0.138 (was 0.139).
- This season so far: player pages show 2026-27 per-game stats, refreshed by the data job from public copies of NBA.com stats on GitHub. The model still uses complete seasons only.
- Tested and not kept: a steals-plus-blocks defense signal, a minutes-trend breakout signal, other match counts and a logistic recalibration of the chance.

## 0.4.0 - 2026-12-11

- Risk cards for every current contract with two or more seasons left from 2026-27 (228, up from 21). The home board shows big deals ($20M+ a year, or featured); a new All contracts page lists every one.
- Plain-language cards: a "short version" box, a how-to-read guide, "?" explanations and a glossary page.
- Why panel fixed: each reason says "Helps the deal" or "Hurts the deal" in words, names the salary seasons it compares and explains forecast drops. Tested on every card.
- Readability: chart labels are HTML so they don't shrink on phones; no text under 13px, checked on phone and desktop in light and dark.
- "Show the math" on each card, and a "For stats nerds" section on How it works.

## 0.3.0 - 2026-12-11

- Admin view at /admin (Sveltia CMS): edit player bios and photos, Famous last words quotes, tracked contracts and the About page. Every edit is a commit; CI validates it before it deploys.
- CI rebuilds forecasts from the model and content on every run, so content edits go live without a manual step.

- A profile page for every player who has played this season (583), with bio facts, season and career stats, and photos where a freely licensed one exists.
- Player search in the header (accent-insensitive), a filterable players list, and rosters on all 30 team pages.
- Weekly data job that fetches player facts from Wikidata and credited photos from Wikimedia Commons.

## 0.2.0 - 2026-12-11

- Tests and checks: type check, lint, formatting, unit and data tests, link check, end-to-end and accessibility tests, Lighthouse budgets, model tests.
- Model code and editable content moved into this repo.
- Strict Content Security Policy; fonts preloaded to avoid layout shift.
- Accessibility fixes: contrast, scrollable tables reachable by keyboard.

## 0.1.0 - 2026-12-11

- First version: board, player risk cards with the Why panel, teams, 2027 free agents, fun facts, famous last words, scorecard, method and about pages.
