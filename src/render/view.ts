/** Renderer, desk-lamp lighting and the page-turn transition (a curled paper sheet in a shader). */
import * as THREE from 'three';
import { tw } from '../core/tween';
import { game, effectiveQuality } from '../core/state';
import { hasAsset, part, settled, tidy } from './paper';

/** The light of a place: open sky above, what bounces off the ground, and the lamp (or sun) from the upper left. */
export interface Mood { sky: string; ground: string; fill: number; sun: string; key: number; back?: string }
const MOODS: Record<string, Mood> = {
  // (fill + 0.66 · key) / π ≈ 1 → a lit sheet of paper shows its true colour; shadows keep about 62 % of it
  vila: { sky: '#ffffff', ground: '#eadcc6', fill: 1.95, sun: '#fff0d6', key: 1.85, back: '#8fc4e4' },
  bosque: { sky: '#e9f8ea', ground: '#bfd6b6', fill: 1.9, sun: '#ffeabc', key: 1.8, back: '#1f5a4c' },
  deserto: { sky: '#fff3de', ground: '#edcfa4', fill: 1.88, sun: '#ffe4b4', key: 1.95, back: '#a9a6bd' },
  cidade: { sky: '#f7fbff', ground: '#dfe6f2', fill: 2, sun: '#fff5e4', key: 1.8, back: '#5f9fd6' },
  arquipelago: { sky: '#f3fdff', ground: '#cfe9e2', fill: 1.98, sun: '#fff3da', key: 1.88, back: '#58b4d8' },
  espelhos: { sky: '#ede8ff', ground: '#cfc8ea', fill: 1.98, sun: '#fbecff', key: 1.72, back: '#4a3a78' },
  casa: { sky: '#fff7e9', ground: '#e4cba8', fill: 1.85, sun: '#ffeccc', key: 1.85, back: '#3a2a22' },
  // rooms lit by candles and lamps: still readable, with the flames doing the rest
  'escuro:porao': { sky: '#efe2cc', ground: '#8f7458', fill: 1.42, sun: '#ffdcaa', key: 1.3, back: '#1d1512' },
  'escuro:bosque': { sky: '#e8f5de', ground: '#9aa872', fill: 1.82, sun: '#ffe9b4', key: 1.5, back: '#14100c' },
  'escuro:arquipelago': { sky: '#cdeef4', ground: '#5a8a96', fill: 1.5, sun: '#e6fbff', key: 1.25, back: '#0c2230' },
  'escuro:deserto': { sky: '#f8e2bc', ground: '#a07c4c', fill: 1.45, sun: '#ffdf9e', key: 1.35, back: '#2a1a0c' },
  'escuro:teatro': { sky: '#f3ddd2', ground: '#8f5a4c', fill: 1.42, sun: '#ffdfae', key: 1.35, back: '#1c0a0c' },
  'escuro:ferrovia': { sky: '#d6e2f2', ground: '#7d8096', fill: 1.5, sun: '#ffe6bc', key: 1.3, back: '#10141f' },
  'escuro:espelhos': { sky: '#e2e8ff', ground: '#969ccc', fill: 1.62, sun: '#f2ecff', key: 1.35, back: '#161a34' },
  'escuro:arquivo': { sky: '#f5e6c8', ground: '#97794f', fill: 1.48, sun: '#ffe0a4', key: 1.38, back: '#1a120c' },
};
export const moodFor = (region: string, dark = false, indoors = false): Mood => dark ? MOODS[`escuro:${region}`] ?? MOODS['escuro:porao'] : indoors ? MOODS.casa : MOODS[region] ?? MOODS.vila;

