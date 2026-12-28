/**
 * The open Atlas: the binding, its pages with the ground of a region glued on them, the pop-ups along the back edge and,
 * all around, the same painted place the rooms are set in. Battles are staged on it; the title shows it closed.
 */
import * as THREE from 'three';
import { asset, hasAsset, loaded, paperSprite, part, PPU } from './paper';
import { Vista } from './vista';
import { moodFor, type Mood } from './view';
import { ROOMS, type RoomDef } from '../data/rooms';

/** Size of the open pages, in world units; the board of the binding shows a little around them. */
export const PAGES = { w: 15, h: 9.375 };
const BLOCK = 0.24, BOARD = 0.07, TOP = 0.04;   // half of the pages, one board, how high the paper lies
export const LAND = TOP - BLOCK - BOARD;         // the ground the book rests on

/** The room whose surroundings dress a stage, when the fight does not start in one of them. */
const SET: Record<string, string> = {
  vila: 'largo', porao: 'porao_2', bosque: 'clareira', raiz: 'raiz_1', deserto: 'dunas', piramide: 'piramide_1', cidade: 'praca_ceu', torre: 'torre_1', teatro: 'palco', coxias: 'coxias_1',
  arquipelago: 'praia', gruta: 'gruta_1', ferrovia: 'patio', vagao: 'vagao_1', espelhos: 'trilha_gelo', salao: 'salao_1', arquivo: 'saguao_arquivo', estantes: 'estantes_1',
};
/** What pops up behind the fighters: piece, x, z, height. */
type Pop = readonly [string, number, number, number];
const S = 'scenery/';
const POPS: Record<string, readonly Pop[]> = {
  vila: [['plates/arvore', -6.1, -3.5, 3.1], [S + 'vila/arbusto', -4.3, -3.9, 0.8], [S + 'vila/poste', 4.2, -3.9, 2.2], [S + 'vila/arvore_b', 6.2, -3.5, 3.0], [S + 'vila/barril', 5.0, -3.6, 0.9]],
  bosque: [[S + 'bosque/arvore_musgo', -6.2, -3.5, 3.6], [S + 'bosque/samambaia', -4.6, -3.7, 0.95], [S + 'bosque/toco', 4.3, -3.7, 0.9], [S + 'bosque/arvore_musgo_c', 6.3, -3.5, 3.4], [S + 'bosque/pedra_musgo', 5.2, -3.3, 0.7]],
  raiz: [[S + 'bosque/raiz', -5.8, -3.6, 2.4], [S + 'bosque/samambaia', -3.9, -3.8, 0.8], [S + 'bosque/pedra_musgo', 4.4, -3.7, 0.8], [S + 'bosque/raiz', 6.0, -3.6, 2.7]],
  deserto: [[S + 'deserto/palmeira', -6.1, -3.5, 3.3], [S + 'deserto/duna', -4.2, -4.0, 0.8], [S + 'deserto/coluna', 4.8, -3.8, 2.2], [S + 'deserto/coluna', 6.3, -3.5, 2.9]],
  piramide: [[S + 'deserto/coluna', -6.2, -3.5, 3.0], [S + 'deserto/coluna', -5.0, -3.9, 2.3], [S + 'deserto/relogio_sol', 4.6, -3.7, 1.3], [S + 'deserto/coluna', 6.2, -3.5, 3.0]],
  cidade: [[S + 'cidade/torre_vento', -6.2, -3.6, 3.7], [S + 'cidade/nuvem_prop', -4.4, -3.9, 0.8], [S + 'cidade/pipa', 4.6, -3.8, 2.0], [S + 'cidade/casa_pipa', 6.2, -3.6, 3.1]],
  teatro: [[S + 'teatro/refletor', -6.0, -3.5, 2.8], [S + 'teatro/caixa_ponto', -4.2, -3.9, 0.9], [S + 'teatro/lua_cenario', 5.9, -3.6, 3.0]],
  coxias: [[S + 'teatro/arara', -5.7, -3.6, 2.4], [S + 'teatro/espelho', 4.6, -3.9, 2.1], [S + 'teatro/refletor', 6.3, -3.5, 2.7]],
  arquipelago: [[S + 'arquipelago/coral_prop', -6.1, -3.5, 1.9], [S + 'arquipelago/coral_prop_b', -4.8, -3.9, 1.2], [S + 'arquipelago/poste_cais', 4.4, -3.8, 1.9], [S + 'arquipelago/palafita', 6.1, -3.6, 2.9]],
  gruta: [[S + 'arquipelago/rocha_tinta', -6.0, -3.5, 1.5], [S + 'arquipelago/coral_prop', -4.6, -3.9, 1.4], [S + 'arquipelago/coral_prop_b', 4.7, -3.8, 1.5], [S + 'arquipelago/rocha_tinta', 6.1, -3.5, 1.7]],
  ferrovia: [[S + 'ferrovia/relogio_estacao', -6.2, -3.5, 3.2], [S + 'ferrovia/mala', -5.0, -3.8, 0.9], [S + 'ferrovia/banco_estacao', 4.2, -3.9, 1.1], [S + 'ferrovia/cristal', 6.2, -3.5, 2.0]],
  vagao: [[S + 'ferrovia/mala', -6.0, -3.5, 1.4], [S + 'ferrovia/mala', -4.7, -3.9, 0.9], [S + 'ferrovia/banco_estacao', 5.4, -3.7, 1.4]],
  espelhos: [[S + 'espelhos/pinheiro_gelo', -6.2, -3.5, 3.2], [S + 'espelhos/pinheiro_gelo_b', -4.9, -4.0, 2.1], [S + 'espelhos/prisma_pedestal', 4.2, -3.9, 1.6], [S + 'espelhos/casa_iglu', 5.9, -3.6, 1.9]],
  salao: [[S + 'espelhos/prisma_pedestal', -6.0, -3.5, 2.3], [S + 'espelhos/prisma_pedestal', -4.6, -4.0, 1.6], [S + 'espelhos/pinheiro_gelo_b', 4.8, -3.9, 1.9], [S + 'espelhos/prisma_pedestal', 6.1, -3.5, 2.3]],
  arquivo: [[S + 'arquivo/estante', -6.0, -3.6, 3.2], [S + 'arquivo/pilha_livros', -4.3, -3.8, 1.1], [S + 'arquivo/pilha_livros', 4.5, -3.8, 1.3], [S + 'arquivo/estante', 6.0, -3.6, 3.2]],
  estantes: [[S + 'arquivo/pilha_livros', -6.0, -3.5, 1.8], [S + 'arquivo/pilha_livros', -4.6, -3.9, 1.1], [S + 'arquivo/mesa_costura', 5.6, -3.6, 1.8]],
  porao: [[S + 'porao/estante', -5.9, -3.6, 2.8], [S + 'porao/vela', -4.4, -3.6, 1.1], [S + 'porao/livros', 4.4, -3.8, 1.0], [S + 'porao/arquivo', 5.9, -3.6, 2.2], [S + 'porao/vela', 5.0, -3.2, 1.1]],
};
POPS.torre = POPS.cidade;

