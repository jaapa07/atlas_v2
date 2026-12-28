/**
 * Paper relief: gives the flat vector art the look of the painted plates.
 *
 * Every filled shape of a drawing is treated as its own sheet of handmade paper: it catches light on the edge
 * that faces the lamp (upper left), turns away on the opposite edge, throws a soft shadow on the sheets below
 * and carries its own bit of crumple, fibre and watercolour mottling. Ink lines get thinner and take the colour
 * of the sheet they belong to. Floors and walls go through `chao()`, where height is read from the picture
 * itself (light stones stand out of dark joints) and the material comes from the place.
 */
import { Resvg } from '@resvg/resvg-js';
import sharp from 'sharp';
import { join } from 'node:path';

const DIR = join(import.meta.dirname, '..', 'assets/materiais');
export type Material = 'papel' | 'amassado' | 'areia' | 'neve' | 'pedra' | 'madeira' | 'pano' | 'grama' | 'craquele' | 'mancha';
interface Sheet { d: Buffer; n: number }
const sheets = new Map<Material, Sheet>();
export async function loadMaterials(): Promise<void> {
  for (const m of ['papel', 'amassado', 'areia', 'neve', 'pedra', 'madeira', 'pano', 'grama', 'craquele', 'mancha'] as Material[]) {
    const { data, info } = await sharp(join(DIR, `${m}.webp`)).grayscale().raw().toBuffer({ resolveWithObject: true });
    sheets.set(m, { d: data, n: info.width });
  }
}
const tex = (s: Sheet, x: number, y: number): number => { const n = s.n; return s.d[(((y % n) + n) % n) * n + (((x % n) + n) % n)] - 128; };

type RGB = [number, number, number];
const clamp = (v: number, a = 0, b = 255): number => (v < a ? a : v > b ? b : v);
const lum = (r: number, g: number, b: number): number => 0.299 * r + 0.587 * g + 0.114 * b;
const hash = (n: number): number => { let h = Math.imul(n ^ 0x9e3779b9, 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const hex = (c: string): RGB | null => {
  const m = c.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (m) { const h = m[1].length === 3 ? [...m[1]].map((x) => x + x).join('') : m[1]; return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) as RGB; }
  return c === 'white' ? [255, 255, 255] : c === 'black' ? [0, 0, 0] : null;
};
const css = (c: RGB): string => '#' + c.map((v) => Math.round(clamp(v)).toString(16).padStart(2, '0')).join('');

// ------------------------------------------------------------------ svg rewriting

const SHAPES = new Set(['path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line']);
interface Paint { fill: string; stroke: string; sw: number; op: number }
const attr = (tag: string, name: string): string | undefined => tag.match(new RegExp(`\\s${name}="([^"]*)"`))?.[1];
const drop = (tag: string, ...names: string[]): string => names.reduce((t, n) => t.replace(new RegExp(`\\s${n}="[^"]*"`, 'g'), ''), tag);

/** Average colour of the gradients and patterns, so lines drawn over them can take their tint. */
function paints(svg: string): Map<string, RGB> {
  const out = new Map<string, RGB>();
  for (const m of svg.matchAll(/<(linearGradient|radialGradient|pattern)\b[^>]*\bid="([^"]+)"[^>]*>([\s\S]*?)<\/\1>/g)) {
    const cs = [...m[3].matchAll(/(?:stop-color|fill)="(#[0-9a-fA-F]{3,6})"/g)].map((c) => hex(c[1])!).filter(Boolean);
    if (cs.length) out.set(m[2], m[1] === 'pattern' ? cs[0] : ([0, 1, 2].map((i) => cs.reduce((s, c) => s + c[i], 0) / cs.length) as RGB));
  }
  return out;
}

/**
 * Two versions of a drawing: `cor`, with fine tinted lines, and `ordem`, where each sheet is painted flat with
 * its place in the pile (used to know what lies over what).
 */