export class View {
  readonly renderer: THREE.WebGLRenderer;
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(34, 16 / 9, 0.1, 200);
  private shot: THREE.FramebufferTexture | null = null;
  private overlay = new THREE.Scene();
  private ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 2);
  private pageMat: THREE.ShaderMaterial;
  private page: THREE.Mesh;
  private shakeT = 0;
  private shakeAmp = 0;
  private sizeKey = '';
  reduceShake = false;

  /** Render resolution for a quality level (shadows are decided once, at start-up). */
  setQuality(q: 'alta' | 'leve'): void {
    const dpr = window.devicePixelRatio || 1;
    this.renderer.setPixelRatio(q === 'leve' ? Math.min(1.5, dpr) : Math.min(2, dpr));
    window.dispatchEvent(new Event('resize'));
  }

  constructor(canvas: HTMLCanvasElement) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: false });
    // 'leve' (phones): native-ish resolution and no shadow maps; changing it later only updates the resolution live
    const q = effectiveQuality(game.options.quality);
    this.setQuality(q);
    this.renderer.shadowMap.enabled = q === 'alta';
    this.renderer.shadowMap.type = THREE.PCFShadowMap;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    // neutral: keeps the painted colours as they are and only rolls off the brightest lamps
    this.renderer.toneMapping = THREE.NeutralToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    // the sheet shows the very pixels that were on the screen, and its colours go out as they are; its back is a page of the Atlas
    const uniforms = { map: { value: null }, map2: { value: null }, leaf: { value: 0 }, progress: { value: 0 } };
    const FOLD = /* glsl */`
        uniform float progress;
        const float R = .2;
        // the fold sweeps from the right edge to past the left, slanted like a hand-turned page
        float fold(float y) { return mix(1.25, -1.75, progress) + (y + 1.) * .18; }`;
    this.pageMat = new THREE.ShaderMaterial({
      uniforms,
      vertexShader: /* glsl */`${FOLD}
        varying vec2 vUv, vP;
        void main(){
          vUv = uv; vP = position.xy;
          vec3 p = position;
          float fx = fold(p.y), d = p.x - fx;
          if (d > 3.14159 * R) { p.x = fx - (d - 3.14159 * R); p.z = 2. * R; }
          else if (d > 0.) { p.x = fx + sin(d / R) * R; p.z = (1. - cos(d / R)) * R; }
          gl_Position = vec4(p.x, p.y, -p.z * .1, 1.);
        }`,
      fragmentShader: /* glsl */`${FOLD}
        uniform sampler2D map, map2; uniform float leaf;
        varying vec2 vUv, vP;
        void main(){
          float fx = fold(vP.y), d = vP.x - fx, ang = d / R;
          if (ang < 1.5708) {
            // the front: flat, then rising; the part that is already folded over darkens it a little
            float edge = fx - max(0., 1. - fx - 3.14159 * R), over = smoothstep(edge - .14, edge + .02, vP.x);
            vec3 c = texture2D(map, vUv).rgb;
            gl_FragColor = vec4(c * (1. - .3 * over * step(.001, progress)) * (ang > 0. ? .72 + .28 * cos(ang) : 1.), 1.);
          } else {
            vec3 paper = vec3(.93, .88, .77);
            if (leaf > .5) paper = linearToOutputTexel(texture2D(map2, vec2(1. - vUv.x, .05 + .9 * vUv.y))).rgb;
            float lit = ang < 3.14159 ? .58 + .47 * sin((ang - 1.5708) * .95) : 1.;
            gl_FragColor = vec4(min(vec3(1.), paper * lit), 1.);
          }
        }`,
      side: THREE.DoubleSide,
      depthTest: false,
    });
    // what the raised fold does to the page below
    const shade = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({
      uniforms, transparent: true, depthTest: false, depthWrite: false,
      vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: /* glsl */`${FOLD}
        varying vec2 vP;
        void main(){ float d = vP.x - fold(vP.y) - R; gl_FragColor = vec4(.1, .06, .05, d < 0. ? 0. : .42 * exp(-d * 11.) * smoothstep(0., .08, progress)); }`,
    }));
    shade.frustumCulled = false;
    this.overlay.add(shade);
    this.page = new THREE.Mesh(new THREE.PlaneGeometry(2, 2, 64, 8), this.pageMat);
    this.page.frustumCulled = false;
    this.page.visible = false;
    this.overlay.add(this.page);
    this.resize();
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('orientationchange', () => setTimeout(() => this.resize(), 250));
  }

  /**
   * Match the drawing buffer and camera to the canvas' real on-screen size. Also checked every frame: phones
   * (iOS Safari above all) fire 'resize' on rotation before the layout has its new size, which left the scene
   * squashed and blurry.
   */
  resize(): void {
    const c = this.renderer.domElement;
    const w = c.clientWidth || c.parentElement?.clientWidth || window.innerWidth, h = c.clientHeight || c.parentElement?.clientHeight || window.innerHeight;
    if (!w || !h) return;
    this.sizeKey = `${w}x${h}@${this.renderer.getPixelRatio()}`;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    const size = this.renderer.getDrawingBufferSize(new THREE.Vector2());
    this.shot?.dispose();
    this.shot = new THREE.FramebufferTexture(size.x, size.y);
    this.shot.minFilter = this.shot.magFilter = THREE.LinearFilter;
    this.pageMat.uniforms.map.value = this.shot;
  }

  /** Key light from the upper left with soft shadows, plus the light of the sky and of the ground around. */
  static light(scene: THREE.Scene, mood: Mood, size = 18): THREE.DirectionalLight {
    scene.add(new THREE.HemisphereLight(mood.sky, mood.ground, mood.fill));
    const key = new THREE.DirectionalLight(mood.sun, mood.key);
    key.position.set(-6, 11, 11);
    key.castShadow = true;
    const s = size;
    key.shadow.camera.left = -s; key.shadow.camera.right = s; key.shadow.camera.top = s; key.shadow.camera.bottom = -s;
    key.shadow.camera.near = 1; key.shadow.camera.far = 60;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.radius = 5;
    key.shadow.bias = -0.0008;
    key.shadow.normalBias = 0.02;
    scene.add(key);
    scene.add(key.target);
    return key;
  }

  shake(amp = 0.12, dur = 0.3): void {
    if (this.reduceShake) amp *= 0.25;
    this.shakeAmp = amp; this.shakeT = dur;
  }

  render(dt: number): void {
    const c = this.renderer.domElement;
    if (`${c.clientWidth}x${c.clientHeight}@${this.renderer.getPixelRatio()}` !== this.sizeKey) this.resize();
    let ox = 0, oy = 0;
    if (this.shakeT > 0) {
      this.shakeT -= dt;
      const a = this.shakeAmp * Math.max(0, this.shakeT) * 3;
      ox = (Math.random() - 0.5) * a; oy = (Math.random() - 0.5) * a;
      this.camera.position.x += ox; this.camera.position.y += oy;
    }
    this.renderer.setRenderTarget(null);
    this.renderer.render(this.scene, this.camera);
    if (this.page.visible) {
      this.renderer.autoClear = false;
      this.renderer.clearDepth();
      this.renderer.render(this.overlay, this.ortho);
      this.renderer.autoClear = true;
    }
    this.camera.position.x -= ox; this.camera.position.y -= oy;
  }

  /** Told how much of the next scene has arrived when that takes a while, and null once it is all there. */
  onWait: (k: number | null) => void = () => undefined;
  private pending: Promise<void> | null = null;

  /** Holds the scene that was just built until its pictures are there. */
  ready(): Promise<void> { return this.pending ??= this.gather().finally(() => { this.pending = null; }); }
  private async gather(): Promise<void> {
    let k = 0, told = false;
    tw.held = true;
    const t = setTimeout(() => { told = true; this.onWait(k); }, 350);
    try { await settled(25, (v) => { k = v; if (told) this.onWait(v); }); }
    finally { clearTimeout(t); tw.held = false; if (told) this.onWait(null); }
    tidy(this.scene);
  }

  /**
   * Page turn: snapshot the current frame onto a sheet, run `swap` (which sets up the next scene),
   * then curl the sheet away revealing it.
   */
  async pageTurn(swap: () => void | Promise<void>, dur = 0.85): Promise<void> {
    this.renderer.setRenderTarget(null);
    this.renderer.render(this.scene, this.camera);
    if (this.shot) this.renderer.copyFramebufferToTexture(this.shot);
    const leaf = hasAsset('plates/palco/folha') ? part('plates/palco/folha').tex : null, u = this.pageMat.uniforms;
    u.map2.value = leaf; u.leaf.value = leaf?.image ? 1 : 0;
    u.progress.value = 0;
    this.page.visible = true;
    await swap();
    await this.ready();
    await tw.run(dur, (k) => { this.pageMat.uniforms.progress.value = k; }, 'inOutCubic', 'ui');
    this.page.visible = false;
  }
}
