import type { APIRoute } from 'astro';
import { cards, dots, forPlayer, money, slug, teamColor, verdict, type Card } from '../../../lib/data';
import { box, headline, image, INK } from '../../../lib/og';

export const getStaticPaths = () => cards.map((card) => ({ params: { slug: slug(card.player) }, props: { card } }));

export const GET: APIRoute = ({ props }) => {
  const card = props.card as Card;
  const futures = forPlayer(dots, card.player)
    .map((d) => d.surplus_M >= 0)
    .sort((a, b) => Number(b) - Number(a));
  const good = futures.filter(Boolean).length;
  const v = verdict(card.p_worth_it);
  return image(teamColor(card.team), [
    headline(card.player),
    box({ marginTop: 18, color: INK.soft }, `${card.team}, ${money(card.total_M)}, ${card.seasons}`),
    box(
      { marginTop: 60, gap: 14 },
      futures.map((ok) =>
        box({
          width: 40,
          height: 40,
          flexShrink: 0,
          borderRadius: 20,
          background: ok ? INK.yes : INK.paper,
          border: `5px solid ${ok ? INK.yes : INK.no}`,
        }),
      ),
    ),
    box({ marginTop: 28, fontSize: 48, fontWeight: 700 }, `${v.label}: pays off in ${good} of 20 futures`),
  ]);
};
