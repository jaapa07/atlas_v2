/**
 * The map of a region, worked out from the ways out of its places: left and right keep to a row, what lies behind goes above it,
 * doors and what lies in front go below. Places joined side by side form a strip; strips are laid one after the other, each as close
 * as it can to the place it hangs from.
 */
import { ROOMS, type RoomDef } from '../data/rooms';

type Way = 'left' | 'right' | 'back' | 'front' | 'door';
export interface MapSpot { id: string; x: number; y: number }
export interface MapPath { a: string; b: string }
export interface RegionMap { spots: MapSpot[]; paths: MapPath[]; w: number; h: number }

/** Every way out of a place, doors included. */
export const waysOut = (id: string): { to: string; way: Way }[] => {
  const r = ROOMS[id];
  return [
    ...r.exits.map((e) => ({ to: e.to, way: (e.x1 <= -12.3 ? 'left' : e.x0 >= 12.3 ? 'right' : e.z1 <= -2 ? 'back' : 'front') as Way })),
    ...r.objects.flatMap((o) => ((o.kind === 'door' || o.kind === 'gate') && o.to ? [{ to: o.to, way: 'door' as Way }] : [])),
  ].filter((w) => ROOMS[w.to]);
};

const done = new Map<string, RegionMap>();

export function regionMap(region: RoomDef['region']): RegionMap {
  const kept = done.get(region);
  if (kept) return kept;
  const ids = Object.values(ROOMS).filter((r) => r.region === region).map((r) => r.id), inside = new Set(ids);
  const ways = new Map(ids.map((id) => [id, waysOut(id).filter((w) => inside.has(w.to) && w.to !== id)]));

  // strips: follow the ways to the right
  const strip = new Map<string, string[]>(), strips: string[][] = [];
  const next = (id: string): string | undefined => ways.get(id)!.find((w) => w.way === 'right')?.to;
  const follow = (start: string): void => {
    const s: string[] = [];
    for (let id: string | undefined = start; id && !strip.has(id); id = next(id)) { s.push(id); strip.set(id, s); }
    if (s.length) strips.push(s);
  };
  const reached = new Set(ids.map(next));
  for (const id of ids) if (!reached.has(id)) follow(id);
  for (const id of ids) follow(id);

  // one path for each pair of places, and which side of the first the second lies on
  const paths: MapPath[] = [], hang = new Map<string, { to: string; up: boolean }[]>(), seen = new Set<string>();
  const join = (a: string, b: string, up: boolean): void => {
    if (seen.has(`${a} ${b}`)) return;
    seen.add(`${a} ${b}`).add(`${b} ${a}`);
    paths.push({ a, b });
    for (const [p, q, u] of [[a, b, up], [b, a, !up]] as const) hang.set(p, [...(hang.get(p) ?? []), { to: q, up: u }]);
  };
  for (const id of ids) for (const w of ways.get(id)!) if (w.way === 'right' && strip.get(id) === strip.get(w.to)) join(id, w.to, true);
  for (const id of ids) for (const w of ways.get(id)!) if (w.way === 'back' || w.way === 'door') join(id, w.to, w.way === 'back');
  for (const id of ids) for (const w of ways.get(id)!) join(id, w.to, w.way === 'left');

  const at = new Map<string, MapSpot>(), cell = new Map<string, string>(), key = (x: number, y: number): string => `${x},${y}`;
  const put = (s: string[], x: number, y: number): void => s.forEach((id, i) => { at.set(id, { id, x: x + i, y }); cell.set(key(x + i, y), id); });
  const order: string[] = [];
  const lay = (s: string[], x: number, y: number): void => { put(s, x, y); order.push(...s); };
  while (order.length < ids.length) {
    // the next strip that hangs from a place already on the map; the longest one starts it
    const from = order.flatMap((id) => (hang.get(id) ?? []).map((h) => ({ id, ...h }))).find((h) => !at.has(h.to));
    if (!from) {
      const s = strips.filter((q) => !at.has(q[0])).sort((a, b) => b.length - a.length)[0], low = Math.max(-1, ...[...at.values()].map((p) => p.y));
      lay(s, 0, order.length ? low + 1 : 0);
      continue;
    }
    const s = strip.get(from.to)!, k = s.indexOf(from.to), p = at.get(from.id)!;
    let best = Infinity, bx = 0, by = 0;
    for (let dy = -4; dy <= 4; dy++) for (let dx = -5; dx <= 5; dx++) {
      if (!dy) continue;
      const x = p.x + dx - k, y = p.y + dy;
      if (s.some((_, i) => cell.has(key(x + i, y)))) continue;
      let cost = Math.abs(dx) * 1.1 + (Math.abs(dy) - 1) * 1.5 + ((dy < 0) === from.up ? 0 : 1.7);
      // a neighbour that is not joined to it would seem to be
      if (cell.has(key(x - 1, y))) cost += 0.9;
      if (cell.has(key(x + s.length, y))) cost += 0.9;
      // the path should not run under other places
      for (let j = 1; j < Math.abs(dy); j++) if (cell.has(key(Math.round(p.x + (dx * j) / Math.abs(dy)), p.y + Math.sign(dy) * j))) cost += 2.6;
      if (cost < best) { best = cost; bx = x; by = y; }
    }
    lay(s, bx, by);
  }
  const all = [...at.values()], x0 = Math.min(...all.map((p) => p.x)), y0 = Math.min(...all.map((p) => p.y));
  const map: RegionMap = {
    spots: all.map((p) => ({ id: p.id, x: p.x - x0, y: p.y - y0 })), paths,
    w: Math.max(...all.map((p) => p.x)) - x0 + 1, h: Math.max(...all.map((p) => p.y)) - y0 + 1,
  };
  done.set(region, map);
  return map;
}