export function separate(svg: string, line = 0.7): { cor: string; ordem: string; n: number } {
  const grads = paints(svg);
  const rgbOf = (f: string): RGB | null => { const u = f.match(/^url\(#([^)]+)\)/); return u ? grads.get(u[1]) ?? null : hex(f); };
  const re = /<!--[\s\S]*?-->|<(\/?)([a-zA-Z]+)((?:\s+[\w:-]+="[^"]*")*)\s*(\/?)>/g;
  const stack: Paint[] = [{ fill: '#000000', stroke: 'none', sw: 1, op: 1 }];
  let cor = '', ordem = '', at = 0, defs = 0, n = 0;
  for (const m of svg.matchAll(re)) {
    cor += svg.slice(at, m.index); ordem += svg.slice(at, m.index); at = m.index! + m[0].length;
    const [all, close, name, attrs, self] = m;
    if (!name) { cor += all; ordem += all; continue; }
    const hidden = /^(defs|clipPath|pattern|mask|linearGradient|radialGradient|filter)$/.test(name);
    if (hidden) { if (close) defs--; else if (!self) defs++; cor += all; ordem += all; continue; }
    if (defs > 0) { cor += all; ordem += all; continue; }
    if (close) { if (name === 'g' || name === 'svg') stack.pop(); cor += all; ordem += all; continue; }
    const p = stack[stack.length - 1];
    const own: Paint = {
      fill: attr(attrs, 'fill') ?? p.fill, stroke: attr(attrs, 'stroke') ?? p.stroke, sw: Number(attr(attrs, 'stroke-width') ?? p.sw),
      op: p.op * Number(attr(attrs, 'opacity') ?? 1),
    };
    if (name === 'g' || name === 'svg') {
      if (!self) stack.push(own);
      cor += all; ordem += `<${name}${drop(attrs, 'opacity', 'fill-opacity', 'stroke-opacity', 'fill', 'stroke')}${self}>`;
      continue;
    }
    if (!SHAPES.has(name)) { cor += all; ordem += all; continue; }
    const f = own.fill === 'none' || name === 'line' ? null : rgbOf(own.fill), s = own.stroke === 'none' ? null : rgbOf(own.stroke);
    const inkLine = !!s && lum(...s) < 62;
    let a = attrs;
    if (inkLine && f && own.op > 0.5) {
      // the line belongs to this sheet: a deep, warm shade of its own colour
      const dark = lum(...f) < 62;
      const t = dark ? (f.map((v, i) => v * 0.45 + [30, 20, 24][i] * 0.55) as RGB) : (f.map((v, i) => v * 0.3 + [50, 28, 30][i] * 0.7) as RGB);
      a = `${drop(a, 'stroke', 'stroke-width')} stroke="${css(t)}" stroke-width="${(own.sw * line).toFixed(2)}"`;
    } else if (inkLine) a = `${drop(a, 'stroke', 'stroke-width')} stroke="#3d2a2e" stroke-width="${(own.sw * (own.sw > 5 ? 0.95 : 0.82)).toFixed(2)}"`;
    else if (s && f) a = `${drop(a, 'stroke-width')} stroke-width="${(own.sw * 0.85).toFixed(2)}"`;
    cor += `<${name}${a}${self}>`;
    // glazes and loose lines are ink on the sheet, not sheets themselves
    const glaze = own.op * Number(attr(attrs, 'fill-opacity') ?? 1) < 0.6;
    if (own.fill === 'none' || name === 'line' || glaze) continue;
    n++;
    const id = css([255, n >> 8, n & 255]);
    ordem += `<${name}${drop(attrs, 'fill', 'stroke', 'stroke-width', 'opacity', 'fill-opacity', 'stroke-opacity', 'stroke-dasharray')} fill="${id}" stroke="${s ? id : 'none'}" stroke-width="${s ? (own.sw * (inkLine ? line : 0.85)).toFixed(2) : 0}"${self}>`;
  }
  return { cor: cor + svg.slice(at), ordem: ordem + svg.slice(at), n };
}

/** Flat render (no smoothing) of the pile order: 0 where nothing lies. */
export function order(svg: string, zoom: number): { id: Uint16Array; w: number; h: number } {
  const r = new Resvg(svg, { fitTo: { mode: 'zoom', value: zoom }, shapeRendering: 1 }).render();
  const px = r.pixels, id = new Uint16Array(r.width * r.height);
  for (let i = 0; i < id.length; i++) if (px[i * 4 + 3] > 127 && px[i * 4] > 200) id[i] = (px[i * 4 + 1] << 8) | px[i * 4 + 2];
  return { id, w: r.width, h: r.height };
}

export function box(a: Float32Array, w: number, h: number, r: number): Float32Array {
  if (r < 1) return a;
  const t = new Float32Array(w * h), o = new Float32Array(w * h), k = 1 / (2 * r + 1);
  for (let y = 0; y < h; y++) {
    let s = 0; const row = y * w;
    for (let x = -r; x <= r; x++) s += a[row + clamp(x, 0, w - 1)];
    for (let x = 0; x < w; x++) { t[row + x] = s * k; s += a[row + Math.min(w - 1, x + r + 1)] - a[row + Math.max(0, x - r)]; }
  }
  for (let x = 0; x < w; x++) {
    let s = 0;
    for (let y = -r; y <= r; y++) s += t[clamp(y, 0, h - 1) * w + x];
    for (let y = 0; y < h; y++) { o[y * w + x] = s * k; s += t[Math.min(h - 1, y + r + 1) * w + x] - t[Math.max(0, y - r) * w + x]; }
  }
  return o;
}

/** Shapes a cut-out drawing in place. `src` is straight-alpha RGBA, `id` the pile order of the same pixels. */
export function sheetsInRelief(src: Buffer, id: Uint16Array, w: number, h: number, scale: number, seed: number, force = 1, glows = 0): void {
  const pap = sheets.get('papel')!, cru = sheets.get('amassado')!, net = sheets.get('craquele')!, blot = sheets.get('mancha')!;
  const f = 2 / scale; // the materials are drawn for scale 2: sheets rendered smaller read them in bigger steps
  const N = w * h, at = (x: number, y: number): number => (x < 0 || y < 0 || x >= w || y >= h ? 0 : id[y * w + x]);
  // the box each sheet occupies, for its own top-to-bottom tone
  const bx = new Map<number, [number, number, number, number]>();
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = id[y * w + x]; if (!i) continue;
    const b = bx.get(i); if (!b) bx.set(i, [x, y, x, y]); else { if (x < b[0]) b[0] = x; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y; }
  }
  const lit = new Float32Array(N), dark = new Float32Array(N), cast = new Float32Array(N), round = new Float32Array(N);
  const near = [0.6, 1.2, 1.9].map((d) => d * scale), wide = [3.5, 6, 9, 13].map((d) => d * scale), throwD = [0.9, 1.8, 2.8, 4, 5.4].map((d) => d * scale);
  const LX = -0.62, LY = -0.78;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x, me = id[i]; if (!me) continue;
    let a = 0, b = 0, r = 0;
    for (const d of near) {
      const dx = Math.round(LX * d), dy = Math.round(LY * d);
      if (at(x + dx, y + dy) < me) a++;
      if (at(x - dx, y - dy) < me) b++;
    }
    for (const d of wide) {
      const dx = Math.round(LX * d), dy = Math.round(LY * d);
      if (at(x + dx, y + dy) !== me) r += 1;
      if (at(x - dx, y - dy) !== me) r -= 1;
    }
    lit[i] = a / near.length; dark[i] = b / near.length; round[i] = r / wide.length;
    for (let k = 0; k < throwD.length; k++) {
      const d = throwD[k];
      if (at(x + Math.round(LX * d), y + Math.round(LY * d)) > me) { cast[i] = 1 - k / (throwD.length + 1); break; }
    }
  }
  const s1 = Math.max(1, Math.round(0.5 * scale)), s2 = Math.max(1, Math.round(0.9 * scale)), s3 = Math.max(1, Math.round(2.4 * scale));
  const L = box(lit, w, h, s1), D = box(dark, w, h, s1), C = box(cast, w, h, s2), R = box(box(round, w, h, s3), w, h, s3);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x; if (!src[i * 4 + 3]) continue;
    const me = id[i];
    let r = src[i * 4], g = src[i * 4 + 1], b = src[i * 4 + 2];
    const l0 = lum(r, g, b), ink = l0 < 46 ? 0.35 : 1; // lines and black pieces keep their weight
    const glow = r > 232 && g > 176 && b < 178 && r - b > 70 && l0 > 180 ? glows : 0; // flames and lamp glass shine
    const q = me * 7919 + seed, ox = Math.floor(hash(q) * 1024), oy = Math.floor(hash(q + 1) * 1024);
    const bb = me ? bx.get(me)! : null;
    const v = bb ? (y - bb[1]) / Math.max(8 * scale, bb[3] - bb[1]) : 0.5;
    const X = Math.round(x * f), Y = Math.round(y * f), s = force * ink * (1 - glow * 0.85);
    let k = 1 + (tex(pap, X + ox, Y + oy) * 0.0038 + tex(cru, (X + oy) >> 1, (Y + ox) >> 1) * 0.002 + tex(net, X + oy, Y + ox) * 0.0044) * s;
    k *= 1.06 - 0.17 * v * ink * (1 - glow);          // each sheet is a little lighter at the top
    k *= 1 + R[i] * 0.24 * s;                         // broad roundness
    k *= 1 + (hash(q + 2) - 0.5) * 0.06;              // no two sheets are quite the same colour
    k *= 1 - D[i] * 0.3 * s;
    const m = tex(blot, X + ox, Y + oy) * 0.0012 * s, n = tex(blot, Y + oy + 400, X + ox + 200) * 0.0011 * s; // watercolour: warm and cool pools
    r *= k * (1 + m + n); g *= k * (1 + n + m * 0.15); b *= k * (1 - m * 1.1 + n * 0.6);
    const hi = L[i] * 0.4 * s + glow * 0.2;
    r += (255 - r) * hi; g += (247 - g) * hi; b += (214 - b) * hi;
    const sh = C[i] * 0.5 * force;
    r *= 1 - sh; g *= 1 - sh * 1.03; b *= 1 - sh * 0.88;
    src[i * 4] = clamp(r); src[i * 4 + 1] = clamp(g); src[i * 4 + 2] = clamp(b);
  }
}

// ------------------------------------------------------------------ floors and walls

/** What a patch of floor is made of, from the place and its colour. */
function materialFor(id: string, r: number, g: number, b: number): Material {
  const green = g > r * 1.08 && g > b * 1.05, blue = b > r * 1.15;
  if (/dunas|oasis|porto$/.test(id)) return blue ? 'papel' : r > 205 && g > 150 && b < 150 && /porto/.test(id) ? 'madeira' : 'areia';
  if (/ilhas_tinta/.test(id)) return blue ? 'pedra' : 'areia';
  if (/neve/.test(id)) return 'neve';
  if (/trilha|aldeia|lagoa/.test(id)) return green ? 'grama' : 'pedra';
  if (/madeira|cais|teatro|vagao|fundo_vagao|estante|fundo_estacao/.test(id)) return 'madeira';
  if (/tunel/.test(id)) return 'madeira';
  if (/largo/.test(id) && r > g * 1.7) return 'pano';
  if (/castelo/.test(id) && r > g * 1.7) return 'pano';
  if (/ouro|azul/.test(id)) return 'pano';
  if (/ceu|mar/.test(id)) return 'papel';
  return 'pedra';
}

/** Flat colour regions of a picture: one label per stone, plank or patch. */
function regions(src: Buffer, w: number, h: number, tol: number): { lab: Int32Array; size: number[] } {
  const N = w * h, par = new Int32Array(N); for (let i = 0; i < N; i++) par[i] = i;
  const find = (a: number): number => { while (par[a] !== a) { par[a] = par[par[a]]; a = par[a]; } return a; };
  const same = (a: number, b: number): boolean => Math.abs(src[a * 4] - src[b * 4]) + Math.abs(src[a * 4 + 1] - src[b * 4 + 1]) + Math.abs(src[a * 4 + 2] - src[b * 4 + 2]) <= tol;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x;
    if (x && same(i, i - 1)) { const a = find(i), b = find(i - 1); if (a !== b) par[Math.max(a, b)] = Math.min(a, b); }
    if (y && same(i, i - w)) { const a = find(i), b = find(i - w); if (a !== b) par[Math.max(a, b)] = Math.min(a, b); }
  }
  const lab = new Int32Array(N), size: number[] = []; const seen = new Map<number, number>();
  for (let i = 0; i < N; i++) { const r = find(i); let l = seen.get(r); if (l === undefined) { l = size.length; seen.set(r, l); size.push(0); } lab[i] = l; size[l]++; }
  return { lab, size };
}

