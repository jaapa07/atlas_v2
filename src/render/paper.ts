/** Paper pieces: loads the rasterized manifest and builds cut-out sprites and extruded cardboard grounds. */
import { localFile } from '../core/files';
import * as THREE from 'three';
import { SVGLoader } from 'three/examples/jsm/loaders/SVGLoader.js';

export const PPU = 160; // svg units per world unit

interface PartEntry { file: string; x: number; y: number; w: number; h: number; v?: string }
interface AssetEntry {
  w: number; h: number; parts: Record<string, PartEntry>;
  /** Painted figures: the x they stand on, how far off the ground they are, and the centre and radius of the head. */
  pe?: number; sobe?: number; cabeca?: [number, number, number]; busto?: [number, number, number];
}
interface Manifest { assets: Record<string, AssetEntry> }

let manifest: Manifest = { assets: {} };

const rawGrounds = import.meta.glob('/assets/art/**/chao_*.svg', { eager: true, query: '?raw', import: 'default' }) as Record<string, string>;

/** The list of every picture. The pictures themselves come when somebody asks for them. */
export async function loadManifest(): Promise<void> {
  THREE.DefaultLoadingManager.setURLModifier(localFile);
  const r = await fetch(localFile('./gen/manifest.json'), { cache: 'no-cache' });
  manifest = await r.json();
}

export function hasAsset(id: string, part = 'main'): boolean { return !!manifest.assets[id]?.parts[part]; }
export function asset(id: string): AssetEntry {
  const a = manifest.assets[id];
  if (!a) throw new Error(`asset ausente: ${id}`);
  return a;
}
/** Where a picture is; the mark of its contents goes along, so a stored copy is never an old one. */
function address(p: PartEntry): string {
  const u = localFile(`./gen/${p.file}`);
  return p.v && !/^(data|blob):/.test(u) ? `${u}?${p.v}` : u;
}
export function texUrl(id: string, name = 'main'): string { return address(asset(id).parts[name]); }

// ------------------------------------------------------------------ pictures on their way

const textures = new Map<string, THREE.Texture>();
const coming = new Map<string, Promise<void>>();   // on the wire
const wanted = new Set<string>();                  // asked for by the scene being built
const later: PartEntry[] = [];                     // asked for in advance; they give way to what is wanted now
let quiet = false, carrying = 0;

function bring(p: PartEntry, low = false): Promise<void> {
  const had = coming.get(p.file);
  if (had) return had;
  const t = textures.get(p.file)!, url = address(p);
  const trip = new Promise<void>((ok) => {
    const img = new Image();
    let tries = 3;
    if (low) img.setAttribute('fetchpriority', 'low');
    img.onload = () => { void img.decode().catch(() => undefined).then(() => { t.image = img; t.needsUpdate = true; ok(); }); };
    img.onerror = () => { if (--tries > 0) setTimeout(() => { img.src = url; }, 900 * (3 - tries)); else ok(); };   // it is asked for again the next time it is used
    img.src = url;
  }).then(() => { coming.delete(p.file); });
  coming.set(p.file, trip);
  return trip;
}

/** Brings what was asked for in advance, a few at a time and only while nothing else is on its way. */
function pump(): void {
  while (carrying < 4 && later.length && ![...wanted].some((f) => coming.has(f))) {
    const p = later.shift()!;
    if (textures.get(p.file)!.image || coming.has(p.file)) continue;
    carrying++;
    void bring(p, true).then(() => { carrying--; pump(); });
  }
}

export function part(id: string, name = 'main'): PartEntry & { tex: THREE.Texture } {
  const p = asset(id).parts[name];
  if (!p) throw new Error(`parte ausente: ${id}:${name}`);
  let tex = textures.get(p.file);
  if (!tex) {
    tex = new THREE.Texture();
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    textures.set(p.file, tex);
  }
  if (!tex.image) {
    if (quiet) { if (!coming.has(p.file) && !later.includes(p)) later.push(p); }
    else { wanted.add(p.file); void bring(p); }
  }
  return { ...p, tex };
}

/** The texture of a piece once its picture is there. */
export async function loaded(id: string, name = 'main'): Promise<THREE.Texture> {
  const p = part(id, name);
  if (!p.tex.image) await bring(p);
  return p.tex;
}

