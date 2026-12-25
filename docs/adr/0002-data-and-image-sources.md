# 2. Data and image sources

Date: 2026-12-11. Status: accepted.

## Decision

- Stats: NBA.com box scores from public data dumps on GitHub. Credited, non-commercial use only.
- Salaries: ESPN (past seasons), HoopsHype (2025-26 only) and, since December 2026, a hand-checked file of current contracts (`model/data/sources/contracts_2026-27.csv`; sources and date in its `.meta.json`). HoopsHype's robots.txt doesn't allow automated reading, so we don't fetch it.
- Heights and birth dates: NBA.com rosters published by SportsDataverse on GitHub (CC BY 4.0), added in December 2026 for players the first source missed.
- Player facts: Wikidata (CC0).
- Photos: Wikimedia Commons, only CC0, public domain, CC BY or CC BY-SA, each shown with author, license and source link, and stored in this repo.
- Not used: Basketball-Reference (its terms forbid model training), NBA logos and NBA.com photos (NBA.com terms forbid reuse), Wikipedia article text (we write our own short bios).

## Update (December 2026): this season's stats

stats.nba.com blocks cloud servers and timed out on the owner's home network, so we don't call it. Instead
`pipeline/fetch_stats.py` reads the season table that SportsDataverse publishes on GitHub every day (CC BY 4.0). Copies
kept by two other projects stand in when it's missing, and are compared with it when it isn't. On December 24, 2026 the
first copy matched ours on every number for all 504 players. The rosters come from SportsDataverse too, so trades reach
the site with the next update. See [the weekly update](../weekly-update.md).
