# 4. Model v3 and a strict backtest

Date: 2026-12-24. Status: accepted.

## Context

The v2 backtest let forecasts use seasons played after the deal began, so its scores were too good. Game Score misses
most of defense, and the price curve mixed veterans' pay with rookie pay, which a scale sets.

## Decision

- **Test:** everything a forecast learns (similar players, regression, scaling, price curve) uses only seasons that were
  over when the deal began. Settings are chosen on forecasts from even seasons and checked on odd ones.
- **Value:** an impact rating with weights learned from game margins, using each player's stats from the season before.
- **Forecast:** a ridge regression for the expected path, similar players for the spread around it.
- **Salary is not an input.** The gain was under 1%, and a forecast that rises with the offer can't judge the offer.
- **Prices:** set by players past their first four seasons.
- **No card** for deals averaging under 5% of the cap, where the test shows no skill (on deals under 3% it does worse than guessing).

## Tested and not kept

- Gradient boosting for the expected path: no better.
- On/off differences next to on-court margin: no better.
- Separate rating weights for makes and misses: predicted as well (R² 0.144 against 0.142) but ranked Giannis Antetokounmpo
  35th in 2022-23.
- The +1% of the cap a season that v2 added: made forecasts worse.

## Known limits

On contracts, two simple rules do as well as the model: a logistic fit on last season's worth against pay (Brier 0.188
against 0.189 on 327 deals), and a lookup that copies the 80 past players closest in recent worth and age (0.184 against
0.185 on all 467, with the same error on the ranges). Across all regular players the model's ranges are 3% more accurate
than the lookup's. The model stays for that and for the named comparisons, and the Scorecard shows the lookup next to it.
On the 95 deals checked against news reports it shows no skill over guessing the average.

Limiting comps to one season per past player made forecasts 1% worse, so a player can appear more than once.

Defense is only partly measured. Past options and buyouts are unknown, so a detected
deal is as long as it turned out to be. About one in five is detected too short. A few repeated salaries still sit in
the price curve; scrambling them moved chances by at most 4.5 points. The rating
weights come from 2011-12 to 2023-24 and are the same in every season, so the measure itself is not strictly from the past.
