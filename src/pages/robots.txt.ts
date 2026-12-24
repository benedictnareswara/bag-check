import { SITE_URL } from '../../site.mjs';

export function GET() {
  return new Response(`User-agent: *\nAllow: /\nSitemap: ${SITE_URL}sitemap.xml\n`, {
    headers: { 'Content-Type': 'text/plain' },
  });
}
