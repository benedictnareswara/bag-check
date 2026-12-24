# Bag Check

Who's worth the bag? Season-by-season value ranges for big NBA contracts, and the chance each deal pays off.

Live site: https://benedictnareswara.github.io/bag-check/

## Run locally

```sh
npm install
npm run dev
```

## How it fits together

- `src/`: the website (Astro).
- `model/`: the forecasting model (Python). It writes the site's data to `src/data/`.
- `content/`: contracts and quotes, editable without code.
- `docs/`: architecture and decision records.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the checks every change must pass.

## Data

Stats: NBA.com box scores via public data dumps. Heights and birth dates: NBA.com rosters from [SportsDataverse](https://github.com/sportsdataverse/hoopR-nba-stats-data) (CC BY 4.0). Salaries: ESPN (past seasons), HoopsHype (2025-26) and Armchair GM (current contracts, checked against ESPN and Hoops Rumors).

Bag Check is an independent fan project, not affiliated with the NBA or any team.
