/**
 * The painted figures (plates): how each one stands, its faces, and the life of the paper.
 * A figure is a single painting on a fine mesh; the vertex shader makes it breathe, lets the head follow a little later,
 * flutters what is far from the body and bends the sheet when it moves. Eyes and mouth are small painted patches laid over it.
 */
import * as THREE from 'three';
import traje from '../data/corpo.json';
import { PPU, PAPER_BACK, asset, hasAsset, part } from './paper';

/** The faces of a sheet, in order (tools/rostos.py), and which one stands for each mood of the script. */
export const FACES = ['pisca', 'feliz', 'aflito', 'bravo', 'dor', 'susto'];
const MOOD: Record<string, string> = {
  happy: 'feliz', proud: 'feliz', worried: 'aflito', sad: 'aflito', confused: 'aflito', tired: 'aflito', pranto: 'aflito',
  angry: 'bravo', focus: 'bravo', hurt: 'dor', shock: 'susto', blink: 'pisca', sleep: 'pisca', riso: 'feliz',
};
export const faceFor = (mood: string): number => FACES.indexOf(MOOD[mood]);

/** Characters with a painting for each movement; the others have one, or two (`-act`: in action). */
const POSES: Record<string, string[]> = { tomo: 'idle jump land run0 run1 run2 run3 wind hit hurt victory'.split(' ') };
export const posesOf = (id: string): string[] => POSES[id] ?? (hasAsset(`plates/${id}-act`) ? [id, `${id}-act`] : [id]);
/** The first painting of a character: the one it stands still in. */
export const stillOf = (id: string): string | null => { const p = posesOf(id)[0]; return hasAsset(`plates/${p}`) ? p : null; };
/** Paintings that look to the left; everybody in the game looks to the right until turned. */
const LEFT = /^(traca_rainha|guardiao|colosso|maestro|mascara_dupla|leviata|locomotiva|regente|encadernador)(-act)?$/;
/** The action sheet was painted at another size: how much larger each figure has to be for the head to match. */
const SIZE: Record<string, number> = {
  'turfa-act': 0.9, 'prisma-act': 1.04, 'traca_rainha-act': 1.18, 'guardiao-act': 1.14, 'colosso-act': 1.26, 'maestro-act': 1.05, 'mascara_dupla-act': 1.28, 'leviata-act': 1.03, 'regente-act': 1.3, 'encadernador-act': 1.18,
};

/** What moves one figure; shared by its front, its back and its face. */
export interface Vida { uLife: { value: THREE.Vector4 }; uMove: { value: THREE.Vector4 }; uBox: { value: THREE.Vector4 } }
export const vida = (): Vida => ({ uLife: { value: new THREE.Vector4() }, uMove: { value: new THREE.Vector4() }, uBox: { value: new THREE.Vector4(1, 1, 0, 0.6) } });
const HEAD = /* glsl */`
uniform vec4 uLife;  // time, breath, flutter, flap
uniform vec4 uMove;  // nod, bend, stretch of the body, sway of the head
uniform vec4 uBox;   // height, half width, x of the head, height of the neck (0..1)
vec2 vida(vec2 p) {
  float h = clamp(p.y / uBox.x, 0., 1.15), s = sin(uLife.x * 2.1);
  p.x += p.x * uLife.y * 1.5 * s * exp(-pow((h - uBox.w * .72) / .2, 2.));
  p.y += uBox.x * (uLife.y * s + uMove.z) * smoothstep(.04, .6, h);
  float k = smoothstep(uBox.w - .07, uBox.w + .11, h), a = (uMove.x + uLife.y * 1.4 * sin(uLife.x * 2.1 - 1.)) * k;
  vec2 c = vec2(uBox.z, uBox.w * uBox.x), q = p - c;
  p = c + vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a));
  p.x += uBox.x * uMove.w * k;
  float e = smoothstep(.5, 1.3, abs(p.x - uBox.z) / uBox.y);
  p.y += uBox.x * e * (uLife.z * sin(uLife.x * 3.3 + p.x * 4.) + uLife.w * sin(uLife.x * 14.));
  p.x += uBox.x * (e * uLife.z * .6 * sin(uLife.x * 2.6 + p.y * 5.) + uMove.y * h * h);
  return p;
}
`;
export function alive<T extends THREE.Material>(m: T, u: Vida): T {
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.vertexShader = HEAD + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  transformed.xy = vida(transformed.xy);');
  };
  m.customProgramCacheKey = () => 'vida';
  return m;
}

/** One painting of a puppet, standing at the origin. Its own space is in world units of the painting (y up from the ground). */
export interface Quadro { id: string; g: THREE.Group; box: THREE.Vector4; face: THREE.Mesh | null; mouth: THREE.Mesh | null; own: THREE.Material[] }

