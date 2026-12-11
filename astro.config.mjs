import { defineConfig } from 'astro/config';

// GitHub Pages project site: https://benedictnareswara.github.io/bag-check/
export default defineConfig({
  site: 'https://benedictnareswara.github.io',
  base: '/bag-check',
  trailingSlash: 'ignore',
  // Keep scripts and styles in files so the Content Security Policy can forbid inline code.
  build: { inlineStylesheets: 'never' },
  vite: { build: { assetsInlineLimit: 0 } },
});
