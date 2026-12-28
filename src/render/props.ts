/**
 * What stands in a room: single cut-outs, scenes of painted furniture (src/data/cenas.ts), the platforms to climb on
 * and the few pieces that move by themselves (fire, sails, hanging lamps).
 */
import * as THREE from 'three';
import { asset, hasAsset, paperSprite, part, PPU } from './paper';
import { buildScene } from './moveis';
import { contact, halo } from './luz';
import type { PropDef, RoomDef } from '../data/rooms';

/** Painted variants of a sprite: a row of trees should not be the same tree. */
const VARIANTS: Record<string, string[]> = { 'scenery/bosque/arvore_musgo': ['', '_b', '_c'], 'scenery/espelhos/pinheiro_gelo': ['', '_b'], 'scenery/arquipelago/coral_prop': ['', '_b'] };
const variant = (p: PropDef): string => { const v = VARIANTS[p.sprite]; return v ? p.sprite + v[Math.abs(Math.round(p.x * 7.3 + p.z * 13.1)) % v.length] : p.sprite; };

/** Drawings that became a scene of several pieces. */
const SCENE_FOR_SPRITE: Record<string, string> = { 'scenery/castelo/fachada': 'castelo_fachada', 'scenery/castelo/arco': 'arco_castelo', 'scenery/castelo/trono': 'trono', 'scenery/porao/vela': 'vela' };
/** Drawings with a painted plate of their own. */
const PLATE = /\/(casa_a|casa_b|papelaria|oficina|biblioteca|castelo|arvore|pinheiro|barco)$/;

/** Room prop node: a scene when the prop (or its drawing) has one, otherwise the painted plate or the parts of the sprite. */
export function propNode(p: PropDef, visiblePart: (name: string) => boolean = () => true): THREE.Group {
  const scene = p.model ?? SCENE_FOR_SPRITE[p.sprite], plate = `plates/${p.sprite.split('/').pop()}`;
  let g: THREE.Group;
  if (scene) g = buildScene(scene);
  else if (!p.parts && PLATE.test(p.sprite) && hasAsset(plate) && hasAsset(p.sprite)) {
    g = new THREE.Group();
    const cut = paperSprite(plate), a = asset(p.sprite), b = asset(plate);
    cut.scale.setScalar(Math.min(a.h / b.h, a.w / b.w * 1.16));
    g.add(cut);
  } else {
    g = new THREE.Group();
    (p.parts ?? ['main']).forEach((name, i) => {
      if (name === 'glow') { // lit lanterns: light in the air instead of a drawn disc
        const a = asset(p.sprite), q = part(p.sprite, name), r = Math.max(q.w, q.h) / PPU * 0.75, h = halo('#ffd98a', r, r > 1 ? 0.26 : 0.55);
        h.position.set((q.x + q.w / 2 - a.w / 2) / PPU, (a.h - q.y - q.h / 2) / PPU, 0.05); h.name = name; h.visible = visiblePart(name);
        g.add(h);
        return;
      }
      const spr = paperSprite(variant(p), name, { back: true });
      spr.name = name;
      spr.position.z = i * 0.006; // later parts sit a hair in front: coplanar layers never fight
      spr.visible = visiblePart(name);
      g.add(spr);
    });
  }
  const s = p.s ?? 1;
  g.scale.set(p.flip ? -s : s, s, s);
  g.position.set(p.x, p.y ?? 0, p.z);
  return g;
}

const LIVE = new Set(['flame', 'fire', 'pas', 'pendulo']);
/** The pieces that move by themselves, collected once so the per-frame animation stays cheap. */
export function animatedParts(root: THREE.Object3D): THREE.Object3D[] {
  const out: THREE.Object3D[] = [];
  root.traverse((o) => {
    if (!LIVE.has(o.name) || (o as THREE.Mesh).isMesh) return;
    if ((o as THREE.Light).isLight) o.userData.i = (o as THREE.Light).intensity;
    out.push(o);
  });
  return out;
}
export function animateParts(list: THREE.Object3D[], t: number): void {
  for (const o of list) {
    if (o.name === 'pas') o.rotation.z = -t * 0.5;
    else if (o.name === 'pendulo') o.rotation.z = Math.sin(t * 0.9 + o.id) * 0.018;
    else if ((o as THREE.Light).isLight) (o as THREE.Light).intensity = o.userData.i * (1 + Math.sin(t * 11 + o.id) * 0.07 + Math.sin(t * 23) * 0.04);
    else o.scale.set(1 + Math.sin(t * 17 + o.id) * 0.06, 1 + Math.sin(t * 13 + o.id * 1.7) * 0.1, 1);
  }
}

// ------------------------------------------------------------------ platforms

