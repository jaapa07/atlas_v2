/**
 * SVG → WebP pipeline.
 *
 * Every authored SVG under assets/art is rendered once here. Files may split into
 * cut-out parts: a part is a top-level block written as
 *   <g id="p:NAME" ...> ... </g><!--/p:NAME-->
 * and is exported on its own, cropped to its bounds, with its offset recorded so the
 * runtime can reassemble the puppet exactly as drawn.
 *
 * The root <svg> may carry data-atlas="border:6;grain:1;scale:2" to tune the
 * white cut-paper border (px at output scale), the paper grain multiply and the scale.
 *
 * Output: public/gen/*.webp + public/gen/manifest.json
 */
import { Resvg } from '@resvg/resvg-js';
import sharp from 'sharp';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { availableParallelism } from 'node:os';
import { join, relative } from 'node:path';
import { pathToFileURL } from 'node:url';
import { chao, loadMaterials, order, separate, sheetsInRelief } from './relevo';

const ROOT = join(import.meta.dirname, '..');
const SRC = join(ROOT, 'assets/art');
const OUT = join(ROOT, 'public/gen');
const MANIFEST = join(OUT, 'manifest.json');
const VERSION = 8; // bump to force a full rebuild when the pipeline changes

export interface PartEntry { file: string; x: number; y: number; w: number; h: number }
export interface AssetEntry { w: number; h: number; hash: string; parts: Record<string, PartEntry> }
export interface Manifest { version: number; assets: Record<string, AssetEntry> }

interface Opts { border: number; grain: number; scale: number; pad: number; tile: number; polish: number; relevo: number }

function walk(dir: string): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p));
    else if (name.endsWith('.svg')) out.push(p);
  }
  return out.sort();
}

function parseOpts(svg: string): Opts {
  const o: Opts = { border: 6, grain: 1, scale: 2, pad: 0, tile: 0, polish: 1, relevo: 1 };
  const m = svg.match(/data-atlas="([^"]*)"/);
  if (m) for (const kv of m[1].split(';')) {
    const [k, v] = kv.split(':').map((s) => s.trim());
    if (k && v !== undefined && k in o) (o as unknown as Record<string, number>)[k] = Number(v);
  }
  return o;
}

function viewBox(svg: string): { w: number; h: number } {
  const m = svg.match(/viewBox="\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*"/);
  if (!m) throw new Error('svg without viewBox');
  return { w: Number(m[3]), h: Number(m[4]) };
}

function splitParts(svg: string): { name: string; svg: string; border?: number }[] {
  const re = /<g id="p:([\w]+)"[\s\S]*?<\/g><!--\/p:\1-->/g;
  const first = svg.search(/<g id="p:/);
  if (first < 0) return [{ name: 'main', svg }];
  const prefix = svg.slice(0, first);
  const parts: { name: string; svg: string; border?: number }[] = [];
  let m: RegExpExecArray | null;
  while ((m = re.exec(svg))) {
    const b = m[0].slice(0, m[0].indexOf('>')).match(/data-border="(\d+)"/);
    parts.push({ name: m[1], svg: `${prefix}${m[0]}</svg>`, border: b ? Number(b[1]) : undefined });
  }
  return parts;
}

let grainTile: { data: Buffer; w: number; h: number } | null = null;
function grain(): { data: Buffer; w: number; h: number } {
  if (grainTile) return grainTile;
  const svg = readFileSync(join(SRC, 'paper/grain_fiber.svg'), 'utf8');
  const r = new Resvg(svg, { fitTo: { mode: 'original' } }).render();
  grainTile = { data: Buffer.from(r.pixels), w: r.width, h: r.height };
  return grainTile;
}

/** Dilate an alpha mask with a disk, giving the scissor-cut white margin. */
function dilate(alpha: Uint8Array, w: number, h: number, r: number): Uint8Array {
  if (r <= 0) return alpha;
  const out = new Uint8Array(w * h);
  // horizontal pass with run lengths per row offset of the disk
  const offs: number[] = [];
  for (let dy = -r; dy <= r; dy++) offs.push(Math.floor(Math.sqrt(r * r - dy * dy)));
  // precompute horizontal max for each half-width k used
  const widths = [...new Set(offs)];
  const hmax = new Map<number, Uint8Array>();
  for (const k of widths) {
    const buf = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      const row = y * w;
      for (let x = 0; x < w; x++) {
        let m = 0;
        const x0 = Math.max(0, x - k), x1 = Math.min(w - 1, x + k);
        for (let xx = x0; xx <= x1; xx++) { const a = alpha[row + xx]; if (a > m) { m = a; if (m === 255) break; } }
        buf[row + x] = m;
      }
    }
    hmax.set(k, buf);
  }
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      let m = 0;
      for (let i = 0; i < offs.length; i++) {
        const yy = y + i - r;
        if (yy < 0 || yy >= h) continue;
        const a = hmax.get(offs[i])![yy * w + x];
        if (a > m) { m = a; if (m === 255) break; }
      }
      out[y * w + x] = m;
    }
  }
  return out;
}