export interface ChaoOpts { wall?: boolean; scale: number; seed: number }
/** Relief for a floor or a wall: stones, planks and patches rise out of their joints, each with its own tone. */
export function chao(src: Buffer, w: number, h: number, id: string, o: ChaoOpts): void {
  const N = w * h, L = new Float32Array(N), u = o.scale * 1.6;
  for (let i = 0; i < N; i++) L[i] = lum(src[i * 4], src[i * 4 + 1], src[i * 4 + 2]);
  const S = box(L, w, h, 1);
  const { lab, size } = regions(src, w, h, 6);
  const ds = [2, 4, 7].map((d) => Math.max(1, d * u)), wt = [0.5, 0.32, 0.18];
  const e = new Float32Array(N), T = 34;
  const g = (x: number, y: number): number => S[clamp(y, 0, h - 1) * w + clamp(x, 0, w - 1)];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x, me = S[i]; let v = 0;
    for (let k = 0; k < ds.length; k++) {
      const dx = Math.round(-0.62 * ds[k]), dy = Math.round(-0.78 * ds[k]);
      const a = me - g(x + dx, y + dy), b = me - g(x - dx, y - dy);
      v += (clamp(a / T, -1, 1) - 0.8 * clamp(b / T, -1, 1)) * wt[k]; // lit towards the lamp, shaded away from it
    }
    e[i] = v;
  }
  const E = box(e, w, h, 1), big = sheets.get('amassado')!, pap = sheets.get('papel')!;
  const mats = new Map<number, Sheet>();
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x; if (!src[i * 4 + 3]) continue;
    let r = src[i * 4], gg = src[i * 4 + 1], b = src[i * 4 + 2];
    const l = lab[i], sz = size[l];
    let m = mats.get(l); if (!m) { m = sheets.get(materialFor(id, r, gg, b))!; mats.set(l, m); }
    const piece = sz > 160 && sz < N * 0.12, q = l * 6151 + o.seed;
    const ox = piece ? Math.floor(hash(q) * 1024) : 0, oy = piece ? Math.floor(hash(q + 1) * 1024) : 0;
    const k0 = L[i] < 40 ? 0.6 : 1;
    let k = 1 + (tex(m, x + ox, y + oy) * 0.0072 + tex(pap, x, y) * 0.002) * k0;
    k *= 1 + tex(big, x >> 2, y >> 2) * 0.0026 + tex(big, (x >> 3) + 300, (y >> 3) + 90) * 0.0026; // slow, uneven wash
    if (piece) k *= 1 + (hash(q + 2) - 0.5) * 0.11;
    r *= k; gg *= k; b *= k;
    if (piece) { const t = (hash(q + 3) - 0.5) * 9; r += t; b -= t; }
    const v = E[i];
    if (v > 0) { const t = Math.min(0.3, v * 0.3); r += (255 - r) * t; gg += (247 - gg) * t; b += (225 - b) * t; }
    else { const t = Math.min(0.42, -v * 0.4); r *= 1 - t; gg *= 1 - t * 1.02; b *= 1 - t * 0.9; }
    if (o.wall) { const d = y / h, c = Math.min(1, (1 - d) * 7); const f = 0.8 + 0.2 * c; r *= f; gg *= f * 0.995; b *= f; }
    src[i * 4] = clamp(r); src[i * 4 + 1] = clamp(gg); src[i * 4 + 2] = clamp(b);
  }
}
