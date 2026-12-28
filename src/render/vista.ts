/**
 * Everything that surrounds a walkable floor: the painted view far away, the land that carries on past the
 * edge of the diorama, the bank of foliage (or dunes, snow, clouds, surf) that joins the two, whatever drifts
 * across the sky and the cut-outs that frame the corners of the stage. Indoors it is a painted wall instead.
 *
 * Each layer follows the camera by a different amount, so walking gives real depth. The paintings already
 * carry their own light, so they are drawn as they are: no lamps, no fog, no tone mapping.
 */
import * as THREE from 'three';
import { softSpot } from './luz';
import { hasAsset, paperSprite, part, asset, PPU } from './paper';
import type { Rect, RoomDef } from '../data/rooms';

/** Where the camera stands and looks, relative to the point it follows (see World.camTarget). */
export const CAM = { fov: 34, y: 6.5, z: 13.8, lookY: 1.4, lookZ: -1.2 };
const TAN = Math.tan(THREE.MathUtils.degToRad(CAM.fov / 2));
const FAR = -9;          // the painted view stands here
const BACK = -5;         // the floors end here
const PX = 92;           // pixels of a strip per world unit
/** Floors that do not look like the land around them. */
const PAVED = /chao_(praca|rua|largo|estacao|cidade)$/;

type Drift = { id: string; n: number; w: [number, number]; y: [number, number]; z?: number; speed: number; bob?: number; near?: boolean };
interface Look {
  paint: number;                 // which painting (plates/hd/sceneN)
  base: number;                  // how far down the painting its horizon with the land is (0 = top, 1 = bottom)
  zoom?: number;                 // 1 = the painting is as wide as the view
  whole?: boolean;               // the left end of the painting stays out of sight (its mirrored seam would show)
  terrain?: string; ty?: number; // the land around the floor and how high it lies
  bank?: string; by?: number; bz?: number; second?: number; // the strip behind the floor, its height, its depth and the scale of a second one farther back
  sea?: boolean;                 // rows of surf that roll sideways
  drift?: Drift[];
  front?: string[];              // corner pieces
  grow?: [string, number, number][]; // plants and rocks standing on the floor behind the path: piece, height, how deep it is sunk
  every?: number;                // about how far apart they stand
  thick?: number;                // thickness of the floor's edge (islands and piers show theirs)
}

