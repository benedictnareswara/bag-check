import { SITE_URL } from '../../site.mjs';
import { TEAMS } from '../lib/data';
import { players } from '../lib/players';

export function GET() {
  const paths = [
    '',
    'players/',
    'teams/',
    'free-agency-2027/',
    'fun-facts/',
    'last-words/',
    'scorecard/',
    'method/',
    'about/',
    'glossary/',
    'contracts/',
    'offer/',
    'sign-one/',
    'this-week/',
    ...players.map((p) => `players/${p.slug}/`),
    ...Object.keys(TEAMS).map((t) => `teams/${t.toLowerCase()}/`),
  ];
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${paths.map((p) => `  <url><loc>${SITE_URL}${p}</loc></url>`).join('\n')}\n</urlset>\n`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml' } });
}
