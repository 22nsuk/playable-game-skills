#!/usr/bin/env node
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { existsSync, lstatSync, readlinkSync, realpathSync, statSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

// Starting-point render budgets (see threejs-aaa-graphics-builder
// references/technical-art.md). Over-budget rows are reported, not fatal.
const RENDER_BUDGETS = {
  desktop: { calls: 300, triangles: 750_000, geometries: 300, textures: 60 },
  mobile: { calls: 150, triangles: 300_000, geometries: 200, textures: 40 },
};

// Browser errors kept per report: unique messages, truncated. Totals are always counted.
const MAX_ERRORS = 20;
const MAX_ERROR_LENGTH = 500;

const USAGE =
  'Usage: inspect-threejs-canvas.mjs [--url URL] [--out DIR] [--mobile] [--wait MS] [--state NAME] [--seed N] [--run-id ID] [--json]\n' +
  '       inspect-threejs-canvas.mjs --manifest artifacts/evidence.json [--url URL] [--seed N] [--wait MS] [--json]\n' +
  '  --manifest captures every declared viewport/state in one browser, writing each report to its declared path.\n' +
  '  Prints one summary line per capture; full reports are written to disk. --json prints the full reports instead.\n' +
  '  --wait defaults to 0ms for named states (already frozen) and 750ms for current-view captures.\n' +
  '  --state requires setState(NAME) to return or resolve {state: NAME}; unknown states must throw.\n' +
  '  Named captures also require setPausedForScreenshot: stop simulation immediately, keep rendering.\n' +
  '  --seed requires a seed(N) hook; both hooks are awaited before capture.\n' +
  '  Preparation, including --wait, hooks, fonts and render frames, has a 10000ms deadline.\n' +
  '  State names and run IDs use 1-128 letters, digits, dots, underscores or hyphens, starting with a letter or digit.';

function validateIdentifier(value, flag) {
  if (typeof value !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(value)) {
    throw new Error(`${flag} must be a safe 1-128 character identifier starting with a letter or digit`);
  }
}

export function parseArgs(argv) {
  const args = {
    url: 'http://127.0.0.1:5188',
    out: 'artifacts/canvas-inspection',
    mobile: false,
    wait: null,
    state: null,
    seed: undefined,
    runId: null,
    manifest: null,
    json: false,
    help: false,
  };
  const singleCaptureFlags = [];

  for (let i = 0; i < argv.length; i += 1) {
    const value = argv[i];
    const takeValue = () => {
      const next = argv[++i];
      if (typeof next !== 'string' || !next.trim() || next.startsWith('--')) {
        throw new Error(`Missing value for ${value}`);
      }
      return next;
    };
    if (value === '--url') args.url = takeValue();
    else if (value === '--out') { args.out = takeValue(); singleCaptureFlags.push(value); }
    else if (value === '--mobile') { args.mobile = true; singleCaptureFlags.push(value); }
    else if (value === '--wait') args.wait = Number(takeValue());
    else if (value === '--state') { args.state = takeValue(); singleCaptureFlags.push(value); }
    else if (value === '--seed') args.seed = Number(takeValue());
    else if (value === '--run-id') { args.runId = takeValue(); singleCaptureFlags.push(value); }
    else if (value === '--manifest') args.manifest = takeValue();
    else if (value === '--json') args.json = true;
    else if (value === '-h' || value === '--help') args.help = true;
    else {
      throw new Error(`Unknown argument: ${value}`);
    }
  }

  if (args.state !== null) validateIdentifier(args.state, '--state');
  if (args.runId !== null) validateIdentifier(args.runId, '--run-id');
  if (args.seed !== undefined && !Number.isSafeInteger(args.seed)) {
    throw new Error('--seed must be a safe integer');
  }
  if (args.wait !== null && (!Number.isFinite(args.wait) || args.wait < 0 || args.wait > 2_147_483_647)) {
    throw new Error('--wait must be finite non-negative milliseconds within the timer range');
  }
  if (!['http:', 'https:'].includes(new URL(args.url).protocol)) {
    throw new Error('--url must use http or https');
  }
  if (args.manifest !== null && singleCaptureFlags.length > 0) {
    throw new Error(`--manifest declares each capture; remove ${singleCaptureFlags.join(', ')}`);
  }

  return args;
}

// Named states are frozen before settling, so they need no extra wait by default.
export function settleWait(wait, state) {
  return wait ?? (state ? 0 : 750);
}

// Where a write would land. Links count even when the file does not exist yet.
function outputLocation(file) {
  try {
    return realpathSync.native(file);
  } catch (error) {
    if (error.code === 'ELOOP') throw error;
  }
  const parent = path.dirname(file);
  if (parent === file) return path.resolve(file);
  const location = path.join(outputLocation(parent), path.basename(file));
  if (!lstatSync(location, { throwIfNoEntry: false })?.isSymbolicLink()) return location;
  const target = readlinkSync(location);
  return outputLocation(path.isAbsolute(target) ? target : `${path.dirname(location)}/${target}`);
}

export function readManifestCaptures(manifest, url) {
  if (!manifest || typeof manifest !== 'object' || Array.isArray(manifest)) {
    throw new Error('manifest must be a JSON object');
  }
  if (typeof manifest.runId !== 'string' || !manifest.runId.trim()) throw new Error('manifest requires a runId');
  validateIdentifier(manifest.runId, 'manifest runId');
  if ('targetUrl' in manifest && (!manifest.targetUrl || manifest.targetUrl !== url)) {
    throw new Error('manifest targetUrl must match --url exactly');
  }
  if (!Array.isArray(manifest.captures) || manifest.captures.length === 0) {
    throw new Error('manifest requires a nonempty captures list');
  }
  const outputs = new Set();
  function reserveOutput(file, index) {
    // toLowerCase() writes a final Greek sigma differently, file systems do not. macOS
    // also treats composed and decomposed characters as the same name.
    const keys = [outputLocation(file.replaceAll('\\', '/')).toLowerCase()
      .replaceAll('\u03c2', '\u03c3').normalize('NFC')];
    const existing = statSync(file, { bigint: true, throwIfNoEntry: false });
    if (existing) keys.push(`${existing.dev}:${existing.ino}`);
    for (const key of keys) {
      if (outputs.has(key)) throw new Error(`capture ${index} duplicate output path: ${file}`);
      outputs.add(key);
    }
  }
  return manifest.captures.map((capture, index) => {
    if (!capture || typeof capture !== 'object') throw new Error(`capture ${index} must be an object`);
    const { mode, state, report } = capture;
    if (mode !== 'desktop' && mode !== 'mobile') throw new Error(`capture ${index} mode must be desktop or mobile`);
    if (!('state' in capture)) throw new Error(`capture ${index} requires state (a name or null)`);
    if (state !== null) validateIdentifier(state, `capture ${index} state`);
    if (typeof report === 'string') reserveOutput(report, index);
    if (typeof report !== 'string' || !report.endsWith('.json')) {
      throw new Error(`capture ${index} report must be a .json path`);
    }
    const screenshotPath = report.replace(/\.json$/, '.png');
    reserveOutput(screenshotPath, index);
    return { mobile: mode === 'mobile', state, runId: manifest.runId, reportPath: report, screenshotPath,
      ...(manifest.targetUrl && { targetUrl: manifest.targetUrl }) };
  });
}

export async function loadDependency(name, cwd = process.cwd()) {
  const project = path.resolve(cwd);
  const resolvers = [createRequire(import.meta.url), createRequire(path.join(project, 'package.json'))];
  let missing;
  for (const require of resolvers) {
    let resolved;
    try {
      resolved = require.resolve(name);
    } catch (error) {
      if (error.code !== 'MODULE_NOT_FOUND') throw error;
      missing = error;
      continue;
    }
    // Import outside the catch: a broken installed package is not a missing dependency.
    const dependency = await import(pathToFileURL(resolved).href);
    // createRequire can select a CommonJS entrypoint with only a default export.
    return { ...dependency.default, ...dependency };
  }
  throw new Error(
    `Missing inspector dependency "${name}". Install @playwright/test and pngjs in the game project ` +
      `(${project}), then run the inspector from that directory.`,
    { cause: missing },
  );
}

async function runPreparation(page, { state = null, seed, timeoutMs = 10_000, wait = 0 }, capture) {
  if (state !== null) validateIdentifier(state, '--state');
  if (seed !== undefined && !Number.isSafeInteger(seed)) throw new Error('--seed must be a safe integer');
  if (!Number.isFinite(timeoutMs) || timeoutMs <= 0 || timeoutMs > 2_147_483_647) {
    throw new Error('Preparation timeout must be positive milliseconds within the timer range');
  }
  if (!Number.isFinite(wait) || wait < 0 || wait > 2_147_483_647) {
    throw new Error('--wait must be finite non-negative milliseconds within the timer range');
  }
  if (!capture && state === null && seed === undefined) return { requestedState: null, appliedState: null };

  const message = `${capture ? 'Capture preparation' : 'Test hooks'} did not finish within ${timeoutMs}ms`;
  const deadline = Date.now() + timeoutMs;
  let hostTimer;
  try {
    // A host-side deadline also covers a stalled evaluate call or blocked browser event loop.
    return await Promise.race([
      new Promise((_, reject) => {
        hostTimer = setTimeout(() => reject(new Error(message)), timeoutMs);
      }),
      page.evaluate(async ({ state, seed, capture, wait, deadline, message }) => {
        const hooks = window.__THREE_GAME_TEST_HOOKS__;
        const namedCapture = capture && state !== null;
        if ((state !== null || seed !== undefined) && !hooks) {
          throw new Error('--state/--seed requires window.__THREE_GAME_TEST_HOOKS__');
        }
        if (state !== null && typeof hooks.setState !== 'function') {
          throw new Error('--state requires a setState function');
        }
        if (seed !== undefined && typeof hooks.seed !== 'function') {
          throw new Error('--seed requires a seed function');
        }
        if (namedCapture && typeof hooks.setPausedForScreenshot !== 'function') {
          throw new Error('--state capture requires a setPausedForScreenshot function that stops simulation immediately and keeps rendering');
        }

        let expired = false;
        let timer;
        let settleTimer;
        let frameId;
        const checkDeadline = () => {
          if (expired || Date.now() >= deadline) throw new Error(message);
        };
        const step = async (operation) => {
          checkDeadline();
          const result = await operation();
          checkDeadline();
          return result;
        };
        try {
          return await Promise.race([
            new Promise((_, reject) => {
              timer = setTimeout(() => {
                expired = true;
                reject(new Error(message));
              }, Math.max(0, deadline - Date.now()));
            }),
            (async () => {
              if (namedCapture) await step(() => hooks.setPausedForScreenshot(false));
              if (seed !== undefined) await step(() => hooks.seed(seed));
              if (state !== null) {
                const acknowledgement = await step(() => hooks.setState(state));
                if (!acknowledgement || typeof acknowledgement !== 'object' ||
                    Array.isArray(acknowledgement) || acknowledgement.state !== state) {
                  throw new Error(`setState(${JSON.stringify(state)}) must acknowledge {state: ${JSON.stringify(state)}}`);
                }
                // Freeze in this evaluation immediately after setup, before any settling or render wait.
                if (namedCapture) await step(() => hooks.setPausedForScreenshot(true));
              }
              if (capture) {
                if (namedCapture && typeof hooks.setReducedMotion === 'function') {
                  await step(() => hooks.setReducedMotion(true));
                }
                if (namedCapture && typeof hooks.hideDebugUi === 'function') {
                  await step(() => hooks.hideDebugUi(true));
                }
                if (wait > 0) await step(() => new Promise((resolve) => { settleTimer = setTimeout(resolve, wait); }));
                if (document.fonts) await step(() => document.fonts.ready);
                await step(() => new Promise((resolve) => {
                  frameId = requestAnimationFrame(() => {
                    if (!expired) frameId = requestAnimationFrame(resolve);
                  });
                }));
              }
              return { requestedState: state, appliedState: state };
            })(),
          ]);
        } finally {
          expired = true;
          clearTimeout(timer);
          clearTimeout(settleTimer);
          if (frameId !== undefined) cancelAnimationFrame(frameId);
        }
      }, { state, seed, capture, wait, deadline, message }),
    ]);
  } finally {
    clearTimeout(hostTimer);
  }
}

export async function applyTestHooks(page, args = {}) {
  return runPreparation(page, args, false);
}

export async function prepareCapture(page, args = {}) {
  return runPreparation(page, args, true);
}

const round = (value, digits) => Number(value.toFixed(digits));

// Objective pixel statistics used as "Measured Evidence" in the visual
// scorecard. Computed on a coarse luminance grid so cost stays trivial.
function computePixelMetrics(png) {
  const stepX = Math.max(1, Math.floor(png.width / 160));
  const stepY = Math.max(1, Math.floor(png.height / 90));
  const cols = Math.floor(png.width / stepX);
  const rows = Math.floor(png.height / stepY);
  const luminance = new Float64Array(cols * rows);
  const bucketCounts = new Map();
  let samples = 0;

  for (let gy = 0; gy < rows; gy += 1) {
    for (let gx = 0; gx < cols; gx += 1) {
      const offset = ((gy * stepY) * png.width + gx * stepX) * 4;
      const r = png.data[offset];
      const g = png.data[offset + 1];
      const b = png.data[offset + 2];
      luminance[gy * cols + gx] = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      const key = `${r >> 4},${g >> 4},${b >> 4}`;
      bucketCounts.set(key, (bucketCounts.get(key) ?? 0) + 1);
      samples += 1;
    }
  }

  const sorted = Array.from(luminance).sort((a, b) => a - b);
  const mean = sorted.reduce((sum, v) => sum + v, 0) / sorted.length;
  const p5 = sorted[Math.floor(sorted.length * 0.05)];
  const p95 = sorted[Math.floor(sorted.length * 0.95)];

  let entropy = 0;
  let dominant = 0;
  for (const count of bucketCounts.values()) {
    const p = count / samples;
    entropy -= p * Math.log2(p);
    dominant = Math.max(dominant, count);
  }

  let edges = 0;
  let checked = 0;
  for (let gy = 0; gy < rows - 1; gy += 1) {
    for (let gx = 0; gx < cols - 1; gx += 1) {
      const i = gy * cols + gx;
      const dx = Math.abs(luminance[i] - luminance[i + 1]);
      const dy = Math.abs(luminance[i] - luminance[i + cols]);
      if (Math.max(dx, dy) > 12) edges += 1;
      checked += 1;
    }
  }

  return {
    colorBuckets: bucketCounts.size,
    colorEntropyBits: round(entropy, 2),
    edgeDensity: round(edges / checked, 3),
    luminance: {
      mean: round(mean, 1),
      p5: round(p5, 1),
      p95: round(p95, 1),
      contrast: round(p95 - p5, 1),
    },
    dominantColorShare: round(dominant / samples, 3),
    nonBackgroundShare: round(1 - dominant / samples, 3),
  };
}

// Playwright's default headless is chromium_headless_shell, which ships no GPU
// backend and silently falls back to SwiftShader (CPU). Every frame-time and FPS
// number measured that way is software-rendered fiction. channel:'chromium' runs
// the full Chromium build in new headless mode against the real GPU.
async function launchBrowser() {
  const { chromium } = await loadDependency('@playwright/test');
  try {
    return await chromium.launch({ channel: 'chromium' });
  } catch {
    console.error(
      'warning: channel:"chromium" is unavailable, falling back to the bundled headless shell.\n' +
        '  Rendering will be software (SwiftShader) and any FPS/frame-time evidence is invalid.\n' +
        '  Fix with: npx playwright install --no-shell chromium',
    );
    return chromium.launch();
  }
}

// Records which GPU actually rasterized the run, so a software fallback can never
// masquerade as performance evidence again. Reuses the game's own context when it
// is WebGL rather than allocating a second one.
async function readGpuInfo(page) {
  const info = await page.evaluate(() => {
    const canvas = document.querySelector('canvas');
    if (!canvas) return null;
    let gl = null;
    try {
      gl = canvas.getContext('webgl2') ?? canvas.getContext('webgl');
    } catch {
      gl = null;
    }
    if (!gl) return null;
    const debug = gl.getExtension('WEBGL_debug_renderer_info');
    return {
      renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
      vendor: debug ? gl.getParameter(debug.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR),
    };
  });

  if (!info?.renderer) {
    return { renderer: null, vendor: null, softwareRendered: null };
  }

  return {
    ...info,
    softwareRendered: /swiftshader|llvmpipe|software|basic render/i.test(info.renderer),
  };
}

function checkRenderBudget(renderer, mode) {
  const budget = RENDER_BUDGETS[mode];
  const rows = Object.entries(budget).map(([metric, limit]) => {
    const actual = renderer?.[metric];
    return {
      metric,
      actual: Number.isFinite(actual) ? actual : null,
      limit,
      ok: Number.isFinite(actual) ? actual <= limit : null,
    };
  });
  const missing = rows.filter((row) => row.ok === null).map((row) => row.metric);
  return {
    tier: mode,
    note: missing.length ? `renderer metrics not reported: ${missing.join(', ')}` :
      'starting-point budget; adjust per game and document overrides',
    rows,
    withinBudget: rows.some((row) => row.ok === false) ? false : missing.length ? null : true,
  };
}

// A turned or scaled drawing blends with its surroundings this many pixels further in
// than the marker does.
const EDGE = 2;

// Cut out the pixels marked as canvas. Where its outline is not a rectangle, repeat
// the pixel before it, so that the outline itself adds no contrast.
function cropImage(png, marker) {
  // The page can grow or shrink between the captures. Both start at its top left corner,
  // so compare what they share and find each pixel by the width of its own image.
  const columns = Math.min(png.width, marker.width);
  const rows = Math.min(png.height, marker.height);
  const offsetIn = (image, pixel) => (Math.floor(pixel / columns) * image.width + pixel % columns) * 4;
  const colors = new Uint32Array(columns * rows);
  const counts = new Map();
  for (let pixel = 0; pixel < colors.length; pixel += 1) {
    const offset = offsetIn(marker, pixel);
    if (marker.data[offset + 3] === 0) continue;
    colors[pixel] = marker.data.readUInt32LE(offset);
    counts.set(colors[pixel], (counts.get(colors[pixel]) ?? 0) + 1);
  }
  // Blended edges and shadows cover less than the canvas itself.
  let canvas;
  for (const [color, count] of counts) {
    if (count > (counts.get(canvas) ?? 0)) canvas = color;
  }
  const inside = (x, y) => {
    for (let row = Math.max(0, y - EDGE); row <= Math.min(rows - 1, y + EDGE); row += 1) {
      for (let column = Math.max(0, x - EDGE); column <= Math.min(columns - 1, x + EDGE); column += 1) {
        if (colors[row * columns + column] !== canvas) return false;
      }
    }
    return true;
  };
  const pixels = [];
  let [left, right] = [columns, -1];
  for (let pixel = 0; pixel < colors.length; pixel += 1) {
    const x = pixel % columns;
    if (colors[pixel] !== canvas || !inside(x, Math.floor(pixel / columns))) continue;
    pixels.push(pixel);
    left = Math.min(left, x);
    right = Math.max(right, x);
  }
  if (!pixels.length) return null;
  const top = Math.floor(pixels[0] / columns);
  const width = right - left + 1;
  const height = Math.floor(pixels.at(-1) / columns) - top + 1;
  if (width < 32 - 2 * EDGE || height < 32 - 2 * EDGE) return null;
  const data = Buffer.alloc(width * height * 4);
  let next = 0;
  for (let y = 0; y < height; y += 1) {
    for (let x = 0; x < width; x += 1) {
      if (pixels[next + 1] === (top + y) * columns + left + x) next += 1;
      data.writeUInt32LE(png.data.readUInt32LE(offsetIn(png, pixels[next])), (y * width + x) * 4);
    }
  }
  return { width, height, data };
}

// Nothing here may change the layout. A later canvas follows either the first canvas
// or one of its ancestors.
export const CANVAS_ONLY_STYLE = `
  *, *::before, *::after { visibility: hidden !important; }
  :is(canvas, :has(canvas)) {
    background: none !important;
    border-radius: 0 !important;
    clip: auto !important;
    clip-path: none !important;
    mask: none !important;
  }
  canvas {
    visibility: visible !important;
    border-color: transparent !important;
    border-image: none !important;
    box-shadow: none !important;
    outline: none !important;
    filter: none !important;
    object-fit: fill !important;
  }
  :is(canvas, :has(canvas)) ~ canvas,
  :is(canvas, :has(canvas)) ~ * canvas { visibility: hidden !important; }
`;

// Paint the canvas area instead of its drawing. The browser applies borders, clipping,
// zoom and transforms to both alike. A muted color stands out from opaque shadows,
// even after a filter.
const CANVAS_AREA_STYLE = `${CANVAS_ONLY_STYLE}
  canvas {
    background: #7b5a9c content-box !important;
    object-fit: none !important;
    object-position: -99999px !important;
  }
`;

// Hold CSS animations of the canvas, and apply and remove the styles above at once.
// Transitions that already run keep their timing.
const HOLD_STYLE = `
  :is(canvas, :has(canvas)) { animation-play-state: paused !important; }
  *, *::before, *::after { transition-duration: 0s !important; transition-delay: 0s !important; }
`;

// Long enough for an intro transition or a camera shake to end.
const STILL_TIMEOUT_MS = 2000;

// Compare the place of the canvas and of its unclipped part in every frame.
function watchMotion(page) {
  return page.evaluateHandle(() => {
    const canvas = document.querySelector('canvas');
    const place = () => {
      const box = canvas.getBoundingClientRect();
      let { left, top, right, bottom } = box;
      const root = document.documentElement;
      let fixed = false;
      for (let element = canvas; element && element !== root; element = element.parentElement) {
        const css = getComputedStyle(element);
        // Only a transformed or filtered parent holds and clips a fixed element.
        if (fixed && [css.transform, css.translate, css.rotate, css.scale, css.perspective, css.filter]
          .every((value) => value === 'none')) continue;
        fixed = css.position === 'fixed';
        if (element === canvas || css.overflow === 'visible') continue;
        // The page takes over the overflow of the body unless the root sets its own.
        if (element === document.body && getComputedStyle(root).overflow === 'visible') continue;
        const clip = element.getBoundingClientRect();
        left = Math.max(left, clip.left);
        top = Math.max(top, clip.top);
        right = Math.min(right, clip.right);
        bottom = Math.min(bottom, clip.bottom);
      }
      return [box.left, box.top, box.right, box.bottom, left, top, right, bottom,
        window.scrollX, window.scrollY, document.querySelector('canvas') === canvas,
        canvas.clientLeft, canvas.clientTop, canvas.clientWidth, canvas.clientHeight,
        getComputedStyle(canvas).padding].join();
    };
    const start = place();
    let moved = false;
    let frame = requestAnimationFrame(function check() {
      moved ||= place() !== start;
      frame = requestAnimationFrame(check);
    });
    return {
      stop() {
        cancelAnimationFrame(frame);
        return moved || place() !== start;
      },
    };
  });
}

export async function sampleCanvas(page, mode, screenshotPath) {
  const { PNG } = await loadDependency('pngjs');
  const layout = await page.evaluate(() => {
    const canvas = document.querySelector('canvas');
    if (!canvas) return { rect: null };
    const box = canvas.getBoundingClientRect();
    return {
      rect: { x: box.left + window.scrollX, y: box.top + window.scrollY, width: box.width, height: box.height },
      drawingBuffer: { width: canvas.width, height: canvas.height },
      game: window.__THREE_GAME_DIAGNOSTICS__ ?? null,
    };
  });
  const screenshot = { fullPage: true, scale: 'css' };
  if (screenshotPath) {
    await mkdir(path.dirname(screenshotPath), { recursive: true });
    await page.screenshot({ ...screenshot, path: screenshotPath });
  }
  const { rect } = layout;
  if (!rect || rect.width < 32 || rect.height < 32) {
    return { ok: false, reason: 'canvas-too-small', rect };
  }

  const isolated = { ...screenshot, omitBackground: true };
  const hold = await page.addStyleTag({ content: HOLD_STYLE });
  const deadline = Date.now() + STILL_TIMEOUT_MS;
  let drawing;
  let area;
  try {
    for (;;) {
      const motion = await watchMotion(page);
      let moved;
      try {
        drawing = await page.screenshot({ ...isolated, style: CANVAS_ONLY_STYLE });
        area = await page.screenshot({ ...isolated, style: CANVAS_AREA_STYLE });
      } finally {
        moved = await motion.evaluate((watch) => watch.stop());
      }
      if (!moved) break;
      if (Date.now() > deadline) return { ok: false, reason: 'canvas-moved', rect };
    }
  } finally {
    await hold.evaluate((style) => {
      // Settle the page's own styles before transitions can start again.
      document.documentElement.getBoundingClientRect();
      style.remove();
    });
  }
  const png = cropImage(PNG.sync.read(drawing), PNG.sync.read(area));
  if (!png) return { ok: false, reason: 'canvas-too-small', rect };
  const sample = sampleImage(png);
  if (!mode) return sample;
  return {
    ...sample,
    rect,
    drawingBuffer: layout.drawingBuffer,
    metrics: computePixelMetrics(png),
    renderBudget: checkRenderBudget(layout.game?.renderer ?? null, mode),
    diagnostics: layout.game,
  };
}

export function sampleImage(png) {
  const min = [255, 255, 255, 255];
  const max = [0, 0, 0, 0];
  let alphaPixels = 0;
  const colors = new Set();
  const stride = Math.max(1, Math.floor((png.width * png.height) / 4096));

  // Keep the reported counts sampled, but don't let a tiny object fall between samples.
  for (let pixel = 0; pixel < png.width * png.height; pixel += 1) {
    const offset = pixel * 4;
    const a = png.data[offset + 3];
    if (pixel % stride === 0) {
      const r = png.data[offset];
      const g = png.data[offset + 1];
      const b = png.data[offset + 2];
      colors.add(`${r >> 4},${g >> 4},${b >> 4},${a >> 6}`);
      if (a > 0) alphaPixels += 1;
    }
    // RGB is undefined at zero alpha, but the alpha itself still carries evidence.
    for (let channel = a === 0 ? 3 : 0; channel < 4; channel += 1) {
      const value = png.data[offset + channel];
      min[channel] = Math.min(min[channel], value);
      max[channel] = Math.max(max[channel], value);
    }
  }

  const variance = Math.max(0, ...max.map((value, channel) => value - min[channel]));
  const ok = variance > 0;
  return {
    ok,
    reason: ok ? 'nonblank' : 'low-variance',
    alphaPixels,
    variance,
    colorBuckets: colors.size,
  };
}

function recordError(list, report, countField, text) {
  report[countField] += 1;
  const message = text.length > MAX_ERROR_LENGTH ? `${text.slice(0, MAX_ERROR_LENGTH)}…` : text;
  if (list.length < MAX_ERRORS && !list.includes(message)) list.push(message);
}

export async function inspectPage(page, args) {
  const consoleErrors = [];
  const pageErrors = [];
  const mode = args.mobile ? 'mobile' : 'desktop';
  const baseName = args.state ? `${mode}-${args.state}` : mode;
  const report = {
    url: args.url,
    mode,
    state: null,
    requestedState: args.state ?? null,
    appliedState: null,
    runId: args.runId ?? null,
    seed: args.seed ?? null,
    screenshotPath: null,
    gpu: null,
    result: null,
    consoleErrors,
    pageErrors,
    consoleErrorCount: 0,
    pageErrorCount: 0,
  };

  page.on('console', (message) => {
    if (message.type() === 'error') recordError(consoleErrors, report, 'consoleErrorCount', message.text());
  });
  page.on('pageerror', (error) => recordError(pageErrors, report, 'pageErrorCount', error.message));

  try {
    // 'load' instead of 'networkidle': named states await their own assets, and
    // networkidle adds a fixed idle window to every capture.
    await page.goto(args.url, { waitUntil: 'load' });
    await page.waitForSelector('canvas', { state: 'visible', timeout: 10_000 });
    const applied = await prepareCapture(page, { ...args, wait: settleWait(args.wait, args.state) });
    report.state = applied.appliedState;
    report.appliedState = applied.appliedState;
    report.gpu = await readGpuInfo(page);
    const screenshotPath = args.screenshotPath ?? path.join(args.out, `${baseName}.png`);
    report.result = await sampleCanvas(page, mode, screenshotPath);
    report.screenshotPath = screenshotPath;
    // Avoid persisting unexpected redirect URLs, which can contain credentials.
    if (args.targetUrl) {
      if (page.url() !== new URL(args.targetUrl).href) throw new Error('Capture left the declared targetUrl');
      report.verifiedUrl = args.targetUrl;
    }

    if (report.gpu.softwareRendered) {
      console.error(
        `warning: this run rasterized on ${report.gpu.renderer} (software). Pixel and budget ` +
          'checks remain valid; any FPS or frame-time reading from it does not.',
      );
    }
  } catch (error) {
    report.result = { ok: false, reason: 'capture-failed', error: error instanceof Error ? error.message : String(error) };
  }
  return report;
}

function contextOptions(devices, mobile) {
  return mobile
    ? { ...devices['iPhone 13'], userAgent: undefined }
    : { viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 };
}

function reportPassed(report) {
  return report.result?.ok === true && report.consoleErrorCount === 0 && report.pageErrorCount === 0;
}

// One line per capture keeps agent-visible output small; the full report is on disk.
export function summarize(report, reportPath) {
  const result = report.result ?? {};
  const parts = [reportPassed(report) ? 'PASS' : 'FAIL', report.mode, report.requestedState ?? 'current-view'];
  if (report.runId) parts.push(`run=${report.runId}`);
  if (!result.ok) {
    parts.push(`reason=${result.reason}`);
    if (result.error) parts.push(`error=${JSON.stringify(result.error.slice(0, 300))}`);
  }
  if (report.gpu?.renderer) parts.push(report.gpu.softwareRendered ? 'gpu=SOFTWARE(fps-invalid)' : 'gpu=hardware');
  const metrics = result.metrics;
  if (metrics) {
    parts.push(`entropy=${metrics.colorEntropyBits} edges=${metrics.edgeDensity} ` +
      `contrast=${metrics.luminance.contrast} dominant=${metrics.dominantColorShare}`);
  }
  if (result.renderBudget || result.ok) {
    const rows = result.renderBudget?.rows ?? [];
    const over = rows.filter((row) => row.ok === false)
      .map((row) => `${row.metric}:${row.actual}>${row.limit}`);
    if (over.length) parts.push(`over-budget=${over.join(',')}`);
    if (!rows.length || rows.some((row) => row.ok === null)) parts.push('budget=not-reported');
    else if (!over.length) parts.push('budget=ok');
  }
  for (const [field, count] of [['consoleErrors', 'consoleErrorCount'], ['pageErrors', 'pageErrorCount']]) {
    if (report[count] > 0) {
      parts.push(`${field}=${report[count]} first=${JSON.stringify(report[field][0].slice(0, 200))}`);
    }
  }
  parts.push(`report=${reportPath}`);
  if (report.screenshotPath) parts.push(`png=${report.screenshotPath}`);
  return parts.join(' ');
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    console.log(USAGE);
    return;
  }
  const mode = args.mobile ? 'mobile' : 'desktop';
  const captures = args.manifest
    ? readManifestCaptures(JSON.parse(await readFile(args.manifest, 'utf8')), args.url)
    : [{ mobile: args.mobile, state: args.state, runId: args.runId,
      reportPath: path.join(args.out, `${args.state ? `${mode}-${args.state}` : mode}.json`) }];

  const { devices } = await loadDependency('@playwright/test');
  const browser = await launchBrowser();
  const reports = [];
  try {
    for (const capture of captures) {
      const context = await browser.newContext(contextOptions(devices, capture.mobile));
      let report;
      try {
        report = await inspectPage(await context.newPage(), { ...args, ...capture });
      } finally {
        await context.close();
      }
      await mkdir(path.dirname(capture.reportPath), { recursive: true });
      await writeFile(capture.reportPath, `${JSON.stringify(report, null, 2)}\n`);
      reports.push(report);
      if (!args.json) console.log(summarize(report, capture.reportPath));
      if (!reportPassed(report)) process.exitCode = 1;
    }
  } finally {
    await browser.close();
  }
  if (args.json) console.log(JSON.stringify(args.manifest ? reports : reports[0], null, 2));
}

if (process.argv[1] && existsSync(process.argv[1]) &&
    import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
  });
}
