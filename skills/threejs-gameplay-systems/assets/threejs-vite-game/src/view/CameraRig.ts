import * as THREE from 'three';

export class CameraRig {
  private readonly offset = new THREE.Vector3(0, 9.5, 9.5);
  private readonly aim = new THREE.Vector3(0, 0.35, -1.2);
  private readonly desiredPosition = new THREE.Vector3();
  private readonly lookTarget = new THREE.Vector3();

  constructor(private readonly camera: THREE.PerspectiveCamera) {}

  snapTo(target: THREE.Vector3): void {
    this.follow(target, 1);
  }

  update(delta: number, target: THREE.Vector3, lag: number): void {
    this.follow(target, 1 - Math.exp(-delta / Math.max(0.001, lag)));
  }

  private follow(target: THREE.Vector3, factor: number): void {
    this.desiredPosition.copy(target).add(this.offset);
    this.camera.position.lerp(this.desiredPosition, factor);
    this.lookTarget.copy(target).add(this.aim);
    this.camera.lookAt(this.lookTarget);
  }
}
