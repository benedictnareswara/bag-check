// Checks that every internal link and asset in the built site points at a file that exists,
// and that every page title is unique. Run after `npm run build`.
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join } from 'node:path';

const DIST = 'dist';
const BASE = '/bag-check/';
const walk = (d) =>
  readdirSync(d).flatMap((f) => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
const html = walk(DIST).filter((f) => f.endsWith('.html'));
const problems = [];
const titles = new Map();
for (const file of html) {
  const s = readFileSync(file, 'utf8');
  const title = s.match(/<title>([^<]*)<\/title>/)?.[1];
  if (!title) problems.push(`${file}: no <title>`);
  else if (!file.endsWith('404.html')) titles.set(title, [...(titles.get(title) ?? []), file]);
  for (const [, url] of s.matchAll(/(?:href|src)="([^"#?]+)/g)) {
    if (!url.startsWith('/')) continue;
    if (!url.startsWith(BASE)) {
      problems.push(`${file}: link outside base path: ${url}`);
      continue;
    }
    const rel = url.slice(BASE.length);
    const target = join(DIST, rel);
    const ok = existsSync(target) && (statSync(target).isFile() || existsSync(join(target, 'index.html')));
    if (!ok) problems.push(`${file}: broken link ${url}`);
  }
}
for (const [t, files] of titles) if (files.length > 1) problems.push(`duplicate title "${t}": ${files.join(', ')}`);
if (problems.length) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(`Links OK across ${html.length} pages; ${titles.size} unique titles.`);