const CLOUDS: Drift[] = [
  { id: 'nuvem_a', n: 1, w: [4.6, 5.4], y: [4.1, 5.1], speed: 0.16 },
  { id: 'nuvem_h', n: 1, w: [4.2, 5.2], y: [4.6, 5.4], speed: 0.11 },
];
const BUSHES: [string, number, number][] = [['moita_1', 0.95, 0.05], ['moita_2', 1, 0.05], ['moita_3', 1.2, 0.05]];
const FROST: [string, number, number][] = [['cristais_1', 1.35, 0.1], ['neve_1', 0.95, 0.1], ['cristais_2', 1.25, 0.1], ['neve_1', 0.7, 0.05]];
const REGION: Record<string, Look> = {
  vila: { paint: 0, base: 0.545, zoom: 0.8, terrain: 'terra_vila', bank: 'banco_vila', by: -0.95, drift: CLOUDS, front: ['frente_vila', 'flor_1'] },
  bosque: { paint: 1, base: 0.7, zoom: 0.86, terrain: 'terra_vila', bank: 'banco_bosque', by: -0.62, second: 1.25, front: ['frente_bosque'], grow: BUSHES, every: 4.6 },
  deserto: { paint: 2, base: 0.6, zoom: 0.98, terrain: 'terra_deserto', bank: 'banco_deserto', by: -0.72, drift: [{ id: 'nuvem_g', n: 2, w: [4.4, 6], y: [4.4, 5.4], speed: 0.1 }], grow: [['ruina_1', 1.9, 0.5], ['ruina_2', 1.6, 0.5]], every: 11 },
  cidade: {
    paint: 3, base: 0.6, zoom: 0.92, terrain: 'terra_nuvens', ty: -1.9, bank: 'banco_cidade', by: -2.2, second: 1.2, bz: -6, thick: 0.4,
    drift: [{ id: 'balao_1', n: 1, w: [1.7, 1.7], y: [3.6, 4.4], speed: 0.1, bob: 0.22 }, { id: 'balao_3', n: 1, w: [0.9, 0.9], y: [4.4, 5.2], speed: 0.07, bob: 0.16 }, { id: 'pipa_c', n: 2, w: [0.8, 1], y: [3.4, 4.9], speed: 0.24, bob: 0.3 }, ...CLOUDS],
  },
  arquipelago: { paint: 5, base: 0.6, zoom: 0.96, terrain: 'terra_mar', sea: true, thick: 0.34, drift: [{ id: 'veleiro_1', n: 1, w: [1.3, 1.3], y: [0.42, 0.42], speed: 0.16, bob: 0.05 }, { id: 'veleiro_2', n: 1, w: [1, 1], y: [0.5, 0.5], speed: -0.12, bob: 0.05 }, ...CLOUDS], front: ['frente_vila'], grow: [['flor_1', 1.05, 0.05]], every: 9 },
  ferrovia: { paint: 6, base: 0.62, zoom: 0.82, terrain: 'terra_neve', bank: 'banco_neve', by: -0.75, drift: [{ id: 'nuvem_h', n: 2, w: [4, 5.4], y: [4.6, 5.4], speed: 0.2 }], front: ['frente_neve'], grow: FROST, every: 7 },
  espelhos: { paint: 7, base: 0.6, zoom: 0.8, whole: true, terrain: 'terra_neve', bank: 'banco_neve', by: -0.75, drift: [{ id: 'nuvem_h', n: 1, w: [4, 5.2], y: [4.4, 5.2], speed: 0.09 }], front: ['frente_neve'], grow: FROST, every: 6 },
};
/** The mountains: snow far away, forest where one walks. */
const SERRA: Partial<Look> & { region: string } = { region: 'espelhos', terrain: 'terra_vila', bank: 'banco_bosque', by: -0.62, front: ['frente_bosque'], grow: BUSHES, every: 5 };
/** Rooms that look at another place than the rest of their region, or from another spot. */
const ROOM: Record<string, Partial<Look> & { region?: string; pan?: number }> = {
  cais: { terrain: 'terra_mar', bank: undefined, sea: true, base: 0.62, pan: -0.16, thick: 0.34, drift: [{ id: 'veleiro_1', n: 2, w: [1.5, 1.9], y: [0.45, 0.45], speed: 0.14, bob: 0.05 }, { id: 'veleiro_2', n: 1, w: [1.1, 1.1], y: [0.5, 0.5], speed: -0.1, bob: 0.05 }, ...CLOUDS], front: [] },
  serra_1: SERRA, serra_2: SERRA, serra_3: SERRA,
};
/** Closed rooms: the wall behind the floor, what shows through its openings, or a painting that is the room itself. */
interface Inside { wall?: string; paint?: number; base?: number; zoom?: number; pan?: number; ride?: number; tint?: string; water?: boolean; house?: boolean; at?: number }
/** Houses: one long painting folded into the back wall and the two sides. The halls of the castle: a painting centred on the room. */
const HOUSE: Record<string, string> = {
  casa_biscoita: 'biscoita', casa_gaspar: 'gaspar', atelie_rabiola: 'rabiola', prefeitura_fole: 'fole', casa_bri: 'bri', x0_moinho: 'moinho', x1_casa: 'cogumelo',
  x2_relojoaria: 'relojoaria', x4_ensaio: 'ensaio', x5_farol_casa: 'farol', x5_palafita: 'palafita', x6_vagao_correio: 'correio', x7_casa_iglu: 'iglu', x7_lapidacao: 'lapidacao', x8_restauro: 'restauro',
};
const HALL: Record<string, Inside> = { castelo_salao: { wall: 'castelo_salao', at: -4.1 }, castelo_torre: { wall: 'castelo_torre', at: -4.1 } };
const INSIDE: Record<string, (id: string) => Inside | null> = {
  'porao/parede': (id) => ({ wall: /azul/.test(id) ? 'azul' : /ouro/.test(id) ? 'ouro' : 'porao' }),
  'bosque/parede_raiz': () => ({ wall: 'raiz' }),
  'arquipelago/parede_gruta': () => ({ wall: 'gruta', paint: 5, base: 0.6, zoom: 0.9, water: true }),
  'deserto/parede_piramide': () => ({ wall: 'piramide' }),
  'espelhos/parede_salao': (id) => id === 'caverna' ? { wall: 'caverna', paint: 7, base: 0.62, zoom: 0.8 } : { wall: 'espelhos' },
  'ferrovia/fundo_estacao': () => ({ wall: 'estacao', paint: 6, base: 0.62, zoom: 0.8 }),
  'ferrovia/fundo_tunel': () => ({ wall: 'tunel' }),
  'ferrovia/fundo_vagao': () => ({ wall: 'vagao', paint: 6, base: 0.44, zoom: 0.9, ride: 1.5 }),
  'teatro/fundo_teatro': (id) => /palco|plateia|urdimento|giratorio/.test(id) ? { paint: 4, base: 0.8, zoom: 1.02, pan: 0 } : { wall: 'bastidores' },
  'arquivo/fundo_arquivo': (id) => /trono|saguao|torre|portal|cela/.test(id) ? { paint: 8, base: 0.8, zoom: 1.06 } : { wall: 'estantes' },
};
const insideOf = (room: RoomDef): Inside | null => HOUSE[room.id] ? { wall: `casa_${HOUSE[room.id]}`, house: true } : HALL[room.id] ?? INSIDE[room.backdrop.id.replace('scenery/', '')]?.(room.id) ?? null;
const WALL = 105;        // pixels of a wall per world unit
const SIDE = 990;        // pixels of a house's painting that are its side wall (the rest is the back one)
const HOUSE_BACK = -3.3; // where the back wall of a house stands

