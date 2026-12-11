# 3. Admin view with Sveltia CMS and a GitHub token

Date: 2026-12-11. Status: accepted.

## Context

The site has no server. The owner needs to edit bios, photos, quotes, contracts and page text without code, and only the owner may edit.

## Decision

Use Sveltia CMS (open source, Git-based) at /admin with the GitHub backend. The owner signs in with a fine-grained personal access token limited to this repository (Contents: read and write). Content lives in `content/` as JSON and Markdown.

## Consequences

- No login server and no secrets in the site. The token stays in the owner's browser.
- Only accounts with write access to the repository can save changes.
- Every edit is a commit: visible in history, reversible with a revert, and validated by CI (model tests check contracts and quotes) before it deploys.
- Sveltia recommends OAuth for teams with non-technical editors. If more editors join, add the Sveltia CMS Authenticator (Cloudflare Workers) and a GitHub App.
