"""Check the packaged Three.js VFX kit by numbers inside a newly created game."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "skills/threejs-aaa-vfx-builder/assets/vfx-kit"
CREATE = ROOT / "skills/threejs-gameplay-systems/scripts/create_threejs_game.py"

# Both cameras stand on the z axis at this height and look along -z.
CAMERA_Z = 10
EFFECT_DEPTH = 4
WALL_DEPTHS = (4.25, 5.5, 30)

PROBE = r"""
import * as THREE from 'three';
import * as vfx from './vfx';

const CAMERA_Z = %(camera_z)s;
const EFFECT_DEPTH = %(effect_depth)s;
const WALL_DEPTHS: number[] = %(wall_depths)s;

const renderer = new THREE.WebGLRenderer();
renderer.setClearColor(0x000000, 0);
const atlas = vfx.createVfxTextureAtlas(true);

function floatTarget(size: number): THREE.WebGLRenderTarget {
  return new THREE.WebGLRenderTarget(size, size, { type: THREE.FloatType });
}

function readPixels(scene: THREE.Scene, camera: THREE.Camera, size: number): Float32Array {
  const target = floatTarget(size);
  const pixels = new Float32Array(size * size * 4);
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, camera);
  renderer.readRenderTargetPixels(target, 0, 0, size, size, pixels);
  renderer.setRenderTarget(null);
  target.dispose();
  return pixels;
}

function winding(geometry: THREE.BufferGeometry, front: (centre: THREE.Vector3) => THREE.Vector3) {
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const index = geometry.getIndex();
  const corner = (i: number) => (index ? index.getX(i) : i);
  const count = index ? index.count : position.count;
  const triangle = new THREE.Triangle();
  const face = new THREE.Vector3();
  const centre = new THREE.Vector3();
  const shading = new THREE.Vector3();
  const result = { faces: 0, towardsFront: 0, corners: 0, agreeWithNormal: 0 };
  for (let i = 0; i < count; i += 3) {
    const corners = [corner(i), corner(i + 1), corner(i + 2)];
    triangle.setFromAttributeAndIndices(position, corners[0], corners[1], corners[2]);
    if (triangle.getArea() < 1e-8) continue;
    triangle.getNormal(face);
    triangle.getMidpoint(centre);
    result.faces += 1;
    if (front(centre).dot(face) > 0) result.towardsFront += 1;
    if (!normal) continue;
    for (const vertex of corners) {
      result.corners += 1;
      if (shading.fromBufferAttribute(normal, vertex).dot(face) > 0) result.agreeWithNormal += 1;
    }
  }
  return result;
}

const towards = (x: number, y: number, z: number) => () => new THREE.Vector3(x, y, z);
const outwards = (centre: THREE.Vector3) => centre.clone();
const cameraPos = new THREE.Vector3(0, 1, 8);
const towardsCamera = (centre: THREE.Vector3) => cameraPos.clone().sub(centre);

function lightning(): THREE.BufferGeometry {
  const strip = vfx.createLightningStrip(20, new THREE.MeshBasicMaterial());
  strip.update(new THREE.Vector3(-2, 0, 0), new THREE.Vector3(2, 0.5, 0), { cameraPos, jitter: 0.03 });
  return strip.mesh.geometry;
}

function trail(): THREE.BufferGeometry {
  const strip = vfx.createRibbonTrail(12, new THREE.MeshBasicMaterial());
  for (let i = 0; i < 12; i += 1) {
    strip.push(new THREE.Vector3(Math.cos(i * 0.2), Math.sin(i * 0.2), 0), cameraPos);
  }
  return strip.mesh.geometry;
}

const THETA_SEGMENTS = 48;

// Every row starts and ends on the seam.
function ringGap(geometry: THREE.BufferGeometry, name: string): number {
  const attribute = geometry.getAttribute(name);
  const first = new THREE.Vector3();
  const last = new THREE.Vector3();
  let gap = 0;
  for (let row = 0; row < attribute.count; row += THETA_SEGMENTS + 1) {
    first.fromBufferAttribute(attribute, row);
    last.fromBufferAttribute(attribute, row + THETA_SEGMENTS);
    gap = Math.max(gap, first.distanceTo(last));
  }
  return gap;
}

