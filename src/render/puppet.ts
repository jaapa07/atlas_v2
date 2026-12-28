/** Cut-out puppets: paper parts on pivots, animated by authored keyframe clips (src/data/anims.ts). */
import { game } from '../core/state';
import { costume, wearing } from '../core/costume';
import * as THREE from 'three';
import { unlockArt } from '../core/gallery';
import { PPU, asset, paperSprite } from './paper';
import { cell, faceFor, peca, posesOf, quadro, stillOf, vida, type Quadro } from './figura';
import { contact } from './luz';
import { RIGS, type RigDef } from '../data/rigs';
import { CLIPS, type Clip, type Key } from '../data/anims';
import { tw } from '../core/tween';
import { ModelBody, modelClipLoops } from './model3d';

interface Joint { name: string; group: THREE.Group; base: THREE.Vector2 }

const smooth = (k: number): number => k * k * (3 - 2 * k);

function sample(track: Key[], t: number): [number, number, number, number, number] {
  const def = (k: Key): [number, number, number, number, number] => [k[1] ?? 0, k[2] ?? 0, k[3] ?? 0, k[4] ?? 1, k[5] ?? 1];
  if (t <= track[0][0]) return def(track[0]);
  for (let i = 0; i < track.length - 1; i++) {
    const a = track[i], b = track[i + 1];
    if (t >= a[0] && t <= b[0]) {
      const k = smooth((t - a[0]) / Math.max(1e-6, b[0] - a[0]));
      const va = def(a), vb = def(b);
      return va.map((v, j) => v + (vb[j] - v) * k) as [number, number, number, number, number];
    }
  }
  return def(track[track.length - 1]);
}

/** When a body type has no clip of that name, the closest one it does have. */
const FALLBACK: Record<string, string[]> = {
  dive: ['pounce', 'swing', 'windup'], pounce: ['dive', 'swing', 'windup'], swing: ['pounce', 'dive', 'windup'], stomp: ['swing', 'pounce', 'windup'],
  summon: ['rage', 'swing', 'windup'], rage: ['swing', 'windup'], charge: ['windup'], walk: ['idle'], run: ['walk', 'idle'], talk: ['idle'],
  grounded: ['hurt'], hurt_ground: ['hurt'], flip: ['hurt'], flipped: ['hurt'], unflip: ['idle'], ready: ['idle'], victory: ['idle'], surprise: ['hurt', 'idle'],
};

/** Those whose two paintings make a stride: the others keep the second one for the fights. */
const STEPS = new Set(['fennec', 'andorinha', 'prisma']);

export class Puppet {
  readonly root = new THREE.Group();     // world placement
  readonly lean = new THREE.Group();     // secondary motion: lean into movement, squash & stretch (pivot at the feet)
  readonly turn = new THREE.Group();     // flip-turn
  readonly body = new THREE.Group();     // clip root transform
  readonly rig: RigDef;
  private joints = new Map<string, Joint>();
  private faces = new Map<string, THREE.Object3D>();
  private clip: Clip | null = null;
  private clipName = '';
  private t = 0;
  private speed = 1;
  private onEnd: (() => void) | null = null;
  facing = 1;
  private age = Math.random()*3.8;
  private dress():void {
    if(this.id!=='tomo')return;
    for(let i=1;i<=3;i++)this.showProp('pin'+i,game.state.flags.wearing===i);
    for(const name of costume) this.showProp(name,wearing(name,game.state.stats.nivel));
  }
  private talking = false;
  private talkT = 0;
  expression = 'neutral';
  private mouth: THREE.Object3D | null = null;
  private props = new Map<string, THREE.Object3D>();
  private turning = false;
  // clip cross-fade: pose captured when the clip changes, eased into the new clip
  private blendT = 0;
  private from = new Map<THREE.Object3D, [number, number, number, number, number]>();
  // secondary motion springs
  private lastX: number | null = null; private leanA = 0;
  private sq = 0; private sqV = 0;
  private headT = Math.random() * 6;
  // 3D paper model rigs (rig.model): the body is a skinned model, clips map to its animations
  private model: ModelBody | null = null;
  private mLen = 0; private mLoop = true;