/** Resolves when every picture the last scene asked for is there, or after `most` seconds. `tell`: how much of it has arrived. */
export async function settled(most = 20, tell?: (k: number) => void): Promise<void> {
  const end = performance.now() + most * 1000;
  let all = 0, there = 0;
  for (;;) {
    const open = [...wanted].filter((f) => coming.has(f));
    wanted.clear();
    if (!open.length) { tell?.(1); pump(); return; }
    all += open.length;
    for (const f of open) wanted.add(f);
    const left = end - performance.now();
    const trips = Promise.all(open.map((f) => coming.get(f)!.then(() => { there++; tell?.(there / all); })));
    const late = await Promise.race([trips.then(() => false), new Promise<boolean>((r) => setTimeout(() => r(true), Math.max(0, left)))]);
    if (late) { wanted.clear(); pump(); return; }
  }
}

/** Whatever `ask` uses is brought in the background, for later. */
export function inAdvance(ask: () => void): void {
  quiet = true;
  try { ask(); } finally { quiet = false; }
  pump();
}

/** Every picture of an asset. */
export const partsOf = (id: string): string[] => Object.keys(manifest.assets[id]?.parts ?? {});

/** Pictures a scene shows, by file. */
function seenIn(scene: THREE.Object3D, out: Set<THREE.Texture>): void {
  scene.traverse((o) => {
    const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | THREE.MeshStandardMaterial[] | undefined;
    for (const q of Array.isArray(m) ? m : m ? [m] : []) { if (q.map) out.add(q.map); if (q.emissiveMap) out.add(q.emissiveMap); }
  });
}
const lastSeen = new Map<THREE.Texture, number>();
let turn = 0;
/** Keeps in video memory only what the last few scenes showed; the rest goes up again when it is needed (a phone does not hold the whole Atlas). */
export function tidy(scene: THREE.Object3D, keep = 3): void {
  const now = new Set<THREE.Texture>();
  seenIn(scene, now);
  turn++;
  for (const t of textures.values()) {
    const at = lastSeen.get(t);
    if (now.has(t) || at === undefined) lastSeen.set(t, turn);
    else if (turn - at >= keep) { t.dispose(); lastSeen.set(t, Infinity); }   // gone until somebody shows it again
  }
}

// ------------------------------------------------------------------ materials

const frontCache = new Map<string, THREE.MeshStandardMaterial>();
const backCache = new Map<string, THREE.MeshStandardMaterial>();
const depthCache = new Map<string, THREE.MeshDepthMaterial>();

export const PAPER_BACK = new THREE.Color('#d6c4a0');

function frontMat(tex: THREE.Texture, key: string): THREE.MeshStandardMaterial {
  let m = frontCache.get(key);
  if (!m) { m = new THREE.MeshStandardMaterial({ map: tex, alphaTest: 0.45, alphaToCoverage: true, roughness: 0.92, metalness: 0, side: THREE.FrontSide }); frontCache.set(key, m); }
  return m;
}
function backMat(tex: THREE.Texture, key: string): THREE.MeshStandardMaterial {
  let m = backCache.get(key);
  if (!m) {
    m = new THREE.MeshStandardMaterial({ map: tex, color: 0x000000, emissive: PAPER_BACK, emissiveIntensity: 0.85, alphaTest: 0.45, alphaToCoverage: true, roughness: 1, side: THREE.FrontSide });
    backCache.set(key, m);
  }
  return m;
}
function depthMat(tex: THREE.Texture, key: string): THREE.MeshDepthMaterial {
  let m = depthCache.get(key);
  if (!m) { m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.45 }); depthCache.set(key, m); }
  return m;
}

export interface SpriteOpts {
  /** anchor in svg units within the asset viewBox; default bottom-centre */
  anchor?: [number, number];
  back?: boolean; // show a paper back with thickness
  shadow?: boolean;
  receive?: boolean;
  unique?: boolean; // own material (for fading)
}

/**
 * A cut-out piece. Returned group's origin is at the anchor, the art faces +Z.
 * A slightly recessed, flipped copy acts as the paper's back so turning shows thickness.
 */
