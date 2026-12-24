import * as THREE from 'three';
import type { RelayData } from '../rules/relay';

export function createArena({ halfWidth, halfDepth }: RelayData['arena']): THREE.Group {
  const arena = new THREE.Group();
  const floorTexture = createFloorTexture();
  floorTexture.wrapS = THREE.RepeatWrapping;
  floorTexture.wrapT = THREE.RepeatWrapping;
  floorTexture.repeat.set(halfWidth / 2, halfDepth / 2);

  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(halfWidth * 2, halfDepth * 2, 1, 1),
    new THREE.MeshStandardMaterial({
      color: '#2a2c25',
      map: floorTexture,
      roughness: 0.72,
      metalness: 0.02,
    }),
  );
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  arena.add(floor);

  const railMaterial = new THREE.MeshStandardMaterial({
    color: '#d94f35',
    roughness: 0.52,
    metalness: 0.08,
  });
  const longRailGeometry = new THREE.BoxGeometry(halfWidth * 2 + 1, 0.55, 0.42);
  const shortRailGeometry = new THREE.BoxGeometry(0.42, 0.55, halfDepth * 2 + 1);
  const rails = [
    new THREE.Mesh(longRailGeometry, railMaterial),
    new THREE.Mesh(longRailGeometry, railMaterial),
    new THREE.Mesh(shortRailGeometry, railMaterial),
    new THREE.Mesh(shortRailGeometry, railMaterial),
  ];
  rails[0].position.set(0, 0.28, -halfDepth - 0.24);
  rails[1].position.set(0, 0.28, halfDepth + 0.24);
  rails[2].position.set(-halfWidth - 0.24, 0.28, 0);
  rails[3].position.set(halfWidth + 0.24, 0.28, 0);
  for (const rail of rails) {
    rail.castShadow = true;
    rail.receiveShadow = true;
    arena.add(rail);
  }

  const centerMarker = new THREE.Mesh(
    new THREE.RingGeometry(0.68, 0.72, 48),
    new THREE.MeshBasicMaterial({ color: '#f5ba49' }),
  );
  centerMarker.rotation.x = -Math.PI / 2;
  centerMarker.position.y = 0.018;
  arena.add(centerMarker);

  return arena;
}

function createFloorTexture(): THREE.CanvasTexture {
  const size = 256;
  const textureCanvas = document.createElement('canvas');
  textureCanvas.width = size;
  textureCanvas.height = size;
  const context = textureCanvas.getContext('2d');
  if (!context) throw new Error('Could not create floor texture context.');

  context.fillStyle = '#282a24';
  context.fillRect(0, 0, size, size);
  context.strokeStyle = 'rgba(246, 241, 223, 0.08)';
  context.lineWidth = 1;
  for (let i = 0; i <= size; i += 32) {
    context.beginPath();
    context.moveTo(i, 0);
    context.lineTo(i, size);
    context.moveTo(0, i);
    context.lineTo(size, i);
    context.stroke();
  }
  context.strokeStyle = 'rgba(245, 186, 73, 0.24)';
  context.lineWidth = 2;
  context.strokeRect(8, 8, size - 16, size - 16);

  const texture = new THREE.CanvasTexture(textureCanvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}
