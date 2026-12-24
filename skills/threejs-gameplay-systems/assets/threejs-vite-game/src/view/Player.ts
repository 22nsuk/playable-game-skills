import * as THREE from 'three';

export class Player {
  readonly group = new THREE.Group();

  constructor() {
    const body = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.38, 0.58, 6, 12),
      new THREE.MeshStandardMaterial({ color: '#f5ba49', roughness: 0.48, metalness: 0.12 }),
    );
    body.castShadow = true;
    body.receiveShadow = true;
    body.position.y = 0.68;
    this.group.add(body);

    const nose = new THREE.Mesh(
      new THREE.ConeGeometry(0.22, 0.5, 4),
      new THREE.MeshStandardMaterial({
        color: '#48baa7',
        roughness: 0.32,
        metalness: 0.18,
        emissive: '#123f39',
        emissiveIntensity: 0.35,
      }),
    );
    nose.castShadow = true;
    nose.position.set(0, 0.68, -0.58);
    nose.rotation.x = -Math.PI / 2;
    this.group.add(nose);
  }

  draw(x: number, z: number, vx: number, vz: number, bobTime: number): void {
    const speed = Math.hypot(vx, vz);
    this.group.position.set(x, 0.06 + Math.sin(bobTime * 9) * Math.min(speed / 40, 0.08), z);
    // The model looks along -z when it is not turned.
    if (speed > 0.03) this.group.rotation.y = Math.atan2(-vx, -vz);
  }

  faceForward(): void {
    this.group.rotation.y = 0;
  }
}
