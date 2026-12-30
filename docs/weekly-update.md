# The weekly update

The site refreshes itself every Monday. It costs nothing: GitHub runs the job and hosts the site free for public repositories, and every data source is free.

## What changes, and when

| What                                                  | Source                                                     | When                            |
| ----------------------------------------------------- | ---------------------------------------------------------- | ------------------------------- |
| Stats, forecasts, This week, offers, 2027 free agents | NBA.com stats from SportsDataverse, with two backup copies | Every Monday                    |
| Teams, after trades and cuts                          | NBA.com rosters from SportsDataverse                       | Every Monday                    |
| Heights, birth dates, photos, bios                    | SportsDataverse, Wikidata, Wikimedia Commons               | Every Monday                    |
| Pay and options of new deals and extensions           | Looked up by hand, with a source for each                  | When the Monday check lists one |
| Money owed to players who were waived                 | Looked up by hand                                          | When the Monday check lists one |
| Cap and tax lines, options, restricted free agents    | Looked up by hand                                          | Late June and July              |

`.github/workflows/update-data.yml` is set for Monday 15:23 UTC, which is 22:23 in Jakarta and after Sunday's games are in. GitHub starts scheduled jobs late when it's busy: the first two started 7 and 16 hours after their time. To run it now, open Actions, pick Update data and press Run workflow.

## When something goes wrong

The site always shows the last good numbers, with their date at the bottom of every page.

| Problem                                                                                                                     | What happens                                                      |
| --------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| A stats copy is missing or broken                                                                                           | The next copy is used                                             |
| Every copy is missing, or none has new games for 8 days in season                                                           | Nothing is saved. It tries again on Tuesday and Wednesday         |
| The stats look wrong: too few players, not 30 teams, impossible scores, games that disappeared, or two copies that disagree | Nothing is saved                                                  |
| The forecasts jump: chances move more than 8 points or worth more than $4M on average, or 5% of the players vanish          | Nothing is saved. A normal week moves them about 3 points and $1M |
| Rosters, Wikidata or photos fail                                                                                            | Last week's are kept and the rest is updated                      |
| A test fails after saving                                                                                                   | The new version isn't published                                   |

Each of these except a single missing copy opens a GitHub issue, or updates the one already open. It closes by itself once an update works.

If the jump is real, for example after a change to the model, rebuild `src/data` in a pull request (see CONTRIBUTING.md). The next update compares with that.

## Contracts

`pipeline/check_contracts.py` compares the contracts file with the rosters every Monday. The "Contracts to look up" issue lists players on a standard deal with no contract on file, players no team lists any more, players another team signed after a release, and players now on a two-way deal. It can't see an extension, because the player stays where he is. Check the [Hoops Rumors extension tracker](https://www.hoopsrumors.com/2026/07/2026-27-nba-contract-extension-tracker.html) for those.

To clear a name:

1. Edit his row in `model/data/sources/contracts_2026-27.csv` and add the source to its `.meta.json`.
2. Make the same change in `model/data/salaries_by_season.csv`.
3. If he was waived and is still owed money for 2027-28, add it to `dead_money_2027-28.csv`.
4. If he should stay out, add him to `contracts_reviewed.csv` with the reason.
5. Rebuild the site data and open a pull request.

Dates that bring many changes this season ([NBA key dates](https://www.nba.com/news/key-dates)): 10-day deals from January 5, contracts guaranteed on January 10, the trade deadline on February 11, and the end of the regular season on April 11.

## A new season

The season is written into the workflow (`SEASON`), the file names in `model/data/sources` and constants in `model/`. If nobody moves them on, the update fails from October 28 with "a new season needs setting up".