  // painted figures: one sheet per movement, all moved by the same breath of paper
  private frames = new Map<string, Quadro>();
  private pose = '';
  private worn = new Set<string>(); private things = new Map<string, THREE.Mesh | null>();
  private vida = vida();
  private nod = 0; private bend = 0; private bendV = 0; private stride = 0; private pace = 0; private lastZ = 0; private rock = 0;
  private eyeT = 0.6 + Math.random() * 3; private mouthT = 0;
  constructor(readonly id: string) {
    const rig = RIGS[id];
    if (!rig) throw new Error(`rig ausente: ${id}`);
    this.rig = rig;
    unlockArt(rig.asset);
    const a = rig.model ? null : asset(rig.asset);
    const [ax, ay] = rig.anchor;
    this.root.add(this.lean);
    this.lean.add(this.turn);
    this.turn.add(this.body);
    this.root.name = id;
    if (rig.model) {
      this.model = new ModelBody(rig.model, rig.height);
      this.body.add(this.model.group);
      this.model.group.rotation.y = 0.95; // three-quarter view, facing right
      this.play(rig.idle ?? 'idle');
      return;
    }
    if (stillOf(id)) {
      const poses = posesOf(id), unit = rig.height / asset(`plates/${poses[0]}`).h;
      for (const pose of poses) {
        const q = quadro(pose, unit, this.vida);
        q.g.visible = false;
        if (id === 'rosinha') q.g.position.y = -0.5; // she is held by the middle, not by the feet
        this.frames.set(pose, q);
        this.body.add(q.g);
      }
      this.show(poses[0]);
      this.dress();
      this.play(rig.idle ?? 'idle');
      return;
    }
    // build joints in declaration order (parents first)
    for (const p of rig.parts) {
      const g = new THREE.Group();
      g.name = p.name;
      const parent = p.parent ? this.joints.get(p.parent) : null;
      const [px, py] = p.pivot;
      const pv = parent ? parent.base : new THREE.Vector2(ax, ay);
      g.position.set((px - pv.x) / PPU, -(py - pv.y) / PPU, 0);
      (parent ? parent.group : this.body).add(g);
      const spr = paperSprite(rig.asset, p.name, { anchor: [px, py], back: p.back ?? true, shadow: p.shadow ?? true });
      // depth layering independent of hierarchy (all groups sit at z=0)
      spr.position.z = p.z * 0.006;
      g.add(spr);
      this.joints.set(p.name, { name: p.name, group: g, base: new THREE.Vector2(px, py) });
      if (p.name.startsWith('face_')) this.faces.set(p.name.slice(5), g);
      if (p.name === 'mouth_talk') this.mouth = g;
      if (p.name.startsWith('prop_') || p.hidden) { this.props.set(p.name, g); g.visible = false; }
    }
    void a;
    this.turn.scale.x = rig.flip ?? 1;
    this.setExpression('neutral');
    if (this.mouth) this.mouth.visible = false;
    this.play(rig.idle ?? 'idle');
  }

  get name(): string { return this.clipName; }

