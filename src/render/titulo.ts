/** Behind the menus of the title: the closed Atlas lying in the Vila, Tomo waiting on its cover. To play, it opens and he dives in. */
import * as THREE from 'three';
import { View } from './view';
import { Livro } from './livro';
import { Puppet } from './puppet';
import { tw } from '../core/tween';
import { sfx } from '../core/audio';

const FOV = 34, REST = { p: new THREE.Vector3(-1, 6.3, 13.3), l: new THREE.Vector3(-1, 1, -0.4) };
const COVER = 0.37;     // height of the closed book

export class Titulo {
  readonly scene = new THREE.Scene();
  private livro: Livro;
  private tomo = new Puppet('tomo');
  private ros = new Puppet('rosinha');
  private look = REST.l.clone();
  private t = 0;
  private opening = false;

  constructor(private view: View, lite: boolean) {
    this.livro = new Livro('vila', { here: 'largo', aspect: view.camera.aspect, lite });
    this.livro.fold(1, 1);
    for (const o of this.livro.pops) if (o.position.x < 0) o.visible = false;      // the cover lies on that side
    this.scene.background = new THREE.Color(this.livro.mood.back ?? '#8fc4e4');
    View.light(this.scene, this.livro.mood, 12);
    this.scene.add(this.livro.group, this.tomo.root, this.ros.root);
    this.tomo.root.position.set(-5.5, COVER, 2.7); this.tomo.play('idle');
    this.ros.root.scale.setScalar(0.62); this.ros.root.position.set(-6.9, COVER + 1.5, 2.2);
    this.aim(REST.p, REST.l);
  }

  private aim(p: THREE.Vector3, l: THREE.Vector3): void {
    const c = this.view.camera;
    if (c.fov !== FOV) { c.fov = FOV; c.updateProjectionMatrix(); }
    c.position.copy(p); c.lookAt(this.look.copy(l));
  }

  update(dt: number): void {
    this.t += dt;
    this.tomo.update(dt); this.ros.update(dt);
    this.livro.update(dt, this.view.camera.position, this.tomo.root.position);
    if (!this.opening) {
      this.ros.root.position.y = COVER + 1.5 + Math.sin(this.t * 2.1) * 0.12;
      this.aim(REST.p.clone().add(new THREE.Vector3(Math.sin(this.t * 0.25) * 0.35, Math.sin(this.t * 0.19) * 0.12, 0)), REST.l);
    }
  }

  /** The book opens on the pages of `stage` and Tomo jumps into them. */
  async open(stage: string): Promise<void> {
    this.opening = true;
    const run = (d: number, f: (k: number) => void, e: Parameters<typeof tw.run>[2] = 'inOutCubic'): Promise<void> => tw.run(d, f, e, 'ui');
    const go = (d: number, p: THREE.Vector3, l: THREE.Vector3, e: Parameters<typeof tw.run>[2] = 'inOutCubic'): Promise<void> => {
      const p0 = this.view.camera.position.clone(), l0 = this.look.clone();
      return run(d, (k) => this.aim(new THREE.Vector3().lerpVectors(p0, p, k), new THREE.Vector3().lerpVectors(l0, l, k)), e);
    };
    const r = this.tomo.root, x0 = r.position.x;
    await this.livro.show(stage);
    sfx('pulo'); this.tomo.play('jump', { restart: true });
    void run(0.42, (k) => { r.position.y = COVER + 9.4 * k; this.ros.root.position.y = COVER + 1.5 + 8 * k; }, 'outQuad');
    await tw.wait(0.16, 'ui');
    sfx('livro_abre');
    const cam = go(1.15, new THREE.Vector3(-0.6, 9.6, 8.2), new THREE.Vector3(-0.6, 0, 0));
    await run(0.62, (k) => this.livro.fold(1 - k, 1));
    sfx('pagina');
    await run(0.42, (k) => this.livro.fold(0, 1 - k), 'outCubic');
    await cam;
    this.tomo.play('fall', { restart: true });
    const x1 = -3.4;
    r.position.set(x0, 9.8, 0.6);
    void go(0.7, new THREE.Vector3(x1, 3.6, 4.4), new THREE.Vector3(x1, 0.2, 0.2), 'inCubic');
    await run(0.55, (k) => { r.position.set(x0 + (x1 - x0) * k, 9.8 * (1 - k * k), 0.6); r.scale.setScalar(1 - 0.55 * k); }, 'linear');
    this.tomo.squash(0.35); sfx('aterrissa');
    await tw.wait(0.14, 'ui');
  }

  dispose(): void { this.tomo.dispose(); this.ros.dispose(); this.livro.dispose(); }
}