const panos = new Map<string, THREE.PlaneGeometry>();
/** A piece of painting at (x, y, w, h) drawing units of the figure, on a mesh fine enough to follow the paper; `n` of `cells`: which picture of a sheet. */
function pano(id: string, x: number, y: number, w: number, h: number, nx: number, ny: number, n = 0, cells = 1): THREE.PlaneGeometry {
  const key = `${id}:${x}:${y}:${w}:${n}`, had = panos.get(key);
  if (had) return had;
  const a = asset(`plates/${id}`), foot = a.pe ?? a.w / 2, g = new THREE.PlaneGeometry(w / PPU, h / PPU, nx, ny), uv = g.attributes.uv as THREE.BufferAttribute;
  g.translate((x + w / 2 - foot) / PPU, (a.h + (a.sobe ?? 0) - y - h / 2) / PPU, 0);
  if (cells > 1) for (let i = 0; i < uv.count; i++) uv.setX(i, (uv.getX(i) + n) / cells);
  panos.set(key, g);
  return g;
}

/** `unit`: world units per drawing unit. */
export function quadro(id: string, unit: number, u: Vida): Quadro {
  const key = `plates/${id}`, a = asset(key), p = part(key), g = new THREE.Group(), s = unit * PPU * (SIZE[id] ?? 1);
  const [hx, hy, hr] = a.cabeca ?? [a.w / 2, a.h * 0.25, a.h * 0.25], foot = a.pe ?? a.w / 2;
  const geo = pano(id, p.x, p.y, p.w, p.h, 12, 16), own: Quadro['own'] = [];
  const opts = { map: p.tex, alphaTest: 0.45, alphaToCoverage: true, metalness: 0 };
  const front = new THREE.Mesh(geo, alive(new THREE.MeshStandardMaterial({ ...opts, roughness: 0.92 }), u));
  front.castShadow = true;
  front.customDepthMaterial = alive(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: p.tex, alphaTest: 0.45 }), u);
  // the back of the sheet: the same outline in plain paper, seen while it turns
  const back = new THREE.Mesh(geo, alive(new THREE.MeshStandardMaterial({ ...opts, color: 0x000000, emissive: PAPER_BACK, emissiveIntensity: 0.85, roughness: 1, side: THREE.BackSide }), u));
  back.position.z = -0.018;
  own.push(front.material as THREE.Material, back.material as THREE.Material, front.customDepthMaterial);
  g.add(front, back);
  const patch = (name: string, cells: number): THREE.Mesh | null => {
    if (!a.parts[name]) return null;
    const r = part(key, name), m = new THREE.Mesh<THREE.PlaneGeometry>(undefined, alive(new THREE.MeshStandardMaterial({
      map: r.tex, transparent: true, alphaTest: 0.02, metalness: 0, roughness: 0.92, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }), u));
    m.position.z = 0.002; m.renderOrder = 1; m.visible = false;
    m.userData.cell = (n: number) => pano(id, r.x, r.y, r.w, r.h, 4, 3, n, cells);
    m.geometry = m.userData.cell(0);
    own.push(m.material as THREE.Material);
    g.add(m);
    return m;
  };
  const face = patch('rosto', FACES.length), mouth = patch('boca', 2);
  g.scale.set(LEFT.test(id) ? -s : s, s, 1);
  g.name = key;
  const tall = (a.h + (a.sobe ?? 0)) / PPU;
  return { id, g, face, mouth, own, box: new THREE.Vector4(tall, a.w / PPU / 2, (hx - foot) / PPU, Math.max(0.3, Math.min(0.85, 1 - (hy + hr * 0.62) / a.h))) };
}

/** Shows picture `n` of a sheet of eyes or mouths (−1: the painting as it is). */
export function cell(m: THREE.Mesh | null, n: number): void {
  if (!m) return;
  m.visible = n >= 0;
  if (n >= 0) m.geometry = m.userData.cell(n);
}

// ------------------------------------------------------------------ what Tomo wears

/** `pecas`: the point of the body each thing hangs from, the point of its picture that goes there, and how far in front (or behind).
 *  `corpo`: where those points are on each painting of Tomo: x, y, turn in degrees (counterclockwise) and size. */
const PECAS = traje.pecas as unknown as Record<string, { em: string; pivo: [number, number]; z: number }>;
const CORPO = traje.corpo as unknown as Record<string, Record<string, [number, number, number, number?]>>;
/** Something worn or held, in place on one painting. */
export function peca(name: string, pose: string, u: Vida, own: THREE.Material[]): THREE.Mesh | null {
  const d = PECAS[name], at = d && CORPO[pose]?.[d.em], key = `traje/${name}`;
  if (!at || !hasAsset(key)) return null;
  const p = part(key), a = asset(`plates/${pose}`), [x, y, turn, k = 1] = at, id = `${name}@${pose}`, s = k / PPU;
  let g = panos.get(id);
  if (!g) {
    g = new THREE.PlaneGeometry(p.w * s, p.h * s, 4, 4);
    g.translate((p.x + p.w / 2 - d.pivo[0]) * s, (d.pivo[1] - p.y - p.h / 2) * s, 0);
    g.rotateZ(THREE.MathUtils.degToRad(turn));
    g.translate((x - (a.pe ?? a.w / 2)) / PPU, (a.h + (a.sobe ?? 0) - y) / PPU, 0);
    panos.set(id, g);
  }
  const mat = alive(new THREE.MeshStandardMaterial({ map: p.tex, alphaTest: 0.45, alphaToCoverage: true, metalness: 0, roughness: 0.92, side: THREE.DoubleSide }), u), m = new THREE.Mesh(g, mat);
  m.position.z = d.z;
  m.castShadow = true;
  own.push(mat);
  return m;
}
