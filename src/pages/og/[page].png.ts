import type { APIRoute } from 'astro';
import { cards, money, teamColor } from '../../lib/data';
import { lists, season, shortDate } from '../../lib/pace';
import { box, headline, image, INK } from '../../lib/og';

const pages = {
  default: () =>
    image(INK.ink, [
      headline("Who's worth the bag?"),
      box(
        { marginTop: 40, fontSize: 44, maxWidth: 940 },
        `The chance each of ${cards.length} NBA contracts pays off, season by season.`,
      ),
    ]),
  'this-week': () => {
    const { above, below } = lists(season.players, season.games);
    const [best, worst] = [above[0], below[0]];
    return image(INK.ink, [
      headline("Who's earning it?"),
      box({ marginTop: 40, fontSize: 44 }, `${best.name}: paid ${money(best.salary_M)}, worth ${money(best.worth_M)}`),
      box(
        { marginTop: 12, fontSize: 44 },
        `${worst.name}: paid ${money(worst.salary_M)}, worth ${money(worst.worth_M)}`,
      ),
      box({ marginTop: 28, color: INK.soft }, `This season so far, ${shortDate(season.as_of)}`),
    ]);
  },
  // Two deals with identical terms: https://hoopsrumors.com/2018/08/recent-nba-rookie-scale-extension-history.html
  'sign-one': () =>
    image(teamColor('PHI'), [
      headline('Embiid or Wiggins?'),
      box({ marginTop: 40, fontSize: 44 }, 'Same money: $148M over five seasons, from 2018-19.'),
      box({ marginTop: 12, fontSize: 44 }, 'You can only sign one.'),
    ]),
};

export const getStaticPaths = () => Object.keys(pages).map((page) => ({ params: { page } }));
export const GET: APIRoute = ({ params }) => pages[params.page as keyof typeof pages]();