  play(name: string, opts: { speed?: number; restart?: boolean; onEnd?: () => void } = {}): void {
    if (this.model) {
      if (name === this.clipName && !opts.restart) { this.speed = opts.speed ?? this.speed; return; }
      const sq = Puppet.SQUASH[name];
      if (sq) this.squash(sq);
      this.clipName = name; this.t = 0; this.speed = opts.speed ?? 1; this.onEnd = opts.onEnd ?? null;
      this.mLoop = modelClipLoops(name);
      // while the files are still loading, one-shots last a typical clip length so battle timing holds
      this.mLen = this.model.play(name, this.speed) || 0.7 / this.speed;
      return;
    }
    const set = CLIPS[this.rig.clips];
    let clip = set?.[name];
    if (!clip) {
      // closest authored motion for this body type (a moth has no 'stomp', a giant no 'dive'…)
      const alt = (FALLBACK[name] ?? []).find((n) => set?.[n]);
      if (alt) { clip = set[alt]; }
      else { console.warn('clip ausente', this.rig.clips, name); return; }
    }
    if (name === this.clipName && !opts.restart) { this.speed = opts.speed ?? this.speed; return; }
    if (this.clip && name !== this.clipName) {
      this.from.clear();
      for (const g of [this.body, ...[...this.joints.values()].map((j) => j.group)]) this.from.set(g, [g.rotation.z, g.position.x, g.position.y, g.scale.x, g.scale.y]);
      this.blendT = Puppet.BLEND;
    }
    const sq = Puppet.SQUASH[name];
    if (sq) this.squash(sq);
    this.clip = clip;
    this.clipName = name;
    this.t = 0;
    this.speed = opts.speed ?? 1;
    this.onEnd = opts.onEnd ?? null;
  }

  static readonly BLEND = 0.12;
  /** Automatic cartoon secondary motion per clip: crouch before, stretch into, flatten on impact. */
  static readonly SQUASH: Record<string, number> = {
    windup: 0.16, stamp_windup: 0.16, summon: 0.12,
    charge: -0.16, dive: -0.18, pounce: -0.18, swing: -0.12, throw: -0.12, mash: -0.1, spin: -0.1, stamp_air: -0.14,
    hit: 0.12, stamp_hit: 0.2, hurt: 0.26, hurt_ground: 0.26, ko: 0.22, flip: -0.14,
  };

  /** Spring impulse: positive squashes (landing), negative stretches (take-off). */
  squash(amount: number): void { this.sqV += amount * 14; }

  /** Play a one-shot clip and resolve when it ends. */
  /** Plays a one-shot and resolves when it ends. Never hangs: a missing clip, or one that fell back to a looping
   *  motion (e.g. 'unflip' → 'idle'), resolves after one pass, with a hard cap for anything else. */
  once(name: string, speed = 1): Promise<void> {
    return new Promise((res) => {
      let done = false;
      const fin = (): void => { if (!done) { done = true; res(); } };
      this.play(name, { speed, restart: true, onEnd: fin });
      const len = this.model ? this.mLen : this.clip ? this.clip.len / Math.max(0.01, speed) : 0;
      const looping = this.model ? this.mLoop : !!this.clip?.loop;
      void tw.wait(looping || !len ? Math.min(len || 0.4, 1.2) : len + 1.5).then(fin);
    });
  }

  setExpression(e: string): void {
    if (this.frames.size) { this.expression = e; return; }
    if (this.model) { this.expression = e; this.model.setEyes(e); return; }
    if (!this.faces.has(e)) e = this.faces.has('neutral') ? 'neutral' : [...this.faces.keys()][0];
    this.expression = e;
    for (const [k, f] of this.faces) f.visible = k === e;
  }

  showProp(name: string, v: boolean): void {
    if (this.frames.size) {
      if (this.worn.has(name) === v) return;
      if (v) this.worn.add(name); else this.worn.delete(name);
      this.wear();
      return;
    }
    const p = this.props.get(name); if (p) p.visible = v;
  }

  talk(on: boolean): void { this.talking = on; if (!on && this.mouth) this.mouth.visible = false; }

  /** Flip to face a direction with the paper-turn (edge shows mid-way). */
  face(dir: number, instant = false): void {
    const d = dir < 0 ? -1 : 1;
    if (d === this.facing || this.turning) return;
    this.facing = d;
    if (this.model) {
      const g = this.model.group, from = g.rotation.y, to = 0.95 * d;
      if (instant) g.rotation.y = to; else void tw.run(0.14, (k) => { g.rotation.y = from + (to - from) * k; });
      return;
    }
    const target = d * (this.frames.size ? 1 : this.rig.flip ?? 1); // the paintings all look to the right
    if (instant) { this.turn.scale.x = target; return; }
    this.turning = true;
    void tw.run(0.06, (k) => { this.turn.rotation.y = (Math.PI / 2) * k; }).then(() => {
      this.turn.scale.x = target;
      return tw.run(0.06, (k) => { this.turn.rotation.y = (Math.PI / 2) * (1 - k); });
    }).then(() => { this.turning = false; });
  }

