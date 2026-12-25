# Architecture

Bag Check is a static website. Everything is computed ahead of time, so the live site is plain HTML, CSS and a little JavaScript served by GitHub Pages.

```
content/            Editable content (admin view): contracts, quotes, bios, photo overrides
model/              Python forecasting model (risk cards, backtest, 2027 free agents)
  data/             Box scores and salaries used by the model
pipeline/           The weekly update: fetches, checks and alerts (docs/weekly-update.md)
src/data/           JSON produced by the model, read by the site at build time
src/                Astro site: pages, components, styles
public/admin/       Admin view (Sveltia CMS)
tests/              Unit, data and end-to-end tests for the site
docs/               This file and decision records (docs/adr)
```

## Flow

1. Data and content change (weekly data job, or an edit in the admin view).
2. CI runs the model tests, rebuilds the forecasts and checks `src/data` is in sync.
3. CI type-checks, lints, runs unit and data tests, builds the site, checks links, runs end-to-end and accessibility tests in Chromium and WebKit, and checks Lighthouse budgets.
4. Only if every check passes, CI pushes the build to [thebagcheck/thebagcheck.github.io](https://github.com/thebagcheck/thebagcheck.github.io), which serves it. A failed check leaves the live site unchanged.
5. Once the new address shows that build, CI updates the pages at the first address, which forward old links. [address.md](address.md) covers both.

## Quality targets

Core Web Vitals "good" (LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1), WCAG 2.2 AA with zero axe violations, ≤ 50 KB of JavaScript per page, and a strict Content Security Policy with no inline scripts.