export function paperSprite(id: string, partName = 'main', o: SpriteOpts = {}): THREE.Group {
  const a = asset(id);
  const p = part(id, partName);
  const [ax, ay] = o.anchor ?? [a.w / 2, a.h];
  const g = new THREE.Group();
  g.name = `${id}:${partName}`;
  const geo = new THREE.PlaneGeometry(p.w / PPU, p.h / PPU);
  const cx = (p.x + p.w / 2 - ax) / PPU, cy = -(p.y + p.h / 2 - ay) / PPU;
  const key = p.file;
  const fm = o.unique ? frontMat(p.tex, key).clone() : frontMat(p.tex, key);
  const front = new THREE.Mesh(geo, fm);
  front.position.set(cx, cy, 0);
  front.castShadow = o.shadow ?? true;
  front.receiveShadow = o.receive ?? false;
  front.customDepthMaterial = depthMat(p.tex, key);
  g.add(front);
  if (o.back ?? true) {
    const back = new THREE.Mesh(geo, o.unique ? backMat(p.tex, key).clone() : backMat(p.tex, key));
    // same plane, drawn only from behind: physically the mirrored silhouette of the cut paper
    back.position.set(cx, cy, -0.018);
    (back.material as THREE.Material).side = THREE.BackSide;
    back.castShadow = false;
    g.add(back);
  }
  return g;
}

/** Flat piece lying on the ground (tears, plates, bridges). Anchor at centre. */
export function paperDecal(id: string, partName = 'main', width?: number): THREE.Mesh {
  const a = asset(id);
  const p = part(id, partName);
  const k = width ? width / (a.w / PPU) : 1;
  const geo = new THREE.PlaneGeometry((p.w / PPU) * k, (p.h / PPU) * k);
  geo.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: p.tex, alphaTest: 0.3, roughness: 0.95, transparent: true, depthWrite: true }));
  m.position.set(((p.x + p.w / 2 - a.w / 2) / PPU) * k, 0, ((p.y + p.h / 2 - a.h / 2) / PPU) * k);
  m.receiveShadow = true;
  const holder = new THREE.Mesh();
  holder.add(m);
  return holder;
}

// ------------------------------------------------------------------ grounds

/** Extruded cardboard slab from the SVG's #outline path, textured with its own raster; its sides carry the edge of the painting down, darker. */
export function paperGround(id: string, thickness = 0.07, edge?: string): THREE.Mesh {
  const key = Object.keys(rawGrounds).find((k) => k.endsWith(`${id}.svg`));
  if (!key) throw new Error(`chão sem svg: ${id}`);
  const raw = rawGrounds[key];
  const d = raw.match(/id="outline"\s+d="([^"]+)"/)?.[1] ?? raw.match(/d="([^"]+)"\s+id="outline"/)?.[1];
  if (!d) throw new Error(`chão sem #outline: ${id}`);
  const data = new SVGLoader().parse(`<svg xmlns="http://www.w3.org/2000/svg"><path d="${d}"/></svg>`);
  const shapes = data.paths.flatMap((p) => p.toShapes());
  const scaled = shapes.map((s) => {
    const pts = s.getPoints(4).map((v) => new THREE.Vector2(v.x / PPU, v.y / PPU));
    return new THREE.Shape(pts);
  });
  const geo = new THREE.ExtrudeGeometry(scaled, { depth: thickness, bevelEnabled: false, curveSegments: 4 });
  const a = asset(id);
  const p = part(id);
  // UV caps from svg space into the cropped raster
  const pos = geo.attributes.position as THREE.BufferAttribute;
  const uv = geo.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) {
    const xs = pos.getX(i) * PPU, ys = pos.getY(i) * PPU;
    uv.setXY(i, (xs - p.x) / p.w, 1 - (ys - p.y) / p.h);
  }
  geo.rotateX(Math.PI / 2);
  geo.translate(-a.w / PPU / 2, 0, -a.h / PPU / 2);
  const top = new THREE.MeshStandardMaterial({ map: p.tex, roughness: 0.95 });
  let rim = top;
  if (edge) { // a thick floor shows its painted side: the picture runs around the outline, its top at the edge
    const e = part(edge);
    e.tex.wrapS = THREE.RepeatWrapping;
    for (const q of geo.groups) if (q.materialIndex === 1) for (let i = q.start; i < q.start + q.count; i++) uv.setXY(i, (pos.getX(i) + pos.getZ(i)) / 8, 1 + pos.getY(i) / thickness);
    rim = new THREE.MeshStandardMaterial({ map: e.tex, roughness: 1 });
  }
  const mesh = new THREE.Mesh(geo, [top, rim]);
  mesh.receiveShadow = true;
  return mesh;
}

/** Large upright backdrop (sky, walls) without border/back. */
export function paperBackdrop(id: string, width: number): THREE.Mesh {
  const a = asset(id);
  const p = part(id);
  const k = width / (a.w / PPU);
  const geo = new THREE.PlaneGeometry((p.w / PPU) * k, (p.h / PPU) * k);
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: p.tex, color: '#ffffff', toneMapped: false }));
  m.userData.height = (a.h / PPU) * k;
  return m;
}
