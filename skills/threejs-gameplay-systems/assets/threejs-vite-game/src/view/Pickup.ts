import * as THREE from 'three';

export class Pickup {
  readonly group = new THREE.Group();
  restAngle = 0;
  private readonly core: THREE.Mesh;

  constructor(
    private readonly index: number,
    x: number,
    z: number,
  ) {
    this.core = new THREE.Mesh(
      new THREE.IcosahedronGeometry(0.42, 1),
      new THREE.MeshStandardMaterial({
        color: '#48baa7',
        emissive: '#0f5249',
        emissiveIntensity: 0.8,
        roughness: 0.28,
        metalness: 0.1,
      }),
    );
    this.core.castShadow = true;
    this.group.add(this.core);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(0.58, 0.028, 8, 32),
      new THREE.MeshBasicMaterial({ color: '#f6f1df' }),
    );
    ring.rotation.x = Math.PI / 2;
    this.group.add(ring);
    this.group.position.set(x, 0, z);
  }

  draw(collected: boolean, time: number): void {
    this.group.visible = !collected;
    this.group.position.y = 0.78 + Math.sin(time * 2.6 + this.index) * 0.16;
    this.group.rotation.y = this.restAngle + time * 1.8;
    this.core.rotation.x = -time * 1.2;
  }
}