const spreadOf = (stage: string): string => `plates/palco/${hasAsset(`plates/palco/${stage}`) ? stage : stage === 'torre' ? 'cidade' : 'vila'}`;

/** The place a stage stands in: `here` when the fight starts in a room of that kind. */
function stageRoom(stage: string, here?: string): RoomDef {
  const own = here ? ROOMS[here] : undefined;
  const r = own && own.stage === stage && !/castelo\/fundo/.test(own.backdrop.id) ? own : ROOMS[SET[stage] ?? SET.vila];
  return { ...r, cam: [0, 0], walk: [{ x0: -6.9, x1: 6.9, z0: -4.1, z1: 4.6 }], exits: [], props: [], objects: [], platforms: undefined };
}

/** The lines of a block of pages, seen from the side. */
let edge: THREE.Texture | null = null;
function pageEdge(): THREE.Texture {
  if (edge) return edge;
  const n = 64, d = new Uint8Array(n * 4 * 4);
  for (let y = 0; y < n; y++) for (let x = 0; x < 4; x++) {
    const k = 0.8 + 0.2 * Math.abs(Math.sin(y * 1.93 + Math.sin(y * 0.7) * 2)) - (y % 7 ? 0 : 0.12), i = (y * 4 + x) * 4;
    d[i] = 240 * k; d[i + 1] = 224 * k; d[i + 2] = 190 * k; d[i + 3] = 255;
  }
  edge = new THREE.DataTexture(d, 4, n);
  edge.colorSpace = THREE.SRGBColorSpace; edge.magFilter = THREE.LinearFilter; edge.needsUpdate = true;
  return edge;
}

