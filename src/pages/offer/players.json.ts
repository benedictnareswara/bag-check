import { slug } from '../../lib/data';
import { fold } from '../../lib/fold';
import { isFree, targets, type Target } from '../../lib/offers';

const status = (t: Target) =>
  t.next_M == null
    ? t.next_option === 'RFA'
      ? 'restricted in 2027'
      : 'free in 2027'
    : t.next_option === 'PO'
      ? 'player option'
      : t.next_option === 'TO'
        ? 'team option'
        : 'signed';

// Index for the offer page's own search, in the shape Search.astro reads. Players who can sign in 2027 come first.
export const GET = () =>
  new Response(
    JSON.stringify(
      [...targets.filter(isFree), ...targets.filter((t) => !isFree(t))].map((t) => [
        t.name,
        `${t.team}, ${status(t)}`,
        slug(t.name),
        fold(`${t.name} ${t.team}`),
      ]),
    ),
    { headers: { 'Content-Type': 'application/json' } },
  );
