// MapLibre GL 6 loads its web worker from a URL. Serve it (and its shared chunk) from /public so it works
// under any bundler. Runs automatically after `npm install`.
import { copyFileSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const src = join(root, 'node_modules', 'maplibre-gl', 'dist');
const dst = join(root, 'public', 'maplibre');
if (!existsSync(src)) { console.warn('maplibre-gl not installed yet; skipping worker copy'); process.exit(0); }
mkdirSync(dst, { recursive: true });
for (const f of ['maplibre-gl-worker.mjs', 'maplibre-gl-shared.mjs']) copyFileSync(join(src, f), join(dst, f));
console.log('Copied MapLibre worker to public/maplibre');
