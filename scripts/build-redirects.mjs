// Builds dist-redirects: for every page in dist, a page for the first address that forwards to the same page at the
// new one. It keeps the title and preview tags, so links already shared still show their picture.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, sep } from 'node:path';
import { FIRST_URL, SITE_URL } from '../site.mjs';
import { htmlFiles } from './html-files.mjs';

const OUT = 'dist-redirects';
const FIRST_PATH = new URL(FIRST_URL).pathname;

// GitHub Pages can't send a real redirect. The script keeps ?p=… and #…, which offer and Sign One links need.
const FORWARD = `const page = location.pathname.slice(${JSON.stringify(FIRST_PATH)}.length);
location.replace(${JSON.stringify(SITE_URL)} + page + location.search + location.hash);
`;

const files = htmlFiles('dist');
for (const file of files) {
  const path = relative('dist', file).split(sep).join('/');
  const [head] = readFileSync(file, 'utf8').split('</head>');
  const to = SITE_URL + (path === '404.html' ? '' : path.replace(/index\.html$/, ''));
  const tags =
    head.match(/<title>[^<]*<\/title>|<meta (?:name="(?:description|twitter:card)"|property="og:)[^>]*>/g) ?? [];
  const page = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    ${tags.join('\n    ')}
    <link rel="canonical" href="${to}">
    <script src="${FIRST_PATH}forward.js"></script>
    <noscript><meta http-equiv="refresh" content="0; url=${to}"></noscript>
  </head>
  <body>
    <p>Bag Check has moved to <a href="${to}">${to}</a>.</p>
  </body>
</html>
`;
  const out = join(OUT, path);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, page);
}
writeFileSync(join(OUT, 'forward.js'), FORWARD);
console.log(`${files.length} pages forward from ${FIRST_URL} to ${SITE_URL}`);
