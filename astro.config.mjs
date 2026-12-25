import { defineConfig } from 'astro/config';
import { SITE_URL } from './site.mjs';

const { origin, pathname } = new URL(SITE_URL);

export default defineConfig({
  site: origin,
  base: pathname,
  trailingSlash: 'ignore',
  // Keep scripts and styles in files so the Content Security Policy can forbid inline code.
  build: { inlineStylesheets: 'never' },
  vite: { build: { assetsInlineLimit: 0 } },
});