/** A plane lying on the floor that shows the part [u0, u1] of a picture. */
function sheet(id: string, w: number, h: number, u0: number, u1: number): THREE.Mesh<THREE.PlaneGeometry, THREE.MeshStandardMaterial> {
  const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setX(i, u0 + uv.getX(i) * (u1 - u0));
  g.rotateX(-Math.PI / 2);
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: part(id).tex, roughness: 0.94, alphaTest: 0.4 }));
  m.receiveShadow = true;
  return m;
}

export class Livro {
  readonly group = new THREE.Group();
  readonly mood: Mood;
  readonly dark: boolean;
  /** Everything that folds up from the pages. */
  readonly pops: THREE.Object3D[] = [];
  /** The front board and the pages of the right side turn around the spine: 0 = open, 1 = closed over the left side. */
  private board = new THREE.Group();
  private leaves = new THREE.Group();
  private vista: Vista | null = null;
  private tops: THREE.Mesh<THREE.PlaneGeometry, THREE.MeshStandardMaterial>[] = [];
  private eye = new THREE.Vector3();

  /** `near` < 1 brings the pop-ups towards the middle, for upright screens. */
  constructor(stage: string, o: { here?: string; aspect?: number; lite?: boolean; around?: boolean; near?: number } = {}) {
    const { w, h } = PAGES, bw = w + 0.7, bh = h + 0.62;
    const room = stageRoom(stage, o.here);
    this.dark = !!room.dark;
    this.mood = moodFor(room.region, this.dark);
    if (o.around ?? true) {
      this.vista = new Vista(room, o.aspect ?? 16 / 9, !!o.lite);
      this.vista.group.position.y = LAND + 0.07;
      this.group.add(this.vista.group);
    }
    const side = new THREE.MeshStandardMaterial({ map: pageEdge(), roughness: 1 }), leather = new THREE.MeshStandardMaterial({ color: '#6d1620', roughness: 0.8 });
    for (const s of [-1, 1]) {
      const bd = s < 0 ? this.group : this.board, pg = s < 0 ? this.group : this.leaves, y = s < 0 ? 0 : -TOP;   // the right side hangs from the spine
      const base = new THREE.Mesh(new THREE.BoxGeometry(bw / 2, BOARD, bh), leather);
      base.position.set(s * bw / 4, LAND + BOARD / 2 + y, 0); base.castShadow = base.receiveShadow = true;
      const inside = sheet('plates/palco/capa', bw / 2, bh, s < 0 ? 0 : 0.5, s < 0 ? 0.5 : 1);
      inside.position.set(s * bw / 4, LAND + BOARD + 0.004 + y, 0);
      bd.add(base, inside);
      const block = new THREE.Mesh(new THREE.BoxGeometry(w / 2 - 0.24, BLOCK - 0.012, h - 0.36), side);
      block.position.set(s * (w / 4 - 0.12), TOP - BLOCK / 2 - 0.008 + y, 0); block.receiveShadow = true;
      const top = sheet(spreadOf(stage), w / 2, h, s < 0 ? 0 : 0.5, s < 0 ? 0.5 : 1);
      top.position.set(s * w / 4, TOP + y, 0);
      pg.add(block, top);
      this.tops.push(top);
    }
    // the first leaf, on the underside of the pages that turn
    const leaf = sheet('plates/palco/folha', w / 2 - 0.16, h - 0.24, 0.5, 0);
    leaf.rotation.z = Math.PI; leaf.position.set(w / 4 - 0.1, -BLOCK - 0.012, 0);
    this.leaves.add(leaf);
    // the front of the binding, on the outer face of the board that turns
    const front = sheet('plates/palco/frente', bw / 2, bh, 0.5, 0);
    front.rotation.z = Math.PI;
    front.position.set(bw / 4, LAND - 0.004 - TOP, 0);
    this.board.add(front);
    this.board.position.y = this.leaves.position.y = TOP;
    this.group.add(this.board, this.leaves);
    for (const [pid, x, z, ph] of POPS[stage] ?? POPS.vila) {
      const a = asset(pid), g = new THREE.Group();
      const names = a.parts.main ? ['main'] : Object.keys(a.parts).filter((n) => !/stuck|glow|off|open|torn/.test(n));
      names.forEach((n, i) => { const p = paperSprite(pid, n); p.position.z = i * 0.006; g.add(p); });
      g.scale.setScalar(ph / (a.h / PPU));
      if (x > 0) g.scale.x *= -1;
      g.position.set(x * (o.near ?? 1), TOP, z);
      this.pops.push(g); this.group.add(g);
    }
  }

