import { fold } from '../lib/fold';
import { players } from '../lib/players';

// Small index for the header search: name, team, slug, and a plain-letters key for accent-free matching.
export function GET() {
  const rows = players.map((p) => [p.name, p.team, p.slug, fold(p.name)]);
  return new Response(JSON.stringify(rows), { headers: { 'Content-Type': 'application/json' } });
}