const lookOf = (room: RoomDef): (Partial<Look> & Pick<Look, 'paint' | 'base'> & { pan?: number }) | null => {
  const over = ROOM[room.id] ?? {}, look = REGION[over.region ?? room.region];
  return look && /ceu/.test(room.backdrop.id) ? { ...look, ...over } : null;
};
/** How thick the sheet of a room's floor is: a single sheet over the land, a real slab over water or clouds. */
export const floorThickness = (room: RoomDef): number => { const look = lookOf(room); return look ? look.thick ?? 0.004 : insideOf(room)?.water ? 0.34 : 0.004; };

/** The painted side of such a slab. */
export const floorEdge = (room: RoomDef): string | undefined => {
  if (floorThickness(room) < 0.1) return undefined;
  const g = room.ground.split('/').pop() ?? '';
  return `plates/degrau/${/chao_(cais|porto)$/.test(g) ? 'laje_cais' : /chao_(tres|gruta)$/.test(g) ? 'laje_pedra' : room.region === 'cidade' ? 'laje_cidade' : 'laje_praia'}`;
};

function rng(seed: string): () => number {
  let h = 2166136261;
  for (const c of seed) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296; };
}

const paint = (map: THREE.Texture, o: THREE.MeshBasicMaterialParameters = {}): THREE.MeshBasicMaterial => new THREE.MeshBasicMaterial({ map, toneMapped: false, fog: false, ...o });

/** A plane whose texture repeats `w / tile` times across. */
function strip(w: number, h: number, tile: number, offset = 0): THREE.PlaneGeometry {
  const g = new THREE.PlaneGeometry(w, h), uv = g.attributes.uv as THREE.BufferAttribute;
  for (let i = 0; i < uv.count; i++) uv.setX(i, uv.getX(i) * w / tile + offset);
  return g;
}

interface Layer { m: THREE.Mesh; x: number; y: number; fx: number; fy: number; speed?: number; bob?: number; ph: number; span?: number; roll?: number }