  /** How high the figure reaches above its root, in world units. */
  get tall(): number { return this.rig.height * this.root.scale.y; }
  /** How wide the shadow at the feet is, in world units. */
  get stance(): number {
    const still = stillOf(this.id);
    if (!still) return Math.min(4.6, 0.8 + this.rig.height * 0.5);
    const a = asset(`plates/${still}`);
    return Math.min(a.w, a.h * 1.15) * (this.rig.height / a.h) * 0.92;
  }
  /** A soft shadow that goes along at the feet, for those who stay on the floor. */
  grounded(): this { const m = contact(this.stance, this.stance * 0.42); m.position.z = 0.05; this.root.add(m); return this; }

  joint(name: string): THREE.Group | undefined { return this.joints.get(name)?.group; }

  /** World-space position of a joint (for effects / UI anchors). */
  jointWorld(name: string, out = new THREE.Vector3()): THREE.Vector3 {
    const j = this.joints.get(name);
    if (!j && this.model) {
      const b = this.model.group.getObjectByName(name === 'head' ? 'head' : 'chest');
      if (b) return b.getWorldPosition(out);
      return this.root.getWorldPosition(out).add(new THREE.Vector3(0, this.rig.height * 0.6, 0));
    }
    return (j ? j.group : this.root).getWorldPosition(out);
  }

  update(dt: number): void {
    if (this.model) {
      this.model.update(dt);
      this.t += dt;
      if (!this.mLoop && this.onEnd && this.t >= this.mLen) { const cb = this.onEnd; this.onEnd = null; cb(); }
    }
    if (this.clip) {
      this.t += dt * this.speed;
      if (this.t >= this.clip.len) {
        if (this.clip.loop) this.t %= this.clip.len;
        else {
          this.t = this.clip.len;
          const cb = this.onEnd; this.onEnd = null;
          if (cb) cb();
        }
      }
      const t = this.t;
      for (const [name, j] of this.joints) {
        const tr = this.clip.tracks[name];
        const g = j.group;
        const rest = g.userData.rest ?? (g.userData.rest = g.position.clone());
        if (!tr) { g.rotation.z = 0; g.position.copy(rest); g.scale.set(1, 1, 1); continue; }
        const [r, dx, dy, sx, sy] = sample(tr, t);
        g.rotation.z = THREE.MathUtils.degToRad(r);
        g.position.set(rest.x + dx / PPU, rest.y - dy / PPU, rest.z);
        g.scale.set(sx, sy, 1);
      }
      const root = this.clip.tracks.root;
      if (root) {
        const [r, dx, dy, sx, sy] = sample(root, t);
        this.body.rotation.z = THREE.MathUtils.degToRad(r);
        this.body.position.set(dx / PPU, -dy / PPU, 0);
        this.body.scale.set(sx, sy, 1);
      } else { this.body.rotation.z = 0; this.body.position.set(0, 0, 0); this.body.scale.set(1, 1, 1); }
      if (this.blendT > 0) {
        this.blendT = Math.max(0, this.blendT - dt);
        const k = 1 - smooth(1 - this.blendT / Puppet.BLEND); // weight of the old pose
        for (const [g, [r, px, py, sx, sy]] of this.from) {
          g.rotation.z += (r - g.rotation.z) * k;
          g.position.x += (px - g.position.x) * k; g.position.y += (py - g.position.y) * k;
          g.scale.x += (sx - g.scale.x) * k; g.scale.y += (sy - g.scale.y) * k;
        }
      }
    }
    // secondary motion: lean (smoothed), squash spring, head nod while talking
    const x = this.root.position.x;
    const vx = this.lastX === null || dt <= 0 ? 0 : (x - this.lastX) / dt;
    this.lastX = x;
    const target = THREE.MathUtils.clamp(-vx * 0.012, -0.07, 0.07);
    this.leanA += (target - this.leanA) * Math.min(1, dt * 8);
    this.lean.rotation.z = this.leanA;
    this.sqV += (-170 * this.sq - 13 * this.sqV) * Math.min(dt, 0.05);
    this.sq = THREE.MathUtils.clamp(this.sq + this.sqV * Math.min(dt, 0.05), -0.25, 0.3);
    this.lean.scale.set(1 + this.sq * 0.55, 1 - this.sq, 1);
    this.age+=dt;
    if (this.frames.size) { this.dress(); this.breathe(dt, vx); return; }
    if(this.faces.has('blink')) {
      const tired=this.id==='tomo' && game.state.stats.vigor<=game.state.stats.vigorMax/4;
      const pose=({hurt:'hurt',ko:'sad',victory:'proud',ready:tired?'tired':'focus',
        stamp_windup:'focus',stamp_hit:'angry',surprise:'shock',defend:'focus',pena_strike:'angry',jump:'shock',shake:'confused',sleep:'blink'} as Record<string,string>)[this.clipName];
      const mood=this.talking ? this.expression : pose ?? (this.age%3.8<.13?'blink':tired && this.expression==='neutral'?'tired':this.expression);
      for(const [key,obj] of this.faces) obj.visible=key===mood;
      const idle=this.clipName==='idle';
      const tail=this.joints.get('scarf_tail')?.group;
      if(tail)tail.rotation.z+=Math.sin(this.age*(idle?3.4:9))*(idle?.05:.12);
      if(idle){
        const head=this.joints.get('head')?.group;
        if(head)head.rotation.z+=.038*Math.sin(this.age*1.85);
      }
    }
    if (this.talking) {
      this.headT += dt;
      const h = this.joints.get('head')?.group;
      if (h) h.rotation.z += Math.sin(this.headT * 8.5) * 0.045;
    }
    if (this.talking && this.mouth) {
      this.talkT += dt;
      if (this.talkT > 0.11) { this.talkT = 0; this.mouth.visible = !this.mouth.visible; }
    }
  }

