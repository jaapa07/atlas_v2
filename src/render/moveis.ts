/** Builds the scenes of src/data/cenas.ts out of painted pieces, with their fire and their lamps. */
import * as THREE from 'three';
import { CENAS, type Piece } from '../data/cenas';
import { asset, paperSprite, part, PPU } from './paper';
import { halo } from './luz';

const flames = new Map<string, THREE.MeshBasicMaterial>();
/** Fire shines by itself: drawn as painted, whatever the lamps do. */
function flameMat(id: string): THREE.MeshBasicMaterial {
  let m = flames.get(id);
  if (!m) { m = new THREE.MeshBasicMaterial({ map: part(id).tex, alphaTest: 0.4, toneMapped: false, fog: false }); flames.set(id, m); }
  return m;
}

function pieceNode(p: Piece): THREE.Object3D {
  const id = `movel/${p.id}`, a = asset(id);
  const live = p.name === 'fire' || p.name === 'flame';
  const g = paperSprite(id, 'main', { back: false, shadow: !live && p.how !== 'lie', receive: p.how === 'lie', anchor: p.how === 'lie' || p.how === 'mid' ? [a.w / 2, a.h / 2] : p.how === 'hang' ? [a.w / 2, 0] : undefined });
  if (live || p.glow) g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.material = flameMat(id); });
  const s = p.s ?? 1;
  g.scale.set(p.flip ? -s : s, s, s);
  g.position.set(p.x, p.how === 'hang' ? p.y + a.h / PPU * s : p.y, p.z);
  if (p.how === 'lie') g.rotation.x = -Math.PI / 2;
  g.name = p.how === 'lie' ? 'tapete' : 'peca';
  if (!p.name) return g;
  // live pieces are scaled or turned every frame, so their own size and side go in a holder
  const h = new THREE.Group();
  h.position.copy(g.position); g.position.set(0, 0, 0);
  h.add(g); h.name = p.name;
  return h;
}

export function buildScene(id: string): THREE.Group {
  const c = CENAS[id], g = new THREE.Group();
  if (!c) throw new Error(`cena ausente: ${id}`);
  for (const p of c.p) g.add(pieceNode(p));
  for (const l of c.l ?? []) {
    const n = new THREE.PointLight(l.c, l.i, l.d, 1.6);
    n.position.set(l.x, l.y, l.z); n.name = l.name ?? 'luz';
    g.add(n);
    if (l.halo) { const [x, y, z, r] = l.halo, h = halo(l.c, r, 0.26); h.position.set(x, y, z); h.name = l.name ?? 'halo'; g.add(h); }
  }
  g.name = id;
  g.userData.scene = id;
  return g;
}
