import * as THREE from 'three';
import type { RelayData, RelayRun } from '../rules/relay';
import { disposeObject3D } from '../utils/dispose';
import { createArena } from './Arena';
import { CameraRig } from './CameraRig';
import { Pickup } from './Pickup';
import { Player } from './Player';
import { createRenderer, resizeRenderer } from './Renderer';

export type Motion = Pick<RelayRun, 'x' | 'z' | 'vx' | 'vz'>;

export type Frame = {
  previous: Motion;
  run: RelayRun;
  blend: number;
  seconds: number;
  reducedMotion: boolean;
  still: boolean;
};

// Draws the rules state. Nothing here may change it.
export class GameView {
  readonly tuning = { cameraLag: 0.16, exposure: 1.05, maxDpr: 2 };

  private readonly renderer: THREE.WebGLRenderer;
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.PerspectiveCamera(48, 1, 0.1, 80);
  private readonly cameraRig = new CameraRig(this.camera);
  private readonly player = new Player();
  private readonly pickups: Pickup[];
  private readonly size = { width: 0, height: 0 };
  private readonly resizeObserver = new ResizeObserver(() => this.readSize());
  private time = 0;

  constructor(
    private readonly canvas: HTMLCanvasElement,
    data: RelayData,
  ) {
    this.renderer = createRenderer(canvas);
    this.pickups = data.relays.map(({ x, z }, index) => new Pickup(index, x, z));
    this.createScene(data);
    this.cameraRig.snapTo(this.player.group.position);
    this.readSize();
    this.resizeObserver.observe(canvas);
  }

  draw({ previous, run, blend, seconds, reducedMotion, still }: Frame): void {
    this.time += seconds;
    const time = still ? 0 : this.time;
    const { lerp } = THREE.MathUtils;
    this.player.draw(
      lerp(previous.x, run.x, blend),
      lerp(previous.z, run.z, blend),
      lerp(previous.vx, run.vx, blend),
      lerp(previous.vz, run.vz, blend),
      reducedMotion ? 0 : time,
    );
    this.pickups.forEach((pickup, index) => pickup.draw(run.collected[index], time));
    this.cameraRig.update(seconds, this.player.group.position, this.tuning.cameraLag);

    this.renderer.toneMappingExposure = this.tuning.exposure;
    resizeRenderer(this.renderer, this.camera, this.size, this.tuning.maxDpr);
    this.renderer.render(this.scene, this.camera);
  }

  // Ambient animation and the camera start over with the run.
  restart(run: RelayRun, random: () => number): void {
    this.time = 0;
    this.player.faceForward();
    this.player.group.position.set(run.x, 0, run.z);
    for (const pickup of this.pickups) pickup.restAngle = random() * Math.PI * 2;
    this.cameraRig.snapTo(this.player.group.position);
  }

  diagnostics() {
    const { render, memory } = this.renderer.info;
    return {
      playerHeight: this.player.group.position.y,
      renderer: {
        calls: render.calls,
        triangles: render.triangles,
        geometries: memory.geometries,
        textures: memory.textures,
      },
      canvas: {
        clientWidth: this.size.width,
        clientHeight: this.size.height,
        width: this.canvas.width,
        height: this.canvas.height,
        dpr: this.renderer.getPixelRatio(),
      },
    };
  }

  dispose(): void {
    this.resizeObserver.disconnect();
    disposeObject3D(this.scene);
    this.renderer.dispose();
  }

  // Reading layout is slow, so it happens when the canvas changes, not per frame.
  private readSize(): void {
    this.size.width = this.canvas.clientWidth;
    this.size.height = this.canvas.clientHeight;
  }

  private createScene(data: RelayData): void {
    this.scene.background = new THREE.Color('#151713');
    this.scene.fog = new THREE.Fog('#151713', 20, 44);
    this.scene.add(new THREE.HemisphereLight('#f6f1df', '#2b322d', 1.7));

    const sun = new THREE.DirectionalLight('#fff1bf', 2.6);
    sun.position.set(-5, 9, 6);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.camera.near = 0.5;
    sun.shadow.camera.far = 30;
    sun.shadow.camera.left = -14;
    sun.shadow.camera.right = 14;
    sun.shadow.camera.top = 12;
    sun.shadow.camera.bottom = -12;
    this.scene.add(sun);

    this.scene.add(createArena(data.arena));
    this.scene.add(this.player.group);
    for (const pickup of this.pickups) this.scene.add(pickup.group);
  }
}
