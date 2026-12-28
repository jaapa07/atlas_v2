/** Renderer, desk-lamp lighting and the page-turn transition (a curled paper sheet in a shader). */
import * as THREE from 'three';
import { tw } from '../core/tween';
import { game, effectiveQuality } from '../core/state';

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
  'escuro:bosque': { sky: '#dcebcf', ground: '#6f7a4e', fill: 1.42, sun: '#ffe6ac', key: 1.25, back: '#14100c' },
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
  private rt: THREE.WebGLRenderTarget;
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
    this.rt = new THREE.WebGLRenderTarget(16, 16, { colorSpace: THREE.SRGBColorSpace, samples: 4 });
    this.pageMat = new THREE.ShaderMaterial({
      uniforms: { map: { value: this.rt.texture }, progress: { value: 0 }, aspect: { value: 16 / 9 }, back: { value: new THREE.Color('#e9dcc0') } },
      vertexShader: /* glsl */`
        uniform float progress; uniform float aspect;
        varying vec2 vUv; varying float vShade; varying float vBack;
        void main(){
          vUv = uv;
          vec3 p = position;
          // fold line sweeps from the right edge to past the left, slanted like a hand-turned page
          float slant = (p.y + 1.0) * 0.18;
          float fx = mix(1.25, -1.6, progress) + slant;
          float r = 0.22;
          vShade = 1.0; vBack = 0.0;
          if (p.x > fx) {
            float d = p.x - fx;
            float ang = d / r;
            if (ang < 3.14159) {
              p.x = fx + sin(ang) * r;
              p.z = (1.0 - cos(ang)) * r;
              vShade = 0.75 + 0.25 * cos(ang);
              vBack = step(1.5708, ang);
            } else {
              p.x = fx - (d - 3.14159 * r);
              p.z = 2.0 * r;
              vBack = 1.0; vShade = 0.9;
            }
          }
          gl_Position = vec4(p.x, p.y, -p.z * 0.1, 1.0);
        }`,
      fragmentShader: /* glsl */`
        uniform sampler2D map; uniform vec3 back;
        varying vec2 vUv; varying float vShade; varying float vBack;
        void main(){
          vec4 c = texture2D(map, vUv);
          vec3 col = mix(c.rgb, back * (0.92 + 0.08 * fract(sin(dot(vUv * 400.0, vec2(12.9898,78.233))) * 43758.5453)), vBack);
          gl_FragColor = vec4(col * vShade, 1.0);
        }`,
      side: THREE.DoubleSide,
      depthTest: false,
    });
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
    const pr = this.renderer.getPixelRatio();
    this.rt.setSize(Math.floor(w * pr), Math.floor(h * pr));
    this.pageMat.uniforms.aspect.value = w / h;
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

  /**
   * Page turn: snapshot the current frame onto a sheet, run `swap` (which sets up the next scene),
   * then curl the sheet away revealing it.
   */
  async pageTurn(swap: () => void | Promise<void>, dur = 0.85): Promise<void> {
    this.renderer.setRenderTarget(this.rt);
    this.renderer.render(this.scene, this.camera);
    this.renderer.setRenderTarget(null);
    this.pageMat.uniforms.progress.value = 0;
    this.page.visible = true;
    await swap();
    await tw.run(dur, (k) => { this.pageMat.uniforms.progress.value = k; }, 'inOutCubic', 'ui');
    this.page.visible = false;
  }
}
