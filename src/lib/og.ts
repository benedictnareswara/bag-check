// Draws link-preview images (1200 × 630) at build time: what people see when a page is shared in a chat.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import satori from 'satori';
import sharp from 'sharp';
import { SITE_URL } from '../../site.mjs';

const require = createRequire(import.meta.url);
const font = (path: string) => readFileSync(require.resolve(`@fontsource/${path}`));
const fonts = [
  {
    name: 'Display',
    weight: 800 as const,
    data: font('big-shoulders-display/files/big-shoulders-display-latin-800-normal.woff'),
  },
  {
    name: 'Display',
    weight: 800 as const,
    data: font('big-shoulders-display/files/big-shoulders-display-latin-ext-800-normal.woff'),
  },
  { name: 'Body', weight: 400 as const, data: font('source-sans-3/files/source-sans-3-latin-400-normal.woff') },
  { name: 'Body', weight: 700 as const, data: font('source-sans-3/files/source-sans-3-latin-700-normal.woff') },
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

/** One line of type that shrinks to fit the image instead of wrapping. */
export const headline = (text: string, max = 150) =>
  box(
    { fontFamily: 'Display', fontSize: Math.min(max, Math.floor(2350 / text.length)), lineHeight: 1, color: INK.ink },
    text,
  );

/** The shared frame: the content on white, and the site's name on a band in the team's colour. */
export async function image(band: string, content: Node[]): Promise<Response> {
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
      box({ flexDirection: 'column', height: 526, padding: '52px 64px 0' }, content),
      box(
        {
          height: 104,
          padding: '0 64px',
          alignItems: 'center',
          justifyContent: 'space-between',
          background: band,
          color: INK.paper,
        },
        [box({ fontFamily: 'Display', fontSize: 52 }, 'Bag Check'), box({}, SITE_URL.replace(/^https:\/\/|\/$/g, ''))],
      ),
    ],
  );
  const svg = await satori(card as unknown as Parameters<typeof satori>[0], { width: 1200, height: 630, fonts });
  const png = await sharp(Buffer.from(svg)).png({ palette: true }).toBuffer();
  return new Response(new Uint8Array(png), { headers: { 'Content-Type': 'image/png' } });
}