  // ---------------------------------------------------------------- painted figures

  /** Puts another painting of the character on stage. */
  private show(pose: string): void {
    const q = this.frames.get(pose);
    if (!q || pose === this.pose) return;
    for (const f of this.frames.values()) f.g.visible = f === q;
    this.pose = pose;
    this.vida.uBox.value.copy(q.box);
    this.wear();
  }

  /** What Tomo wears and holds, pinned to the painting on stage. */
  private wear(): void {
    const q = this.frames.get(this.pose);
    if (!q || this.id !== 'tomo') return;
    for (const name of this.worn) {
      const key = `${name}@${this.pose}`;
      if (this.things.has(key)) continue;
      const m = peca(name, this.pose, this.vida, q.own);
      if (m) q.g.add(m);
      this.things.set(key, m);
    }
    for (const [key, m] of this.things) if (m) m.visible = this.worn.has(key.slice(0, key.indexOf('@')));
  }

  /** The painting for what the character is doing. */
  private act(dt: number): string {
    const c = this.clipName, still = this.frames.keys().next().value!;
    if (/^(walk|run)$/.test(c)) this.stride += dt * THREE.MathUtils.clamp(this.pace * 2.2, c === 'run' ? 9 : 5.5, 13);
    if (this.id === 'tomo') return /^(walk|run)$/.test(c) ? `run${Math.floor(this.stride) % 4}`
      : /hurt|shake|ko/.test(c) ? 'hurt' : /victory|draw|pena_windup/.test(c) ? 'victory'
      : /jump|fall|air/.test(c) ? 'jump' : /throw|pena_strike/.test(c) ? 'run1' : /hit|mash/.test(c) ? 'hit'
      : /wind|ready/.test(c) ? 'wind' : /land|defend/.test(c) ? 'land' : still;
    if (this.frames.size < 2) return still;
    if (this.id === 'rosinha') return c === 'sleep' ? 'rosinha-act' : still; // her other painting has the eyes closed
    const active = /wind|rage|charge|dive|attack|swing|pounce|spin|throw|draw|mash|glide|victory|splash|point|jump/.test(c);
    const step = STEPS.has(this.id) && /^(walk|run)$/.test(c) && Math.floor(this.stride * 0.55) % 2 === 1;
    return active || step ? `${this.id}-act` : still;
  }