/** 3×3 box blur, enough to anti-alias the dilated cut line. */
function boxBlur(a: Uint8Array, w: number, h: number): Uint8Array {
  const out = new Uint8Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let s = 0, n = 0;
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
      s += a[yy * w + xx]; n++;
    }
    out[y * w + x] = Math.round(s / n);
  }
  return out;
}

const INK = [58, 38, 36];   // warm brown line, as in the painted plates
const CUT = [255, 240, 205]; // the thin lit edge of the card

/** Livelier colour for the flat vector fills before the paper relief goes on. */
function enliven(src: Buffer, n: number): void {
  for (let i = 0; i < n; i++) {
    if (!src[i * 4 + 3]) continue;
    let r = src[i * 4], g = src[i * 4 + 1], b = src[i * 4 + 2];
    const L = 0.299 * r + 0.587 * g + 0.114 * b; if (L < 46) continue;
    const s = 1.14; r = L + (r - L) * s; g = L + (g - L) * s; b = L + (b - L) * s;
    // a breath of warm light, the lamp of every plate
    r = r * 1.03 + 3; g = g * 1.012 + 1.5; b *= 0.985;
    src[i * 4] = Math.max(0, Math.min(255, r)); src[i * 4 + 1] = Math.max(0, Math.min(255, g)); src[i * 4 + 2] = Math.max(0, Math.min(255, b));
  }
}

const LAMPS = /poste|vela|lantern|lampi|holofote|refletor|candel|lustre|vagalume|coruja|sol|fogueira|brasa|faisca|carvao|locomotiva/;
const seedOf = (s: string): number => { let h = 7; for (const c of s) h = (Math.imul(h, 31) + c.charCodeAt(0)) >>> 0; return h % 100000; };

