# 2. Data and image sources

Date: 2026-12-11. Status: accepted.

## Decision

- Stats: NBA.com box scores from public data dumps on GitHub. Credited, non-commercial use only.
- Salaries: ESPN (past seasons) and HoopsHype (current contracts).
- Player facts: Wikidata (CC0).
- Photos: Wikimedia Commons, only CC0, public domain, CC BY or CC BY-SA, each shown with author, license and source link, and stored in this repo.
- Not used: Basketball-Reference (its terms forbid model training), NBA logos and NBA.com photos (NBA.com terms forbid reuse), Wikipedia article text (we write our own short bios).

## Update (December 2026): this season's stats

stats.nba.com blocks cloud servers and timed out on the owner's home network, so we don't call it. Instead
`pipeline/fetch_season_dump.py` downloads public CSV copies of NBA.com's league player stats (per game) that other
projects keep on GitHub, checks them (columns, player count, per-game minutes, games played) and keeps the most up to
date copy. The source repository and fetch date are saved next to the file. These stats are shown as "so far" on
player pages; the model only uses complete seasons.