  /** Paper life: breath, blinks, the mouth while talking, the head that follows and the sheet that bends. */
  private breathe(dt: number, vx: number): void {
    const z = this.root.position.z, vz = dt > 0 ? (z - this.lastZ) / dt : 0;
    this.lastZ = z;
    this.pace += (Math.min(9, Math.hypot(vx, vz)) - this.pace) * Math.min(1, dt * 10);
    this.show(this.act(dt));
    const c = this.clipName, q = this.frames.get(this.pose)!, moving = /^(walk|run)$/.test(c), still = /^(idle|talk|ready|sleep|read|happy)$/.test(c);
    const tired = this.id === 'tomo' && game.state.stats.vigor <= game.state.stats.vigorMax / 4;
    // the sheet lags behind when the figure sets off and swings past when it stops
    const target = THREE.MathUtils.clamp(-vx * this.facing * 0.006, -0.035, 0.035), d = Math.min(dt, 0.05);
    this.bendV += (90 * (target - this.bend) - 8 * this.bendV) * d;
    this.bend = THREE.MathUtils.clamp(this.bend + this.bendV * d, -0.08, 0.08);
    let nod = 0;
    if (this.talking) { this.headT += dt; nod = Math.sin(this.headT * 7.5) * 0.028 + Math.sin(this.headT * 3.1) * 0.018; }
    this.nod += (nod - this.nod) * Math.min(1, dt * 14);
    const flies = /^(andorinha|veu|rosinha)$/.test(this.id);
    this.vida.uLife.value.set(this.age * (tired ? 1.5 : 1), still ? (tired ? 0.011 : 0.0065) : 0.002, moving ? 0.012 : 0.0055, flies ? (moving ? 0.026 : 0.009) : 0);
    // a figure with one painting walks like a paper doll: rocking from foot to foot, a small hop in each step
    const rock = moving && !flies && this.id !== 'tomo' && !STEPS.has(this.id) ? Math.sin(this.stride * 1.25) : 0;
    this.rock += (rock - this.rock) * Math.min(1, dt * 14);
    this.lean.rotation.z = this.leanA + this.rock * 0.08;
    this.lean.position.y = Math.abs(this.rock) * 0.035 * this.rig.height;
    this.vida.uMove.value.set(this.nod, this.bend, this.talking ? Math.sin(this.headT * 15) * 0.006 : 0, 0);
    // eyes
    this.eyeT -= dt;
    if (this.eyeT < -0.12) this.eyeT = Math.random() < 0.18 ? 0.16 : 1.7 + Math.random() * 3.6;
    const mood = this.talking ? this.expression
      : /hurt|ko|grounded/.test(c) ? 'hurt' : c === 'sleep' ? 'sleep' : c === 'surprise' ? 'shock' : /victory|happy/.test(c) ? 'happy' : tired && this.expression === 'neutral' ? 'tired' : this.expression;
    let n = faceFor(mood);
    if (mood === 'happy' && this.talking && this.age % 3.4 > 1.5) n = -1; // smiling eyes now and then, not all along the sentence
    if (this.eyeT < 0 && n !== 1 && n !== 4) n = 0;
    cell(q.face, n);
    // mouth: a new shape about ten times a second
    if (this.talking) {
      this.mouthT -= dt;
      if (this.mouthT <= 0) { this.mouthT = 0.075 + Math.random() * 0.05; const last = q.mouth?.visible ? 1 : 0; cell(q.mouth, last && Math.random() < 0.55 ? -1 : Math.random() < 0.55 ? 1 : 0); }
    } else cell(q.mouth, -1);
  }

  dispose(): void {
    this.root.removeFromParent();
    for (const q of this.frames.values()) for (const m of q.own) m.dispose();
  }
}
