# Using the admin view

Open https://benedictnareswara.github.io/bag-check/admin/

## First time: create a sign-in token (about 2 minutes)

1. Go to https://github.com/settings/personal-access-tokens/new
2. Token name: `Bag Check admin`. Expiration: 90 days.
3. Repository access: **Only select repositories** → `bag-check`.
4. Permissions → Repository permissions → **Contents: Read and write**. Leave everything else as it is.
5. Click **Generate token** and copy it.
6. On the admin page, choose **Sign In with Token** and paste it. Your browser remembers it.

Keep the token private. If it leaks, delete it on the same GitHub page and make a new one.

## What you can edit

- **Player bios and photos.** Add a player by name to replace the automatic bio, upload your own photo with its credit, or hide a wrong photo.
- **Famous last words.** Real quotes only, each with a link to where it was published.
- **Tracked contracts.** Adding one creates a risk card on the next build.
- **About page.**

After you save, the site checks the change and updates in about 5 to 10 minutes. If a check fails (for example a quote without an https link), the live site stays as it was and the failed run shows under the repo's Actions tab. To undo an edit, revert its commit on GitHub.

## Keeping the admin working

- `public/admin/config.yml` is checked on every CI run against the JSON schema that ships with Sveltia CMS (`npm run check:cms`), and an end-to-end test opens /admin and expects the sign-in screen.
- Write the config in block style (one key per line). Quote any label that contains a comma or a colon.
- The admin page loads a pinned Sveltia version from unpkg. When Dependabot updates `@sveltia/cms`, update the version in `public/admin/index.html` to match (a test checks this).