// Seen from above, the seam lies along +x, between the two middle pixel rows.
function vortexSeam(options: vfx.GroundVortexOptions) {
  const size = 512;
  const scene = new THREE.Scene();
  const material = vfx.createGroundVortexMaterial(atlas.noise, options);
  material.uniforms.uTime.value = 0.4;
  scene.add(new THREE.Mesh(vfx.createPolarRingGeometry(0.2, 1), material));
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 10);
  camera.position.y = 5;
  camera.up.set(0, 0, -1);
  camera.lookAt(0, 0, 0);
  const pixels = readPixels(scene, camera, size);
  const step = (row: number) => {
    let sum = 0;
    let samples = 0;
    for (let x = Math.round(size * 0.62); x < size * 0.97; x += 1) {
      for (let channel = 0; channel < 3; channel += 1) {
        const at = (row * size + x) * 4 + channel;
        sum += Math.abs(pixels[at + size * 4] - pixels[at]);
        samples += 1;
      }
    }
    return sum / samples;
  };
  const seam = size / 2 - 1;
  let neighbour = 0;
  for (let offset = 1; offset <= 8; offset += 1) {
    neighbour = Math.max(neighbour, step(seam - offset), step(seam + offset));
  }
  return { seam: step(seam), neighbour };
}

const perspective = new THREE.PerspectiveCamera(50, 1, 0.1, 160);
const orthographic = new THREE.OrthographicCamera(-4, 4, 4, -4, 1, 60);
const cameras = [perspective, orthographic, perspective];
for (const camera of cameras) {
  camera.position.z = CAMERA_Z;
  camera.updateMatrixWorld();
}

// One material and one set of shared uniforms, made for the first camera, serve every camera.
function depths() {
  const size = 8;
  const opaque = new THREE.WebGLRenderTarget(size, size);
  opaque.depthTexture = new THREE.DepthTexture(size, size, THREE.FloatType);
  const material = new THREE.ShaderMaterial({
    uniforms: {
      ...vfx.makeDepthUniforms({
        tDepth: { value: opaque.depthTexture },
        uResolution: { value: new THREE.Vector2(size, size) },
        uCameraNear: { value: perspective.near },
        uCameraFar: { value: perspective.far },
        uHasDepth: { value: 1 },
      }),
    },
    vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `${vfx.DEPTH_FADE_GLSL}
      void main() { gl_FragColor = vec4(linearizeSceneDepth(gl_FragCoord.z), getSceneDepthDiff(), 0.0, 1.0); }`,
  });
  const scene = new THREE.Scene();
  const plane = new THREE.PlaneGeometry(200, 200);
  const wall = new THREE.Mesh(plane, new THREE.MeshBasicMaterial());
  const effect = new THREE.Mesh(plane, material);
  effect.position.z = CAMERA_Z - EFFECT_DEPTH;
  scene.add(wall, effect);
  return cameras.flatMap((camera) => WALL_DEPTHS.map((depth) => {
    wall.position.z = CAMERA_Z - depth;
    effect.visible = false;
    renderer.setRenderTarget(opaque);
    renderer.clear();
    renderer.render(scene, camera);
    effect.visible = true;
    const pixels = readPixels(scene, camera, size);
    return { camera: camera.type, wall: depth, fragment: pixels[0], gap: pixels[1] };
  }));
}

function impactTargets() {
  const pass = vfx.createImpactPostPass();
  return cameras.map((camera) => {
    const ahead = vfx.setImpactTargetWorldPos(pass, new THREE.Vector3(1, 0, CAMERA_Z - 5), camera);
    const u = (pass.uniforms.uTargetUV.value as THREE.Vector2).x;
    const behind = vfx.setImpactTargetWorldPos(pass, new THREE.Vector3(1, 0, CAMERA_Z + 5), camera);
    return { camera: camera.type, ahead, behind, u };
  });
}

const cupped = vfx.createPolarRingGeometry(0.2, 1, THETA_SEGMENTS, 6, 0.8);
const dome = vfx.createEnergyDomeGeometry(2, THETA_SEGMENTS, 12);

