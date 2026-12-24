# Contributing

## Setup

```sh
npm install
npm run dev                 # site at http://localhost:4321/bag-check/
cd model && pip install -r requirements.txt
```

## Before opening a pull request

```sh
npm run check && npm run lint && npm run format:check && npm test
npm run build && npm run check:links && npm run test:e2e
cd model && python -m pytest -q tests
```

If you change the model or anything in `content/`, rebuild the site data and commit it:

```sh
cd model && python run_all.py && python export_site_data.py && python export_players.py && python export_sign_one.py && python export_season_pace.py && python export_offers.py
```

## Conventions

- Branch from `main`, open a pull request, squash-merge when CI is green.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/): `feat:`, `fix:`, `docs:`, `chore:`, `test:`.
- Releases follow [Semantic Versioning](https://semver.org/) and are listed in `CHANGELOG.md`.
- Every page must pass the accessibility tests (WCAG 2.2 AA) and the Lighthouse budgets.
- Big decisions get a short record in `docs/adr/`.

## Definition of done

Acceptance criteria met, CI green, checked on a phone-sized and a laptop-sized screen, docs updated.
