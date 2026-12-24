# 5. Read the season being played

Date: 2026-12-24. Status: accepted.

## Context

Forecasts used complete seasons only. In December that ignored up to 30 games, and it made short seasons look like bad
play: Walker Kessler, who played five games in 2025-26, stood at 1% while playing 32 minutes a night for a new team.

## Decision

- Each player's season is finished for him (`riskcard/midseason.py`): what he has done so far, plus the games left at
  an expected workload and at rates that mix this season with up to 1,000 minutes of the last one. The finished season
  goes through the same value and forecast code as any other.
- His result for this season stays uncertain. The size of the miss, how it shrinks as games run out and how it goes with
  the season after are measured on 2011-12 to 2023-24 stopped partway (`build_midseason.py`). It's larger for a player far
  below last season, who is usually hurt and may come back.
- What the forecast learns still comes only from seasons that are over. A test checks it.
- A player back from an Achilles tear is judged on his own games after 300 minutes. Until then the old adjustment holds.

## Evidence

- 370 past deals judged a third of the way into the season before they began: Brier 0.194, against 0.214 when the season is
  ignored and 0.180 once it's over.
- 546 past deals judged partway through every season they ran (1,443 checks), which is what the site's cards show: Brier
  0.125, against 0.243 for guessing the average. Under 5%, 1% paid off. Over 95%, 97% did. The lookup scores 0.129.
- 79% of the seasons left on those deals landed inside the 8-in-10 range. For regulars who had played 40% or less of the
  season's games it was 72% (237 seasons).

## Tested and not kept

- Skipping a season lost to injury. Players worth 11% of the cap who lost most of a season came back at 3.8% (286 cases). The
  model says 3.5%.
- Pulling the on-court margin in harder because 30 games are noisy: 0.5% better at most. Low-usage players off to a hot
  start weren't overrated in 247 past cases.