export async function renderPart(svg0: string, o: Opts, outFile: string, id = ''): Promise<{ x: number; y: number; w: number; h: number; pw: number; ph: number } | null> {
  const relief = o.polish > 0 && !o.tile && o.relevo > 0;
  const sep = relief ? separate(svg0) : null;
  const svg = sep ? sep.cor : svg0;
  const r = new Resvg(svg, { fitTo: { mode: 'zoom', value: o.scale }, shapeRendering: 2, textRendering: 1 }).render();
  const W = r.width, H = r.height;
  const px = Buffer.from(r.pixels);
  // bounds of visible pixels
  let x0 = W, y0 = H, x1 = -1, y1 = -1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (px[(y * W + x) * 4 + 3] > 6) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  }
  if (x1 < 0) return null;
  const framed = o.border > 0 && relief;
  const line = framed ? Math.max(1, Math.round(0.95 * o.scale)) : 0;           // brown contour
  const rim = framed ? Math.max(1, Math.round(0.7 * o.scale)) : o.border;       // lit card edge outside it
  const border = framed ? line + rim : o.border;
  const pad = o.tile ? 0 : border + 3 + o.pad; // tile:1 → exact edges for repeating 3D textures
  const cx0 = x0 - pad, cy0 = y0 - pad;
  const cw = x1 - x0 + 1 + pad * 2, ch = y1 - y0 + 1 + pad * 2;
  const src = Buffer.alloc(cw * ch * 4);
  for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
    const sx = cx0 + x, sy = cy0 + y;
    if (sx < 0 || sy < 0 || sx >= W || sy >= H) continue;
    px.copy(src, (y * cw + x) * 4, (sy * W + sx) * 4, (sy * W + sx) * 4 + 4);
  }
  // premultiplied → straight alpha
  for (let i = 0; i < cw * ch; i++) {
    const a = src[i * 4 + 3];
    if (a > 0 && a < 255) for (let c = 0; c < 3; c++) src[i * 4 + c] = Math.min(255, Math.round((src[i * 4 + c] * 255) / a));
  }
  const alpha = new Uint8Array(cw * ch);
  for (let i = 0; i < cw * ch; i++) alpha[i] = src[i * 4 + 3];
  if (sep) {
    // every shape is a sheet of paper: bevel, cast shadow, its own crumple (tools/relevo.ts)
    const pile = order(sep.ordem, o.scale), ord = new Uint16Array(cw * ch);
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
      const sx = cx0 + x, sy = cy0 + y;
      if (sx >= 0 && sy >= 0 && sx < pile.w && sy < pile.h) ord[y * cw + x] = pile.id[sy * pile.w + sx];
    }
    enliven(src, cw * ch);
    sheetsInRelief(src, ord, cw, ch, o.scale, seedOf(id), o.relevo, LAMPS.test(id) ? 1 : 0);
  } else if (!o.tile && /(^|\/)(chao_|fundo|parede|ceu|mar)/.test(id)) {
    enliven(src, cw * ch);
    chao(src, cw, ch, id, { wall: /fundo|parede/.test(id), scale: o.scale, seed: seedOf(id) });
  }
  const soft = border > 0 ? boxBlur(dilate(alpha, cw, ch, border), cw, ch) : alpha;
  const ink = framed ? boxBlur(dilate(alpha, cw, ch, line), cw, ch) : null;
  const g = o.grain > 0 && !relief ? grain() : null;
  const out = Buffer.alloc(cw * ch * 4);
  for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
    const i = y * cw + x;
    const a = src[i * 4 + 3] / 255;
    const ma = Math.max(soft[i] / 255, a);
    const ia = ink ? ink[i] / 255 : 0;
    // the card edge is lit from above and falls into shade below
    const up = framed && y > border && x > border ? soft[(y - border) * cw + x - border] / 255 : 0;
    const e = framed ? 1 - up * 0.34 : 1;
    let r0 = (CUT[0] * e * (1 - ia) + INK[0] * ia) * (1 - a) + src[i * 4] * a;
    let g0 = (CUT[1] * e * (1 - ia) + INK[1] * ia) * (1 - a) + src[i * 4 + 1] * a;
    let b0 = (CUT[2] * e * (1 - ia) + INK[2] * ia) * (1 - a) + src[i * 4 + 2] * a;
    if (border <= 0) { r0 = src[i * 4]; g0 = src[i * 4 + 1]; b0 = src[i * 4 + 2]; }
    if (g) {
      const gi = (((y + cy0 + 37) % g.h) * g.w + ((x + cx0 + 11) % g.w)) * 4;
      const k = 1 + (g.data[gi] / 255 - 0.5) * 0.22 * o.grain;
      r0 *= k; g0 *= k; b0 *= k;
    }
    out[i * 4] = Math.max(0, Math.min(255, r0));
    out[i * 4 + 1] = Math.max(0, Math.min(255, g0));
    out[i * 4 + 2] = Math.max(0, Math.min(255, b0));
    out[i * 4 + 3] = Math.round((border > 0 ? ma : a) * 255);
  }
  await sharp(out, { raw: { width: cw, height: ch, channels: 4 } }).webp({ quality: o.border > 0 || relief ? 90 : 82, alphaQuality: 95, effort: 4 }).toFile(outFile);
  return { x: cx0 / o.scale, y: cy0 / o.scale, w: cw / o.scale, h: ch / o.scale, pw: cw, ph: ch };
}

/** Floors are painted apart (tools/pisos.py); the drawing only gives their size and cut outline. */
const painted = (id: string): string | null => { const f = join(ROOT, 'assets/pisos', `${id.split('/').pop()}.webp`); return /(^|\/)chao_/.test(id) && existsSync(f) ? f : null; };

const flat = (id: string): boolean => /(^|\/)(chao_[\w]*|ceu[\w]*|mar|fundo[\w]*|parede)$|^textures\/|^paper\//.test(id);

/** Objects painted apart (tools/pecas.py): each part listed there replaces the part of the same name in the drawing. */
const PECAS = join(ROOT, 'assets/pecas');
const pecas: Record<string, { w: number; h: number; parts: Record<string, PartEntry> }> = existsSync(join(PECAS, 'pecas.json')) ? JSON.parse(readFileSync(join(PECAS, 'pecas.json'), 'utf8')) : {};
function peca(id: string, name: string, out: string): PartEntry | null {
  const p = pecas[id]?.parts[name]; if (!p) return null;
  const file = `${id.replaceAll('/', '__')}${name === 'main' ? '' : '.' + name}.webp`;
  copyFileSync(join(PECAS, p.file), join(out, file));
  return { ...p, file };
}

const hashOf = (id: string, text: string): string => {
  const h = createHash('sha1').update(text), f = painted(id);
  if (f) h.update(readFileSync(f));
  for (const [n, p] of Object.entries(pecas[id]?.parts ?? {})) h.update(n + JSON.stringify(p)).update(readFileSync(join(PECAS, p.file)));
  return h.digest('hex').slice(0, 12);
};