  /** Opens on the pages of another stage. */
  async show(stage: string): Promise<void> {
    const map = await loaded(spreadOf(stage));
    for (const m of this.tops) m.material.map = map;
  }

  /** 0 = open, 1 = closed, for the front board and for the pages. */
  fold(board: number, leaves: number): void {
    this.board.rotation.z = Math.PI * board;
    this.leaves.rotation.z = Math.PI * leaves;
    this.leaves.position.y = TOP + 0.004 * leaves;
    this.board.position.y = TOP + 0.008 * board;
  }

  /** The painted view keeps its place while the camera looks down on the book. */
  update(dt: number, cam: THREE.Vector3, hero: THREE.Vector3): void { this.vista?.update(dt, this.eye.set(cam.x, 0, cam.z), hero, Number.NaN); }

  dispose(): void {
    this.vista?.dispose();
    this.group.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && !this.pops.some((p) => { let q: THREE.Object3D | null = m; while (q) { if (q === p) return true; q = q.parent; } return false; })) { m.geometry.dispose(); for (const k of [m.material].flat()) k.dispose(); } });
    this.group.removeFromParent();
  }
}

/** The pictures a stage needs, to be fetched before the book opens. */
export function stageFiles(stage: string, here?: string): { ids: string[]; room: RoomDef } {
  return { ids: [spreadOf(stage), 'plates/palco/capa', 'plates/palco/frente', 'plates/palco/folha', ...(POPS[stage] ?? POPS.vila).map((p) => p[0])], room: stageRoom(stage, here) };
}

/** Half of the stage under ink: the painted sheet and rows of small waves around whoever stands in it. */
export function inkSea(): THREE.Group {
  const g = new THREE.Group(), q = part('plates/palco/mare');
  const m = new THREE.Mesh(new THREE.PlaneGeometry(7.4, 8.9).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: q.tex, transparent: true, alphaTest: 0.05, roughness: 0.7 }));
  m.receiveShadow = true; g.add(m);
  for (const [x, z, k] of [[0.2, -2.9, 0.8], [-0.4, -1.1, 0.92], [0.3, 1.9, 1.05], [-0.2, 3.3, 1]]) {
    const s = paperSprite('plates/palco/fila', 'main', { back: false, shadow: false });
    s.scale.setScalar(1.25 * k); s.position.set(x, 0.01, z);
    s.userData.x = x; g.add(s);
  }
  return g;
}
