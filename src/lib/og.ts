// Draws link-preview images (1200 × 630) at build time: what people see when a page is shared in a chat.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import satori from 'satori';
import sharp from 'sharp';

const require = createRequire(import.meta.url);
const font = (path: string) => readFileSync(require.resolve(`@fontsource/${path}`));
const fonts = [
  {
    name: 'Display',
    weight: 900 as const,
    data: font('sofia-sans-extra-condensed/files/sofia-sans-extra-condensed-latin-900-italic.woff'),
  },
  {
    name: 'Display',
    weight: 900 as const,
    data: font('sofia-sans-extra-condensed/files/sofia-sans-extra-condensed-latin-ext-900-italic.woff'),
  },
  {
    name: 'Body',
    weight: 400 as const,
    data: font('sofia-sans-semi-condensed/files/sofia-sans-semi-condensed-latin-400-normal.woff'),
  },
  {
    name: 'Body',
    weight: 700 as const,
    data: font('sofia-sans-semi-condensed/files/sofia-sans-semi-condensed-latin-700-normal.woff'),
  },
];

// An image can't read the site's CSS variables, so these repeat the light theme from styles.css.
export const INK = {
  paper: '#fff',
  ink: '#14171a',
  soft: '#5f676f',
  yes: '#0b6b4b',
  no: '#b3261e',
};

type Style = Record<string, string | number>;
export type Node = { type: string; props: { style: Style; children?: (Node | string)[] | string } };
export const box = (style: Style, children?: (Node | string)[] | string): Node => ({
  type: 'div',
  props: { style: { display: 'flex', boxSizing: 'border-box', ...style }, children },
});

/** One line of capitals that shrinks to fit the image instead of wrapping. */
const headline = (text: string) =>
  box(
    { fontFamily: 'Display', fontSize: Math.min(170, Math.floor(2300 / text.length)), lineHeight: 1 },
    text.toUpperCase(),
  );

/** The shared frame: the title on a band in the team's colour, the content on white, and the site's name below. */
export async function image(band: string, title: string, content: Node[]): Promise<Response> {
  const card = box(
    {
      width: 1200,
      height: 630,
      flexDirection: 'column',
      background: INK.paper,
      color: INK.ink,
      fontFamily: 'Body',
      fontSize: 38,
    },
    [
      box({ height: 220, padding: '0 64px', alignItems: 'center', background: band, color: INK.paper }, [
        headline(title),
      ]),
      box({ flexDirection: 'column', height: 322, padding: '34px 64px 0' }, content),
      box(
        {
          height: 88,
          padding: '0 64px',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: INK.ink,
          color: INK.paper,
          fontSize: 32,
        },
        [box({ fontFamily: 'Display', fontSize: 52 }, 'BAG CHECK'), box({}, 'benedictnareswara.github.io/bag-check')],
      ),
    ],
  );
  const svg = await satori(card as unknown as Parameters<typeof satori>[0], { width: 1200, height: 630, fonts });
  const png = await sharp(Buffer.from(svg)).png({ palette: true }).toBuffer();
  return new Response(new Uint8Array(png), { headers: { 'Content-Type': 'image/png' } });
}
