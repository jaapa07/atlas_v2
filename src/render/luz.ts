/** Soft light and soft shade: the glow around lamps and flames, and the shadow where a cut-out touches the floor. */
import * as THREE from 'three';

let spot: THREE.CanvasTexture | null = null;
/** A round spot that fades to nothing (white in the middle). */
export function softSpot(): THREE.CanvasTexture {
  if (spot) return spot;
  const n = 128, c = document.createElement('canvas'); c.width = c.height = n;
  const x = c.getContext('2d')!, g = x.createRadialGradient(n / 2, n / 2, 0, n / 2, n / 2, n / 2);
  for (let i = 0; i <= 10; i++) { const k = i / 10, v = Math.round(255 * (1 - k) ** 2 * (1 + 2 * k)); g.addColorStop(k, `rgb(${v},${v},${v})`); }
  x.fillStyle = g; x.fillRect(0, 0, n, n);
  spot = new THREE.CanvasTexture(c);
  return spot;
}

const plane = new THREE.PlaneGeometry(1, 1);
const halos = new Map<string, THREE.MeshBasicMaterial>();
/** Light in the air around a lamp: added over whatever is behind it. `r` is its radius in world units. */
export function halo(color: string, r: number, strength = 0.4): THREE.Mesh {
  const key = `${color}:${strength}`;
  let m = halos.get(key);
  if (!m) {
    m = new THREE.MeshBasicMaterial({ map: softSpot(), color: new THREE.Color(color).multiplyScalar(strength), blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, fog: false, toneMapped: false, side: THREE.DoubleSide });
    halos.set(key, m);
  }
  const h = new THREE.Mesh(plane, m);
  h.scale.set(r * 2, r * 2, 1); h.renderOrder = 4; h.name = 'halo';
  return h;
}

let shade: THREE.MeshBasicMaterial | null = null;
/** The shadow where something stands: `w` wide, `d` deep, lying just above the floor. */
export function contact(w: number, d: number): THREE.Mesh {
  shade ??= new THREE.MeshBasicMaterial({ color: '#2a1630', alphaMap: softSpot(), transparent: true, opacity: 0.42, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 });
  const m = new THREE.Mesh(plane, shade);
  m.rotation.x = -Math.PI / 2; m.scale.set(w, d, 1); m.position.y = 0.016; m.renderOrder = 1; m.name = 'pe';
  return m;
}
