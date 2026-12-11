import { cards, slug } from '../lib/data';
export function GET({ site }: { site: URL }) {
  const base = new URL('/bag-check/', site).href;
  const paths = [
    '',
    'teams/',
    'free-agency-2027/',
    'fun-facts/',
    'last-words/',
    'scorecard/',
    'method/',
    'about/',
    ...cards.map((c) => `players/${slug(c.player)}/`),
    ...[...new Set(cards.map((c) => c.team.toLowerCase()))].map((t) => `teams/${t}/`),
  ];
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${paths.map((p) => `  <url><loc>${base}${p}</loc></url>`).join('\n')}\n</urlset>\n`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml' } });
}