/** How the platforms of a room are built: their front (a wall, or pieces stacked side by side), what hangs over the edge and their upper side. */
interface Step { front: string; stack?: [number, number]; fringe?: string; top?: string }
const CRATES: Step = { front: 'peca_caixa', stack: [1.3, 0.96], top: 'topo_caixa' };
const STEPS: Record<NonNullable<RoomDef['platformMat']>, Step> = {
  relva: { front: 'face_relva', fringe: 'franja_relva' }, musgo: { front: 'face_relva', fringe: 'franja_musgo' }, raiz: { front: 'face_raiz', fringe: 'franja_musgo' },
  areia: { front: 'face_areia', fringe: 'franja_areia' }, piramide: { front: 'face_piramide' }, praia: { front: 'face_praia', fringe: 'franja_musgo' },
  gelo: { front: 'face_gelo', fringe: 'franja_neve' }, castelo: { front: 'face_castelo', top: 'topo_pedra' }, mina: { front: 'face_mina', top: 'topo_caixa' },
  livros: { front: 'peca_livros', stack: [2.7, 0.92], top: 'topo_livros' }, telhado: { front: 'peca_andar', stack: [1.5, 0.96], fringe: 'franja_telha', top: 'topo_telha' },
};

/** One shared material per picture; the platforms choose their part of it with the UVs. */
const mats = new Map<string, THREE.MeshStandardMaterial>();
function sheet(id: string, cut = false): THREE.MeshStandardMaterial {
  const { tex } = part(id);      // asked for every time: a scene waits for what it asks for
  let m = mats.get(id);
  if (!m) {
    if (id.startsWith('plates/')) tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    m = new THREE.MeshStandardMaterial({ map: tex, roughness: 1, ...(cut ? { alphaTest: 0.45, alphaToCoverage: true } : {}) });
    mats.set(id, m);
  }
  return m;
}
function quad(w: number, h: number, u0: number, u1: number, v0: number, v1: number): THREE.PlaneGeometry {
  const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, u0 + uv.getX(i) * (u1 - u0), v0 + uv.getY(i) * (v1 - v0));
  return g;
}

export function platform(room: RoomDef, pf: { x0: number; x1: number; z0: number; z1: number; h: number }): THREE.Group {
  const st = room.platformMat ? STEPS[room.platformMat] : CRATES, g = new THREE.Group();
  const w = pf.x1 - pf.x0, d = pf.z1 - pf.z0, h = pf.h, cx = (pf.x0 + pf.x1) / 2, cz = (pf.z0 + pf.z1) / 2;
  const add = (geo: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number, turn = 0): THREE.Mesh => {
    const o = new THREE.Mesh(geo, m);
    o.position.set(x, y, z); o.rotation.y = turn; o.castShadow = true; o.receiveShadow = true;
    g.add(o);
    return o;
  };
  const face = sheet(`plates/degrau/${st.front}`);
  // the front and the two sides: whole pieces when they are stacked, otherwise one wall that carries on around the corners
  const side = (len: number, from: number): THREE.PlaneGeometry => st.stack
    ? quad(len, h, 0, Math.max(1, Math.round(len / st.stack[0])), 0, Math.max(1, Math.round(h / st.stack[1])))
    : quad(len, h, from / 8, (from + len) / 8, 1 - h / 3.8, 1);
  add(side(w, pf.x0 + 40), face, cx, h / 2, pf.z1);
  add(side(d, pf.x0 + 40 - d), face, pf.x0, h / 2, cz, -Math.PI / 2);
  add(side(d, pf.x1 + 40), face, pf.x1, h / 2, cz, Math.PI / 2);
  // the upper side: its own picture, or the floor of the room
  let top: THREE.Mesh;
  if (st.top) top = add(quad(w, d, 0, Math.max(1, st.top === 'topo_livros' ? Math.round(w / 2.7) : w / 4.8), 0, Math.max(0.6, d / 2.1)), sheet(`plates/degrau/${st.top}`), cx, h, cz);
  else top = add(quad(w, d, (pf.x0 + 13) / 26, (pf.x1 + 13) / 26, 0.3, 0.3 + d / 10), sheet(room.ground), cx, h, cz);
  top.rotation.x = -Math.PI / 2;
  if (st.fringe) {
    const p = part(`plates/degrau/${st.fringe}`), fh = p.h / 130;       // 130 pixels to a world unit
    const f = (len: number, from: number): THREE.PlaneGeometry => quad(len, fh, from / 8, (from + len) / 8, 0, 1);
    const m = sheet(`plates/degrau/${st.fringe}`, true), y = h + 0.05 - fh / 2;
    for (const o of [add(f(w + 0.08, pf.x0 + 40), m, cx, y, pf.z1 + 0.05), add(f(d, pf.x0 + 38), m, pf.x0 - 0.04, y, cz, -Math.PI / 2), add(f(d, pf.x1 + 40), m, pf.x1 + 0.04, y, cz, Math.PI / 2)]) o.castShadow = false;
  }
  const foot = contact(w + 0.9, 1.1); foot.position.set(cx, 0.02, pf.z1 + 0.04); g.add(foot);
  return g;
}
