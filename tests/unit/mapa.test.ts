import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, it, expect } from 'vitest';
import { ROOMS, type RoomDef } from '../../src/data/rooms';
import { regionMap, waysOut } from '../../src/core/mapa';

const REGIONS = [...new Set(Object.values(ROOMS).map((r) => r.region))] as RoomDef['region'][];

describe('mapa do fichário', () => {
  it.each(REGIONS)('%s: cada lugar aparece uma vez, no seu próprio espaço', (region) => {
    const m = regionMap(region), ids = Object.values(ROOMS).filter((r) => r.region === region).map((r) => r.id);
    expect(m.spots.map((p) => p.id).sort()).toEqual([...ids].sort());
    expect(new Set(m.spots.map((p) => `${p.x},${p.y}`)).size).toBe(ids.length);
    for (const p of m.spots) {
      expect(p.x).toBeGreaterThanOrEqual(0); expect(p.x).toBeLessThan(m.w);
      expect(p.y).toBeGreaterThanOrEqual(0); expect(p.y).toBeLessThan(m.h);
    }
  });

  it.each(REGIONS)('%s: os caminhos do mapa são os do jogo, sem repetir', (region) => {
    const m = regionMap(region), on = new Set(m.spots.map((p) => p.id)), seen = new Set<string>();
    for (const { a, b } of m.paths) {
      expect(on.has(a) && on.has(b)).toBe(true);
      expect([...waysOut(a).filter((w) => w.to === b), ...waysOut(b).filter((w) => w.to === a)].length).toBeGreaterThan(0);
      const pair = [a, b].sort().join(' ');
      expect(seen.has(pair)).toBe(false);
      seen.add(pair);
    }
  });

  it('todo lugar tem o seu postal', () => {
    const missing = Object.keys(ROOMS).filter((id) => !existsSync(join(import.meta.dirname, '../../assets/plates/postal', `${id}.webp`)));
    expect(missing).toEqual([]);
  });
});