export class Vista {
  readonly group = new THREE.Group();
  private layers: Layer[] = [];
  private shade = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 0.86), new THREE.MeshBasicMaterial({ color: 0x2a1630, alphaMap: softSpot(), transparent: true, opacity: 0.5, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }));
  private time = 0;
  private own: THREE.Texture[] = [];

  constructor(private room: RoomDef, private aspect: number, private lite: boolean) {
    this.group.name = 'vista';
    this.shade.rotation.x = -Math.PI / 2; this.shade.visible = false;
    this.group.add(this.shade);
    const look = lookOf(room);
    this.chasms();
    if (look) { this.outdoors(look, look.pan); if (look.grow) this.plants(look.grow, look.every ?? 6); }
    else this.indoors(insideOf(room));
  }

  private add(m: THREE.Mesh, x: number, y: number, z: number, fx: number, fy: number, more: Partial<Layer> = {}): Layer {
    m.position.set(x, y, z);
    const l: Layer = { m, x, y, fx, fy, ph: 0, ...more };
    this.layers.push(l); this.group.add(m);
    return l;
  }

  /** The painting: about one of its pixels per pixel of a Full HD screen, mirrored where the view goes past its sides. */
  private view(n: number, base: number, zoom: number, pan: number, ride = 0, tint = '#ffffff', whole = false): void {
    const r = rng(this.room.id), [c0, c1] = this.room.cam, wide = Math.max(1, this.aspect / (16 / 9));
    const p = part(`plates/hd/scene${n}`), full = 2 * (CAM.z - FAR) * TAN * (16 / 9);
    p.tex.wrapS = THREE.MirroredRepeatWrapping;
    const w = full * zoom * (1 + r() * 0.1) * Math.sqrt(wide), h = w * p.h / p.w, span = ride ? 2 * w : 0;
    const W = full * wide + (c1 - c0 + 4.8) * 0.2 + 3 + span;
    if (whole) pan = (full * wide / 2 + (c1 - c0) * 0.1 + 0.2) / w - 0.5 + r() * 0.06;
    const far = new THREE.Mesh(strip(W, h, w, 0.5 - W / w / 2 + pan), paint(p.tex, { color: tint }));
    far.renderOrder = -10;
    this.add(far, 0, -0.35 + h * (base - 0.5), FAR, 0.8, 0.6, ride ? { roll: -ride, span } : {});
  }

  private indoors(look: Inside | null): void {
    const room = this.room, tall = room.platforms?.length ? 1.3 : 1;
    // the floor carries on past its edges and fades into the dark (in the sea caves there is water around it instead)
    const own = !look?.water, id = own ? room.ground : 'plates/kit/terra_mar', q = part(id), a = asset(id);
    q.tex.wrapS = q.tex.wrapT = THREE.MirroredRepeatWrapping;
    const tw = own ? a.w / PPU : a.w / 77, th = own ? a.h / PPU : a.h / 77, g = new THREE.PlaneGeometry(78, 15, 39, 15), uv = g.attributes.uv as THREE.BufferAttribute;
    const at = g.attributes.position as THREE.BufferAttribute, shade = new Float32Array(at.count * 3);
    for (let i = 0; i < uv.count; i++) {
      uv.setXY(i, 0.5 + (uv.getX(i) - 0.5) * 78 / tw, 1 - (1 - uv.getY(i)) * 15 / th);
      const past = Math.max(Math.abs(at.getX(i)) - 13, BACK + 7.5 - at.getY(i) - 5, 0);
      shade.fill(own ? Math.max(0.42, 1 - past * 0.24) : 1, i * 3, i * 3 + 3);
    }
    g.setAttribute('color', new THREE.BufferAttribute(shade, 3));
    const land = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map: q.tex, color: own ? '#ffffff' : '#8fb4be', vertexColors: true }));
    land.rotation.x = -Math.PI / 2; land.receiveShadow = true;
    this.add(land, 0, own ? -0.006 : -0.34, BACK + 7.5, 0, 0);
    if (!look) return;
    if (look.paint !== undefined) this.view(look.paint, look.base ?? 0.6, look.zoom ?? 1, look.pan ?? (rng(room.id)() - 0.5) * 0.3, look.ride, look.tint);
    if (look.wall) {
      const p = part(`plates/parede/${look.wall}`), k = look.house || look.at !== undefined ? 1 : tall, w = p.w / WALL * k, h = p.h / WALL * k;
      p.tex.wrapS = THREE.MirroredRepeatWrapping;
      // the wall has its own painted lamps; the candles of the room still warm it
      const wall = (geo: THREE.PlaneGeometry, x: number, y: number, z: number, turn = 0, dim = 1): void => {
        const m = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ map: p.tex, color: new THREE.Color('#8f8a86').multiplyScalar(dim), emissive: '#ffffff', emissiveMap: p.tex, emissiveIntensity: 0.62 * dim, transparent: look.paint !== undefined, fog: false }));
        m.renderOrder = -9; m.rotation.y = turn; m.receiveShadow = !!look.house || look.at !== undefined;
        this.add(m, x, y, z, 0, 0);
      };
      const y = h / 2 - 0.04;
      if (look.house) {
        const back = (p.w - SIDE) / WALL, side = SIDE / WALL, f = SIDE / p.w;
        const cut = (len: number, u0: number, u1: number): THREE.PlaneGeometry => { const g = new THREE.PlaneGeometry(len, h), uv = g.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setX(i, u0 + uv.getX(i) * (u1 - u0)); return g; };
        wall(cut(back, f, 1), 0, y, HOUSE_BACK);
        wall(cut(side, 0, f), -back / 2, y, HOUSE_BACK + side / 2, Math.PI / 2, 0.86);
        wall(cut(side, f, 0), back / 2, y, HOUSE_BACK + side / 2, -Math.PI / 2, 0.86);
      } else if (look.at !== undefined) wall(strip(48, h, w, 0.5 - 48 / w / 2), 0, y, look.at);
      else wall(strip(60, h, w, 0.5 - 60 / w / 2 + (rng(room.id)() < 0.5 ? 0 : 1)), 0, h / 2 - (look.water ? 0.42 : 0.09), BACK - 0.03);
    }
  }

  /** Where the floor of a room is split in two and there is no water or sky below: a deep cut, paper under paper. */
  private chasms(): void {
    const look = lookOf(this.room);
    if (look?.thick || insideOf(this.room)?.water || !/vao|fenda/.test(this.room.ground)) return;
    for (const o of this.room.objects) {
      if (o.kind !== 'gap') continue;
      const p = part(`plates/degrau/${look ? 'fenda_gelo' : 'fenda_papel'}`), z0 = look ? -8.4 : -5, z1 = 6.4, d = z1 - z0, g = new THREE.PlaneGeometry(6, d), uv = g.attributes.uv as THREE.BufferAttribute;
      for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i) * d / 12);
      p.tex.wrapT = THREE.MirroredRepeatWrapping;
      const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map: p.tex, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }));
      m.rotation.x = -Math.PI / 2; m.receiveShadow = true; m.renderOrder = -4;
      this.add(m, (o.x0 + o.x1) / 2, -0.0015, (z0 + z1) / 2, 0, 0);
    }
  }

  /** The floor of a meadow (or snow, or sand) does not stop at its edge: its picture goes on, mirrored, and melts into the land around. */
  private skirt(): void {
    const id = this.room.ground, q = part(id), side = 6, back = 4, front = /chao_(aldeia|eira)$/.test(id) ? 1 : 4, W = 26 + side * 2, D = 18;
    q.tex.wrapS = q.tex.wrapT = THREE.MirroredRepeatWrapping;
    const g = new THREE.PlaneGeometry(W, D, W, D), at = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute, tone = new Float32Array(at.count * 4).fill(1);
    for (let i = 0; i < at.count; i++) {
      const x = at.getX(i), z = -at.getY(i), px = Math.max(Math.abs(x) - 13, 0) / side, pz = z > 5 ? (z - 5) / front : Math.max(-5 - z, 0) / back, k = Math.min(1, Math.hypot(px, pz));
      const y = (z + 5) * PPU; // behind the floor the picture starts a little inside its outline, which is not painted beyond
      uv.setXY(i, ((x + 13) * PPU - q.x) / q.w, 1 - ((y > 0 ? y : 48 - y) - q.y) / q.h);
      tone[i * 4 + 3] = 1 - k * k * (3 - 2 * k);
    }
    g.setAttribute('color', new THREE.BufferAttribute(tone, 4));
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: q.tex, roughness: 0.95, vertexColors: true, transparent: true, depthWrite: false }));
    m.rotation.x = -Math.PI / 2; m.receiveShadow = true; m.renderOrder = -5;
    this.add(m, 0, -0.003, 0, 0, 0);
  }

  private outdoors(look: Look, pan?: number): void {
    const r = rng(this.room.id), [c0, c1] = this.room.cam;
    this.view(look.paint, look.base, look.zoom ?? 1, pan ?? (r() - 0.5) * (look.zoom! > 0.9 ? 0.05 : 0.14), 0, '#ffffff', look.whole);
    const wide = Math.max(1, this.aspect / (16 / 9)), view = 2 * (CAM.z - FAR) * TAN * (16 / 9);
    // --- the land around the floor
    if (look.terrain) {
      const t = part(`plates/kit/${look.terrain}`);
      t.tex.wrapS = t.tex.wrapT = THREE.MirroredRepeatWrapping;
      const tw = t.w / 77, th = t.h / 77, d = 20, g = new THREE.PlaneGeometry(70, d), uv = g.attributes.uv as THREE.BufferAttribute;
      for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * 70 / tw + r(), uv.getY(i) * d / th);
      const land = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map: t.tex }));
      land.rotation.x = -Math.PI / 2; land.receiveShadow = true;
      this.add(land, 0, look.ty ?? (look.thick ? -0.34 : -0.006), FAR + d / 2 - 0.3, 0, 0);
      if (!look.thick && !PAVED.test(this.room.ground)) this.skirt();
      // where stones end in a meadow (or in the snow) a border grows over the straight cut
      const edge = PAVED.test(this.room.ground) && !look.thick ? look.terrain === 'terra_neve' ? 'beira_neve' : 'beira_relva' : null;
      if (edge) {
        const e = part(`plates/degrau/${edge}`), eh = e.h / 130, ew = e.w / 130;
        e.tex.wrapS = THREE.RepeatWrapping;
        const m = new THREE.Mesh(strip(64, eh, ew, r()), new THREE.MeshLambertMaterial({ map: e.tex, alphaTest: 0.45, alphaToCoverage: true }));
        this.add(m, 0, eh / 2 - 0.03, 5.02, 0, 0);
      }
    }
    // --- the strip that joins floor and painting
    if (look.bank) {
      const b = part(`plates/kit/${look.bank}`), bh = b.h / PX, bw = b.w / PX;
      b.tex.wrapS = THREE.RepeatWrapping;
      const make = (k: number, z: number, y: number, tint: string, f: number): void => {
        const m = new THREE.Mesh(strip(64, bh * k, bw * k, r()), paint(b.tex, { transparent: true, alphaTest: 0.02, color: tint, depthWrite: false }));
        m.renderOrder = -8 + z * 0.1;
        this.add(m, 0, y + bh * k / 2, z, f, 0);
      };
      if (look.second && !this.lite) make(look.second, (look.bz ?? BACK - 0.5) - 1.7, (look.by ?? -0.6) + 0.25, '#cfd6e6', 0.12);
      make(1, look.bz ?? BACK - 0.5, look.by ?? -0.6, '#ffffff', 0);
    }
    if (look.sea) {
      const b = part('plates/kit/banco_mar'), bh = b.h / PX, bw = b.w / PX;
      b.tex.wrapS = THREE.RepeatWrapping;
      for (const [z, y, k, roll, tint] of [[-7.6, -0.75, 1, 0.3, '#d9f3f0'], [-5.6, -1.2, 0.95, -0.42, '#ffffff'], [6.1, -1.1, 0.9, 0.5, '#ffffff']] as [number, number, number, number, string][]) {
        const m = new THREE.Mesh(strip(64, bh * k, bw * k, r()), paint(b.tex, { transparent: true, alphaTest: 0.02, color: tint, depthWrite: false }));
        m.renderOrder = z > 0 ? 6 : -8 + z * 0.1;
        this.add(m, 0, y + bh * k / 2, z, 0, 0, { roll, ph: r() * 6, bob: 0.06, span: bw * k });
      }
    }
    // --- what crosses the sky
    for (const d of look.drift ?? []) {
      const q = part(`plates/kit/${d.id}`), n = this.lite ? Math.min(1, d.n) : d.n, span = view * wide * 1.35 + 4;
      for (let i = 0; i < n; i++) {
        const dw = d.w[0] + r() * (d.w[1] - d.w[0]), z = (d.z ?? FAR + 0.6) + r() * 0.5;
        const m = new THREE.Mesh(new THREE.PlaneGeometry(dw, dw * q.h / q.w), paint(q.tex, { transparent: true, depthWrite: false }));
        m.renderOrder = -9 + r() * 0.1;
        this.add(m, (r() - 0.5) * span, d.y[0] + r() * (d.y[1] - d.y[0]), z, 0.7, 0.6, { speed: d.speed * (0.8 + r() * 0.4), bob: d.bob ?? 0.04, ph: r() * 6, span });
      }
    }
    // --- the corners of the stage
    if (look.front?.length) for (const s of [-1, 1]) {
      const q = part(`plates/kit/${look.front[s < 0 ? 0 : look.front.length - 1]}`), fh = 1.75, fw = fh * q.w / q.h;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(fw * -s, fh), paint(q.tex, { transparent: true, alphaTest: 0.02, side: THREE.DoubleSide, depthWrite: false }));
      m.renderOrder = 6;
      this.add(m, (s < 0 ? c0 : c1) + s * 7.4, -0.35 + fh / 2, 5.7, -0.12, 0);
    }
  }

  /** Loose plants, crystals or ruins between the path and the edge, never on the way or in front of something. */
  private plants(list: [string, number, number][], every: number): void {
    const room = this.room, r = rng(`${room.id}:p`), [c0, c1] = room.cam, taken: [number, number][] = [];
    const inside = (q: Rect, x: number, z: number, pad: number): boolean => x > q.x0 - pad && x < q.x1 + pad && z > q.z0 - pad && z < q.z1 + pad;
    const zb = Math.min(-1.6, ...room.walk.map((w) => w.z0));
    for (let x = c0 - 8 + r() * every; x < c1 + 8; x += every * (0.7 + r() * 0.6)) {
      const [id, h, sink] = list[Math.floor(r() * list.length)], k = h * (0.85 + r() * 0.3), z = Math.max(-4.7, zb - 0.7 - r() * 1.7);
      const a = asset(`plates/kit/${id}`), hw = k * a.w / a.h / 2;
      if (room.walk.some((w) => inside(w, x, z, 0.25)) || room.exits.some((e) => inside(e, x, z, 1)) || room.walk.some((w) => inside(w, x - hw, z, 0) || inside(w, x + hw, z, 0))) continue;
      if (room.props.some((p) => Math.abs(p.x - x) < hw + 0.9 && Math.abs(p.z - z) < 1.6) || room.objects.some((o) => 'x' in o && Math.abs(o.x - x) < hw + 0.8 && Math.abs(o.z - z) < 1.6) || taken.some(([t, w]) => Math.abs(t - x) < hw + w)) continue;
      const s = paperSprite(`plates/kit/${id}`, 'main', { back: false });
      s.scale.set((k / (a.h / PPU)) * (r() < 0.5 ? -1 : 1), k / (a.h / PPU), 1);
      s.position.set(x, -sink, z);
      taken.push([x, hw]); this.group.add(s);
    }
  }

  /** `cam`: where the camera is; `hero`/`floor`: for the soft round shadow under Tomo. */
  update(dt: number, cam: THREE.Vector3, hero: THREE.Vector3, floor: number): void {
    this.shade.visible = Number.isFinite(floor) && Math.abs(floor - hero.y) < 3;
    this.shade.position.set(hero.x, floor + 0.024, hero.z);
    const air = Math.max(0, hero.y - floor);
    this.shade.material.opacity = 0.5 / (1 + air);
    this.shade.scale.setScalar(1 / (1 + air * 0.18));
    this.time += dt;
    const ts = Math.floor(this.time * 12) / 12, up = Math.max(0, cam.y - CAM.y);
    for (const l of this.layers) {
      if (l.speed && l.span) {
        l.x += l.speed * dt;
        if (l.x > l.span / 2) l.x -= l.span; else if (l.x < -l.span / 2) l.x += l.span;
      }
      const roll = l.roll && l.span ? (((this.time * l.roll) % l.span) + l.span) % l.span - l.span / 2 : 0;
      l.m.position.x = l.x + cam.x * l.fx + roll;
      l.m.position.y = l.y + up * l.fy + (l.bob ? Math.sin(ts * 0.9 + l.ph) * l.bob : 0);
    }
  }

  dispose(): void {
    for (const l of this.layers) { l.m.geometry.dispose(); (l.m.material as THREE.Material).dispose(); }
    for (const t of this.own) t.dispose();
    this.shade.geometry.dispose(); this.shade.material.dispose();
    this.group.removeFromParent();
  }
}

/** Does this room open onto a painted view? (Otherwise it has walls.) */
export const hasVista = (room: RoomDef): boolean => /ceu/.test(room.backdrop.id) && hasAsset('plates/hd/scene0');
