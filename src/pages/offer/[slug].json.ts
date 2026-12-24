// One player's futures and the deals similar players signed, fetched when he's picked on the offer page.
import type { APIRoute } from 'astro';
import { playerUrl, slug, teamColor, teamName, teamTrim } from '../../lib/data';
import { playerBySlug } from '../../lib/players';
import { deals, targets, type Target } from '../../lib/offers';

export const getStaticPaths = () => targets.map((t) => ({ params: { slug: slug(t.name) }, props: { target: t } }));

const page = (name: string) => (playerBySlug.has(slug(name)) ? playerUrl(name) : null);

export const GET: APIRoute = ({ props }) => {
  const t = props.target as Target;
  const shown = {
    ...t,
    slug: slug(t.name),
    page: page(t.name),
    color: teamColor(t.team),
    trim: teamTrim(t.team),
    abbr: t.team,
    team: teamName(t.team),
    similar: t.similar.map((id) => ({ ...deals[id], page: page(deals[id].name) })),
  };
  return new Response(JSON.stringify(shown), { headers: { 'Content-Type': 'application/json' } });
};