Object.assign(window, {
  vfxProbe: {
    winding: {
      disc: winding(vfx.createPolarRingGeometry(0, 1), towards(0, 1, 0)),
      cupped: winding(cupped, towards(0, 1, 0)),
      arc: winding(vfx.createArcRibbonGeometry(), towards(0, 1, 0)),
      muzzle: winding(vfx.createMuzzleRingGeometry(), towards(0, 0, 1)),
      dome: winding(dome, outwards),
      beam: winding(vfx.createBeamGeometry(), (centre) => centre.clone().setZ(0)),
      helix: winding(vfx.createBeamHelixGeometry(), towards(0, 0, -1)),
      shard: winding(vfx.createShardGeometry(), outwards),
      debris: winding(vfx.createDebrisChunkGeometry(), outwards),
      lightning: winding(lightning(), towardsCamera),
      trail: winding(trail(), towardsCamera),
    },
    ringGaps: {
      cuppedPosition: ringGap(cupped, 'position'),
      cuppedNormal: ringGap(cupped, 'normal'),
      domePosition: ringGap(dome, 'position'),
      domeNormal: ringGap(dome, 'normal'),
    },
    vortexSeams: {
      default: vortexSeam({}),
      flowmap: vortexSeam({ flowTex: atlas.flowmap }),
      fractional: vortexSeam({ noiseScaleU: 2.4 }),
    },
    depths: depths(),
    impactTargets: impactTargets(),
  },
});
"""

RUN = r"""
import { chromium } from '@playwright/test';

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.stack));
  page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
  await page.route('http://vfx.test/**', (route) =>
    route.fulfill({ path: `dist${new URL(route.request().url()).pathname}` }));
  await page.goto('http://vfx.test/index.html');
  const probe = await page.evaluate(() => window.vfxProbe);
  if (errors.length || !probe) throw new Error(errors.join('\n') || 'The probe did not finish');
  console.log(JSON.stringify(probe));
} finally {
  await browser.close();
}
"""


@unittest.skipUnless(os.environ.get("GAMEPLAY_WEB") == "1", "opt in to npm ci and Chromium")
class VfxKitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="vfx kit ")
        cls.addClassCleanup(temp.cleanup)
        cls.game = Path(temp.name) / "game"
        subprocess.run([sys.executable, "-B", CREATE, cls.game], check=True, capture_output=True)
        cls.run_tool("npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund")
        shutil.copytree(KIT, cls.game / "src/vfx")
        probe = PROBE % {"camera_z": CAMERA_Z, "effect_depth": EFFECT_DEPTH, "wall_depths": list(WALL_DEPTHS)}
        (cls.game / "src/vfx-probe.ts").write_text(probe, encoding="utf-8")
        (cls.game / "vfx-probe.mjs").write_text(RUN, encoding="utf-8")
        (cls.game / "index.html").write_text(
            '<!doctype html><link rel="icon" href="data:,">'
            '<script type="module" src="/src/vfx-probe.ts"></script>', encoding="utf-8")
        # The project's own compiler settings, without its game code.
        (cls.game / "tsconfig.vfx.json").write_text(json.dumps(
            {"extends": "./tsconfig.json", "include": ["src/vfx", "src/vfx-probe.ts"]}), encoding="utf-8")
        cls.run_tool("npm", "exec", "--", "vite", "build")
        cls.probe = json.loads(cls.run_tool("node", "vfx-probe.mjs"))

    @classmethod
    def run_tool(cls, name, *args):
        run = subprocess.run([shutil.which(name), *args], cwd=cls.game, capture_output=True,
                             encoding="utf-8", errors="replace", timeout=180)
        if run.returncode:
            raise AssertionError(f"{name} {' '.join(args)} failed\n{run.stdout}{run.stderr}")
        return run.stdout

    def test_strict_types(self):
        settings = json.loads(self.run_tool("npm", "exec", "--", "tsc", "-p", "tsconfig.vfx.json", "--showConfig"))
        self.assertIs(settings["compilerOptions"]["strict"], True)
        self.assertIn("./src/vfx/index.ts", settings["files"])
        self.run_tool("npm", "exec", "--", "tsc", "-p", "tsconfig.vfx.json")

    def test_triangles_face_the_documented_front(self):
        for name, seen in self.probe["winding"].items():
            with self.subTest(builder=name):
                self.assertGreater(seen["faces"], 0)
                self.assertEqual(seen["towardsFront"], seen["faces"])
                self.assertEqual(seen["agreeWithNormal"], seen["corners"])

    def test_closed_rings_join_without_a_step(self):
        for name, gap in self.probe["ringGaps"].items():
            with self.subTest(attribute=name):
                self.assertLess(gap, 1e-6)
        for name, seen in self.probe["vortexSeams"].items():
            with self.subTest(vortex=name):
                self.assertGreater(seen["neighbour"], 0)
                self.assertLess(seen["seam"], seen["neighbour"] * 1.5)

    def test_depth_is_linear_for_both_cameras(self):
        samples = self.probe["depths"]
        self.assertEqual([sample["camera"] for sample in samples[::len(WALL_DEPTHS)]],
                         ["PerspectiveCamera", "OrthographicCamera", "PerspectiveCamera"])
        for sample in samples:
            with self.subTest(camera=sample["camera"], wall=sample["wall"]):
                self.assertAlmostEqual(sample["fragment"], EFFECT_DEPTH, delta=0.01)
                self.assertAlmostEqual(sample["gap"], sample["wall"] - EFFECT_DEPTH, delta=0.01)

    def test_impact_target_behind_either_camera_is_rejected(self):
        for target in self.probe["impactTargets"]:
            with self.subTest(camera=target["camera"]):
                self.assertTrue(target["ahead"])
                self.assertGreater(target["u"], 0.5)
                self.assertFalse(target["behind"])


if __name__ == "__main__":
    unittest.main()
