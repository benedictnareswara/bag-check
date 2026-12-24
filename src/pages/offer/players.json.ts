import { slug } from '../../lib/data';
import { fold } from '../../lib/fold';
import { targets } from '../../lib/offers';

// Index for the offer page's own search, in the shape Search.astro reads.
export const GET = () =>
  new Response(JSON.stringify(targets.map((t) => [t.name, t.team, slug(t.name), fold(t.name)])), {
    headers: { 'Content-Type': 'application/json' },
  });
