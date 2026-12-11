# 1. Static site built with Astro, hosted on GitHub Pages

Date: 2026-12-11. Status: accepted.

## Context

The site shows precomputed forecasts. It needs to be fast on phones, cheap to run and easy to keep up.

## Decision

Build a static site with Astro and deploy it to GitHub Pages from GitHub Actions. Charts are hand-written SVG rendered at build time.

## Consequences

- No server to run or secure, and hosting is free within GitHub Pages limits (1 GB site, 100 GB/month soft bandwidth).
- The site must stay non-commercial under GitHub Pages terms. Cloudflare Pages is the fallback host.
- Anything dynamic (search, filters) is small client-side JavaScript.
