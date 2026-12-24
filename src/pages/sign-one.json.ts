// Deals and rounds for the Sign One game, with what the page needs to draw them.
import data from '../data/sign_one.json';
import { teamColor, teamTrim, playerUrl, slug } from '../lib/data';
import { playerBySlug } from '../lib/players';

export function GET() {
  const deals = Object.fromEntries(
    Object.entries(data.deals).map(([id, d]) => [
      id,
      {
        ...d,
        color: teamColor(d.team),
        trim: teamTrim(d.team),
        page: playerBySlug.has(slug(d.name)) ? playerUrl(d.name) : null,
      },
    ]),
  );
  return new Response(JSON.stringify({ ...data, deals }), { headers: { 'Content-Type': 'application/json' } });
}
