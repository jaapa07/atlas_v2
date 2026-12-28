import { defineConfig, type Plugin } from 'vite';
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

/**
 * Writes dist/sw.js after the build. On install only the shell is stored (page, code, fonts, icons); pictures and music are kept as
 * they are first used, and "Baixar para jogar offline" fetches the whole list on demand. Pictures carry the mark of their contents
 * in their address (gen/x.webp?mark), so they live in a store of their own that survives new versions of the game.
 */
function serviceWorker(): Plugin {
  let outDir = 'dist';
  return {
    name: 'atlas-sw',
    apply: 'build',
    configResolved(c) { outDir = c.build.outDir; },
    closeBundle() {
      const files: string[] = [];
      const walk = (d: string): void => { for (const f of readdirSync(d)) { const p = join(d, f); if (statSync(p).isDirectory()) walk(p); else files.push(relative(outDir, p).split('\\').join('/')); } };
      walk(outDir);
      const all = files.filter((f) => f !== 'sw.js').sort();
      const hash = createHash('sha1');
      for (const f of all) hash.update(f).update(readFileSync(join(outDir, f)));
      const version = hash.digest('hex').slice(0, 10);
      const marks: Record<string, string> = {};
      const list = JSON.parse(readFileSync(join(outDir, 'gen/manifest.json'), 'utf8')) as { assets: Record<string, { parts: Record<string, { file: string; v?: string }> }> };
      for (const a of Object.values(list.assets)) for (const p of Object.values(a.parts)) if (p.v) marks[`gen/${p.file}`] = p.v;
      const pics = all.filter((f) => marks[f]).map((f) => `${f}?${marks[f]}`), rest = all.filter((f) => !marks[f]);
      const shell = ['./', ...rest.filter((f) => /^(index\.html|manifest\.webmanifest|icons\/|gen\/manifest\.json)|^assets\/.*\.(js|css|woff2)$/.test(f))];
      writeFileSync(join(outDir, 'sw.js'), `/* Atlas das Dobras — service worker (gerado no build) */
const PREFIX = 'atlas-' + self.registration.scope + '-';
const CACHE = PREFIX + ${JSON.stringify(version)};
const PICS = PREFIX + 'imagens';
const SHELL = ${JSON.stringify(shell)};
const REST = ${JSON.stringify(rest)};
const PICTURES = ${JSON.stringify(pics)};
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k.startsWith(PREFIX) && k !== CACHE && k !== PICS) await caches.delete(k);
  // pictures that changed or are gone
  const c = await caches.open(PICS), now = new Set(PICTURES.map((u) => new URL(u, self.registration.scope).href));
  for (const r of await c.keys()) if (!now.has(r.url)) await c.delete(r);
  await self.clients.claim();
})()); });
self.addEventListener('fetch', (e) => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin) return;
  if (r.mode === 'navigate') { e.respondWith(fetch(r).catch(() => caches.match('./', { ignoreSearch: true, ignoreVary: true }))); return; }
  const keep = (name) => (res) => { if (res.ok && res.status === 200) { const copy = res.clone(); caches.open(name).then((c) => c.put(r, copy)); } return res; };
  // a marked picture and the build files (Vite puts a mark in their names) never change: the stored copy first.
  // Everything else can change under the same name: network first, the copy is only for when there is none.
  const pic = u.pathname.includes('/gen/') && /^\\?[0-9a-f]{8}$/.test(u.search);
  if (pic || u.pathname.includes('/assets/')) {
    e.respondWith(caches.match(r, { ignoreSearch: !pic, ignoreVary: true }).then((hit) => hit || fetch(r).then(keep(pic ? PICS : CACHE)).catch(() => caches.match(r, { ignoreSearch: true, ignoreVary: true }).then((old) => old || Response.error()))));
    return;
  }
  e.respondWith(fetch(r).then(keep(CACHE)).catch(() => caches.match(r, { ignoreSearch: true, ignoreVary: true })));
});
self.addEventListener('message', (e) => {
  if (!e.data || e.data.type !== 'cache-all') return;
  e.waitUntil((async () => {
    const todo = [...REST.map((f) => [CACHE, f]), ...PICTURES.map((f) => [PICS, f])], total = todo.length;
    let done = 0, failed = 0;
    const one = async () => { for (let t; (t = todo.shift());) {
      try { const c = await caches.open(t[0]); if (!(await c.match(t[1]))) await c.add(t[1]); } catch (_) { failed++; }
      done++; if (done % 50 === 0 || done === total) e.source && e.source.postMessage({ type: 'cache-progress', done, failed, total });
    } };
    await Promise.all([one(), one(), one(), one(), one(), one()]);
  })());
});
`);
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [serviceWorker()],
  build: {
    target: 'es2022',
    chunkSizeWarningLimit: 1500,
    assetsInlineLimit: 0,
  },
  server: { host: true },
  test: { include: ['tests/unit/**/*.test.ts'], environment: 'node' },
} as never);
