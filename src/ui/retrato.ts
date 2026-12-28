/** Characters in the interface: the head that talks inside the balloons, and the whole figure, dressed, for menus and title. */
import { costume, wearing } from '../core/costume';
import { game } from '../core/state';
import traje from '../data/corpo.json';
import { RIGS } from '../data/rigs';
import { FACES, faceFor, stillOf } from '../render/figura';
import { asset, hasAsset, texUrl } from '../render/paper';

/** A portrait that blinks and talks; `tick` keeps it alive. */
export interface Retrato extends HTMLElement { tick?(dt: number, talking: boolean): void }

const PECAS = traje.pecas as unknown as Record<string, { em: string; pivo: [number, number]; z: number }>;
const CORPO = traje.corpo as unknown as Record<string, Record<string, [number, number, number, number?]>>;
const pc = (v: number): string => `${+(v * 100).toFixed(2)}%`;
const at = (x: number, y: number, w: number, h: number, W: number, H: number): string => `position:absolute;left:${pc(x / W)};top:${pc(y / H)};width:${pc(w / W)};height:${pc(h / H)};`;

/** What Tomo has on at this level, and the pin he chose. */
export const wearNow = (level: number, pin = 0): string[] => [...costume.filter((n) => wearing(n, level)), ...(pin > 0 ? [`pin${pin}`] : [])];

/** Layers of a painting in percentages of its box (`x0, y0, W, H`: what of it is seen). */
function layers(pose: string, wear: string[], x0: number, y0: number, W: number, H: number): string {
  const body = asset(`plates/${pose}`).parts.main, hung = wear.filter((n) => PECAS[n] && CORPO[pose]?.[PECAS[n].em] && hasAsset(`traje/${n}`)).sort((p, q) => PECAS[p].z - PECAS[q].z);
  const piece = (n: string): string => {
    const d = PECAS[n], p = asset(`traje/${n}`).parts.main, [x, y, turn, k = 1] = CORPO[pose][d.em], ox = d.pivo[0] - p.x, oy = d.pivo[1] - p.y;
    return `<img alt="" src="${texUrl(`traje/${n}`)}" style="${at(x - ox * k - x0, y - oy * k - y0, p.w * k, p.h * k, W, H)}transform-origin:${pc(ox / p.w)} ${pc(oy / p.h)};transform:rotate(${-turn}deg)">`;
  };
  return hung.filter((n) => PECAS[n].z < 0).map(piece).join('')
    + `<img alt="" src="${texUrl(`plates/${pose}`)}" style="${at(body.x - x0, body.y - y0, body.w, body.h, W, H)}">`
    + hung.filter((n) => PECAS[n].z > 0).map(piece).join('');
}

/** The whole painting in a square of `px`, or '' when the character has none. */
export function painting(rigId: string, px: number, o: { locked?: boolean; wear?: string[]; pose?: string } = {}): string {
  const still = stillOf(rigId);
  if (!still) return '';
  const pose = o.pose && hasAsset(`plates/${o.pose}`) ? o.pose : still, a = asset(`plates/${pose}`), s = Math.max(a.w, a.h);
  return `<div class="portrait inteiro${o.locked ? ' locked' : ''}" style="width:${px}px;height:${px}px">${layers(pose, o.wear ?? [], (a.w - s) / 2, a.h - s, s, s)}</div>`;
}

const sheet = (id: string, name: string, cells: number, x0: number, y0: number, side: number): HTMLElement | null => {
  const p = asset(id).parts[name];
  if (!p) return null;
  const e = document.createElement('i');
  e.style.cssText = `${at(p.x - x0, p.y - y0, p.w, p.h, side, side)}background:url("${texUrl(id, name)}") 0 0/${cells * 100}% 100%;visibility:hidden`;
  return e;
};
const turnTo = (e: HTMLElement | null, n: number, cells: number): void => {
  if (!e) return;
  e.style.visibility = n < 0 ? 'hidden' : 'visible';
  if (n >= 0) e.style.backgroundPosition = `${(n / (cells - 1)) * 100}% 0`;
};

