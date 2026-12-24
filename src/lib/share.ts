/** Opens the phone's share sheet, or copies the text where there isn't one. Says which one happened. */
export async function share(data: {
  title: string;
  text: string;
  url: string;
}): Promise<'shared' | 'copied' | 'failed'> {
  const phone = matchMedia('(pointer: coarse)').matches;
  if (phone && navigator.share) {
    try {
      await navigator.share(data);
      return 'shared';
    } catch (e) {
      // Closing the share sheet isn't an error. Anything else falls through to copying.
      if ((e as Error).name === 'AbortError') return 'shared';
    }
  }
  try {
    await navigator.clipboard.writeText(`${data.text}\n${data.url}`);
    return 'copied';
  } catch {
    return 'failed';
  }
}
