# The site's address

Bag Check lives at https://thebagcheck.github.io/. The code stays in this repository. CI pushes each checked build to
[thebagcheck/thebagcheck.github.io](https://github.com/thebagcheck/thebagcheck.github.io), which only holds the built site:
don't edit it, because every build replaces its history.

The first address, https://benedictnareswara.github.io/bag-check/, serves pages that forward old links
(`npm run build:redirects`). GitHub can't do that for us. Keep it running for as long as old links are around.

## The token CI publishes with

CI needs a fine-grained token that can write to that one repository, stored here as the `SITE_TOKEN` secret. It lasts a year.
When it runs out, the publish step fails and the site stays as it was until there is a new one:

1. Open [this filled-in form](https://github.com/settings/personal-access-tokens/new?name=Bag+Check+site&target_name=thebagcheck&expires_in=366&contents=write).
   Choose **Only select repositories** → `thebagcheck.github.io`, then generate the token and copy it.
2. Paste it as `SITE_TOKEN` in this repository's
   [Actions secrets](https://github.com/benedictnareswara/bag-check/settings/secrets/actions).

## Moving again

The address is `SITE_URL` in `site.mjs`; page links, previews, the sitemap and the tests read it. It is also in
`public/admin/config.yml` (CI checks that they match), `lighthouserc.json`, `README.md`, `docs/admin.md` and the `publish`
job in `.github/workflows/ci.yml`. Browsers store Sign One streaks and the admin sign-in per address, so those don't move.
