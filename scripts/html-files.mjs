import { readdirSync } from 'node:fs';
import { join } from 'node:path';

/** Every HTML file in a folder, however deep. */
export const htmlFiles = (dir) =>
  readdirSync(dir, { recursive: true })
    .filter((f) => f.endsWith('.html'))
    .map((f) => join(dir, f));