/** The speaker of a balloon. */
export function portrait(rigId: string, expr = 'neutral'): Retrato {
  const box = document.createElement('div') as unknown as Retrato, rig = RIGS[rigId], still = rig && stillOf(rigId);
  box.className = 'portrait';
  if (!rig) return box;
  if (still) {
    const id = `plates/${still}`, a = asset(id), [hx, hy, hr] = a.busto ?? a.cabeca ?? [a.w / 2, a.h * 0.25, a.h * 0.2], side = hr * 2.35, x0 = hx - side / 2, y0 = hy - side * 0.49;
    const st = game.state;
    box.innerHTML = layers(still, rigId === 'tomo' ? wearNow(st.stats.nivel, st.flags.wearing) : [], x0, y0, side, side);
    const face = sheet(id, 'rosto', FACES.length, x0, y0, side), mouth = sheet(id, 'boca', 2, x0, y0, side), mood = faceFor(expr);
    // the face goes right over the painting, under what is worn
    const main = [...box.children].find((e) => (e as HTMLImageElement).src?.includes(asset(id).parts.main.file)) ?? box.lastElementChild;
    if (mouth) main?.after(mouth);
    if (face) main?.after(face);
    let blink = 0.8 + Math.random() * 2, lips = 0, open = false;
    turnTo(face, mood, FACES.length);
    box.tick = (dt, talking) => {
      blink -= dt;
      if (blink < -0.12) blink = 1.6 + Math.random() * 3;
      turnTo(face, blink < 0 && mood !== 1 && mood !== 4 ? 0 : mood === 1 && talking ? (blink % 2.6 < 1.1 ? 1 : -1) : mood, FACES.length);
      if (!talking) { if (open) turnTo(mouth, -1, 2); open = false; return; }
      lips -= dt;
      if (lips > 0) return;
      lips = 0.075 + Math.random() * 0.05;
      const n = open && Math.random() < 0.55 ? -1 : Math.random() < 0.55 ? 1 : 0;
      open = n >= 0; turnTo(mouth, n, 2);
    };
    return box;
  }
  // jointed figures: what is around the face, with every part that is on stage
  const face = [`face_${expr}`, 'face_neutral'].find((n) => rig.parts.some((p) => p.name === n) && hasAsset(rig.asset, n)) ?? rig.parts.find((p) => p.name.startsWith('face_') && hasAsset(rig.asset, p.name))?.name;
  const seen = rig.parts.filter((p) => hasAsset(rig.asset, p.name) && !p.hidden && !/^(prop_|acc_lv|mouth_talk|pin\d)/.test(p.name) && (!p.name.startsWith('face_') || p.name === face)).sort((p, q) => p.z - q.z);
  if (!seen.length) return box;
  const parts = asset(rig.asset).parts, all = seen.map((p) => parts[p.name]), f = face ? parts[face] : null, head = rig.parts.some((p) => p.name === 'head') && hasAsset(rig.asset, 'head') ? parts.head : null;
  const X0 = Math.min(...all.map((p) => p.x)), Y0 = Math.min(...all.map((p) => p.y)), X1 = Math.max(...all.map((p) => p.x + p.w)), Y1 = Math.max(...all.map((p) => p.y + p.h)), whole = Math.max(X1 - X0, Y1 - Y0);
  const c = head ?? f, side = Math.min(whole * 1.02, c ? Math.max(c.w, c.h) * (head ? 1.12 : 2.1) : whole), cx = c ? c.x + c.w / 2 : (X0 + X1) / 2, cy = c ? c.y + c.h / 2 : (Y0 + Y1) / 2;
  // never look further out than the figure goes
  const keep = (v: number, a: number, b: number): number => (b - a <= side ? (a + b - side) / 2 : Math.max(a, Math.min(b - side, v)));
  const x0 = keep(cx - side / 2, X0, X1), y0 = keep(cy - side / 2, Y0, Y1);
  box.innerHTML = seen.map((p) => { const q = parts[p.name]; return `<img alt="" src="${texUrl(rig.asset, p.name)}" style="${at(q.x - x0, q.y - y0, q.w, q.h, side, side)}">`; }).join('');
  return box;
}
