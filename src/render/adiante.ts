/** What is fetched ahead, quietly, while the player walks around: the rooms behind the exits and the fights that can start here. */
import * as THREE from 'three';
import { hasAsset, inAdvance, part, partsOf } from './paper';
import { Vista, floorEdge } from './vista';
import { Livro } from './livro';
import { platform, propNode } from './props';
import { AMBIENT, ambientFor } from './ambient';
import { posesOf, stillOf } from './figura';
import { ROOMS, type RoomDef } from '../data/rooms';
import { DRESSING } from '../data/dressing';
import { ENEMIES } from '../data/enemies';
import { RIGS } from '../data/rigs';
import { SCRIPTS } from '../data/scripts';
import type { Step } from '../data/script';
import { test } from '../core/cond';
import { game, effectiveQuality } from '../core/state';

const lite = (): boolean => effectiveQuality(game.options.quality) === 'leve';
const all = (id: string): void => { for (const n of partsOf(id)) part(id, n); };
const drop = (o: THREE.Object3D): void => o.traverse((n) => { if ((n as THREE.Mesh).isMesh) (n as THREE.Mesh).geometry.dispose(); });

/** Every picture of a character: its poses with their faces, or the parts of a jointed one. */
function figure(rig: string): void {
  if (stillOf(rig)) for (const pose of posesOf(rig)) all(`plates/${pose}`);
  else if (RIGS[rig] && !RIGS[rig].model) for (const p of RIGS[rig].parts) if (hasAsset(RIGS[rig].asset, p.name)) part(RIGS[rig].asset, p.name);
}
const foe = (id: string): void => figure(ENEMIES[id]?.rig ?? id);

/** What is around a room, on its floor and in it: the same builders, their pieces thrown away. */
function roomFiles(room: RoomDef, aspect: number): void {
  part(room.ground);
  const edge = floorEdge(room), air = AMBIENT[ambientFor(room.ground) ?? '']?.shape;
  if (edge) part(edge);
  if (air && hasAsset(`movel/ar_${air}`)) part(`movel/ar_${air}`);
  new Vista(room, aspect, lite()).dispose();
  for (const p of [...room.props, ...(DRESSING[room.id]?.props ?? [])]) drop(propNode(p, (n) => !p.partIf?.[n] || test(p.partIf[n])));
  if (room.platforms?.length) drop(platform(room, room.platforms[0]));
  for (const n of room.npcs) if (test(n.cond)) figure(n.rig);
  for (const e of room.enemies) if (test(e.cond)) foe(e.party[0]);
}

/** Who walks on stage, and against whom one fights, in the scripts that can run here. */
function cast(steps: Step[] | undefined, seen: Set<Step[]>): boolean {
  if (!steps || seen.has(steps)) return false;
  seen.add(steps);
  let fight = false;
  for (const s of steps) {
    if ('rig' in s) figure(s.rig);
    else if ('battle' in s) { s.battle.forEach(foe); fight = true; }
    else if ('choice' in s) for (const b of s.branches) fight = cast(b, seen) || fight;
    else if ('if' in s) { fight = cast(s.then, seen) || fight; fight = cast(s.else, seen) || fight; }
  }
  return fight;
}
function fightFiles(room: RoomDef, aspect: number): void {
  const seen = new Set<Step[]>(), here = room.enemies.filter((e) => test(e.cond));
  let fight = here.length > 0;
  if (room.onEnter && test(room.onEnter.cond)) fight = cast(SCRIPTS[room.onEnter.script], seen) || fight;
  for (const o of room.objects) if ((o.kind === 'trigger' || o.kind === 'inspect') && test(o.cond)) fight = cast(SCRIPTS[o.script], seen) || fight;
  for (const n of room.npcs) if (test(n.cond)) fight = cast(SCRIPTS[n.talk], seen) || fight;
  if (!fight) return;
  const book = new Livro(room.stage, { here: room.id, aspect, lite: lite() });
  book.pops.forEach(drop); book.dispose();
  for (const e of here) e.party.forEach(foe);
  all('batalha/marginalia');
}

/** Small things that show up anywhere: sparks, dust, chests, leaves. */
const COMMON = ['vfx/efeitos', 'vfx/gravura', 'batalha/arremessos', ...['folha', 'nanquim', 'bau', 'marcador', 'saida', 'seta_chao', 'estrela'].map((n) => `scenery/objetos/${n}`)];

let queue: (() => void)[] = [], waiting = false;
const idle = (f: () => void): void => { if ('requestIdleCallback' in window) requestIdleCallback(f, { timeout: 2500 }); else setTimeout(f, 250); };
function next(): void {
  waiting = false;
  const f = queue.shift();
  if (!f) return;
  try { inAdvance(f); } catch (e) { console.warn('adiante', e); }
  more();
}
function more(): void { if (!waiting && queue.length) { waiting = true; idle(next); } }

/** Called when a room is on the screen. `party`: who walks with Tomo. What the previous room had not asked for yet is forgotten. */
export function ahead(room: RoomDef, aspect: number, party: string[]): void {
  queue = [() => fightFiles(room, aspect), () => { party.forEach(figure); for (const id of COMMON) if (hasAsset(id)) all(id); }];
  const doors = [...room.exits.filter((e) => !e.cond || test(e.cond)).map((e) => e.to), ...room.objects.flatMap((o) => (o.kind === 'door' || o.kind === 'gate') && o.to ? [o.to] : [])];
  for (const to of new Set(doors)) if (ROOMS[to]) queue.push(() => roomFiles(ROOMS[to], aspect));
  more();
}
/** A room about to be opened from the title. */
export function aheadRoom(id: string, aspect: number): void { const r = ROOMS[id]; if (r) { queue.push(() => roomFiles(r, aspect), () => all('plates/palco/' + r.stage)); more(); } }
/** The closed book of the title, while the opening runs. */
export function aheadTitle(aspect: number): void { queue.push(() => { const b = new Livro('vila', { here: 'largo', aspect, lite: lite() }); b.pops.forEach(drop); b.dispose(); }); more(); }
