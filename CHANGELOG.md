# Changelog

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