/** Renders one drawing with all of its parts. */
export async function renderAsset(id: string, text: string, out = OUT): Promise<AssetEntry> {
  const o = parseOpts(text);
  if (flat(id)) o.polish = 0;
  if (/(^|\/)chao_/.test(id)) o.scale = 0.7;
  const vb = viewBox(text);
  const entry: AssetEntry = { w: vb.w, h: vb.h, hash: hashOf(id, text), parts: {} };
  const floor = painted(id);
  if (floor) {
    const file = `${id.replaceAll('/', '__')}.webp`;
    copyFileSync(floor, join(out, file));
    entry.parts.main = { file, x: 0, y: 0, w: vb.w, h: vb.h };
    return entry;
  }
  for (const part of splitParts(text)) {
    const ready = peca(id, part.name, out);
    if (ready) { entry.parts[part.name] = ready; continue; }
    const file = `${id.replaceAll('/', '__')}${part.name === 'main' ? '' : '.' + part.name}.webp`;
    const res = await renderPart(part.svg, part.border === undefined ? o : { ...o, border: part.border }, join(out, file), id);
    if (!res) throw new Error(`${id}:${part.name} rendered empty`);
    entry.parts[part.name] = { file, x: res.x, y: res.y, w: res.w, h: res.h };
  }
  for (const n of Object.keys(pecas[id]?.parts ?? {})) entry.parts[n] ??= peca(id, n, out)!; // painted parts the drawing never had
  return entry;
}

/** Work is shared among a few child processes; each prints one JSON line per finished drawing. */
async function pool(ids: string[], n: number): Promise<Record<string, AssetEntry>> {
  const done: Record<string, AssetEntry> = {};
  await Promise.all(Array.from({ length: n }, (_, k) => new Promise<void>((ok, bad) => {
    const mine = ids.filter((_x, i) => i % n === k); if (!mine.length) return ok();
    const p = spawn(process.execPath, [...process.execArgv, process.argv[1], '--worker'], { stdio: ['pipe', 'pipe', 'inherit'] });
    let buf = '';
    p.stdout.on('data', (d) => { buf += d; let i; while ((i = buf.indexOf('\n')) >= 0) { const l = buf.slice(0, i); buf = buf.slice(i + 1); if (l.startsWith('{')) { const { id, entry } = JSON.parse(l); done[id] = entry; } } });
    p.on('exit', (c) => (c ? bad(new Error(`rasterize worker ${k} left with code ${c}`)) : ok()));
    p.stdin.end(mine.join('\n'));
  })));
  return done;
}

async function worker(): Promise<void> {
  await loadMaterials();
  const ids = readFileSync(0, 'utf8').split('\n').filter(Boolean);
  for (const id of ids) process.stdout.write(JSON.stringify({ id, entry: await renderAsset(id, readFileSync(join(SRC, `${id}.svg`), 'utf8')) }) + '\n');
}

async function main(): Promise<void> {
  mkdirSync(OUT, { recursive: true });
  const prev: Manifest = existsSync(MANIFEST) ? JSON.parse(readFileSync(MANIFEST, 'utf8')) : { version: 0, assets: {} };
  const fresh = prev.version === VERSION;
  const man: Manifest = { version: VERSION, assets: {} };
  const files = walk(SRC).filter((f) => !f.includes('/paper/grain_'));
  const todo: string[] = [];
  for (const f of files) {
    const id = relative(SRC, f).replace(/\.svg$/, '').replaceAll('\\', '/');
    const hash = hashOf(id, readFileSync(f, 'utf8'));
    const old = prev.assets[id];
    if (fresh && old && old.hash === hash && Object.values(old.parts).every((p) => existsSync(join(OUT, p.file)))) man.assets[id] = old;
    else todo.push(id);
  }
  const done = todo.length ? await pool(todo, Math.min(availableParallelism(), 4, todo.length)) : {};
  for (const id of todo) { if (!done[id]) throw new Error(`${id} was not rendered`); man.assets[id] = done[id]; }
  for (const [id, p] of Object.entries(pecas)) if (!man.assets[id]) { // painted variants that have no drawing
    man.assets[id] = { w: p.w, h: p.h, hash: hashOf(id, ''), parts: Object.fromEntries(Object.keys(p.parts).map((n) => [n, peca(id, n, OUT)!])) };
  }
  man.assets = Object.fromEntries(Object.entries(man.assets).sort(([a], [b]) => (a < b ? -1 : 1)));
  writeFileSync(MANIFEST, JSON.stringify(man));
  console.log(`[rasterize] ${files.length} svg, ${todo.length} rebuilt → public/gen`);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) (process.argv.includes('--worker') ? worker() : main()).catch((e) => { console.error(e); process.exit(1); });
