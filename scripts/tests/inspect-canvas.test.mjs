import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { copyFile, link, mkdir, mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import { spawnSync } from 'node:child_process';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { runInNewContext } from 'node:vm';
import test from 'node:test';
import {
  CANVAS_ONLY_STYLE,
  applyTestHooks,
  inspectPage,
  loadDependency,
  parseArgs,
  prepareCapture,
  readManifestCaptures,
  sampleCanvas,
  sampleImage,
  settleWait,
  summarize,
} from '../../skills/threejs-qa-release/scripts/inspect-threejs-canvas.mjs';

const inspectorUrl = new URL('../../skills/threejs-qa-release/scripts/inspect-threejs-canvas.mjs', import.meta.url);
const scaffoldInspectorUrl = new URL('../../skills/threejs-gameplay-systems/assets/threejs-vite-game/scripts/inspect-threejs-canvas.mjs', import.meta.url);

// Evaluate the actual browser callback in an isolated window, with browser-like
// serialization on return. Tests need neither Playwright nor a running browser.
function mockPage(hooks, events = [], fontsReady = Promise.resolve(), browserOverrides = {}) {
  return {
    on() {},
    async goto() { events.push('navigate'); },
    async waitForSelector() { events.push('canvas-visible'); },
    async waitForTimeout() { assert.fail('capture preparation must not yield back to the host between setup and freezing'); },
    async screenshot() { events.push('screenshot'); },
    async evaluate(callback, args) {
      const value = await runInNewContext(`(${callback.toString()})(args)`, {
        args,
        window: { __THREE_GAME_TEST_HOOKS__: hooks },
        document: { fonts: { ready: fontsReady } },
        requestAnimationFrame: (fn) => setImmediate(() => { events.push('frame'); fn(0); }),
        cancelAnimationFrame: clearImmediate,
        setTimeout,
        clearTimeout,
        ...browserOverrides,
      });
      return structuredClone(value);
    },
  };
}

async function isolatedInspector(t) {
  const root = await mkdtemp(path.join(os.tmpdir(), 'threejs-inspector-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const installed = path.join(root, 'installed skill');
  const game = path.join(root, 'game project');
  await mkdir(installed);
  await mkdir(game);
  const script = path.join(installed, 'inspect.mjs');
  await copyFile(inspectorUrl, script);
  return { root, installed, game, script, inspector: await import(pathToFileURL(script).href) };
}

async function fixturePackage(root, name, source) {
  const directory = path.join(root, 'node_modules', name);
  await mkdir(directory, { recursive: true });
  await writeFile(path.join(directory, 'package.json'), JSON.stringify({ name, version: '1.0.0', main: 'index.cjs' }));
  await writeFile(path.join(directory, 'index.cjs'), source);
}

function image(top, bottom = top) {
  const data = Buffer.alloc(32 * 32 * 4);
  data.fill(Buffer.from([...top, 255]), 0, data.length / 2);
  data.fill(Buffer.from([...bottom, 255]), data.length / 2);
  return { width: 32, height: 32, data };
}

function insetImage(size, inset, extent) {
  const data = Buffer.alloc(size * size * 4, 255);
  for (let y = inset; y < inset + extent; y += 1) {
    const start = (y * size + inset) * 4;
    data.fill(Buffer.from([220, 0, 0, 255]), start, start + extent * 4);
  }
  return { width: size, height: size, data };
}

async function captureFixture(t, canvas, { review = canvas, renderer, area = { ...canvas, data: Buffer.alloc(canvas.data.length, 255) } } = {}) {
  const { installed, game, inspector } = await isolatedInspector(t);
  await fixturePackage(installed, 'pngjs', 'exports.PNG = { sync: { read: image => image } };');
  const page = mockPage(null, [], undefined, {
    window: { scrollX: 0, scrollY: 0, __THREE_GAME_DIAGNOSTICS__: renderer && { renderer } },
    document: { querySelector: () => ({
      width: canvas.width, height: canvas.height,
      getBoundingClientRect: () => ({ left: 0, top: 0, width: canvas.width, height: canvas.height }),
    }) },
  });
  let saved;
  page.addStyleTag = async () => ({ evaluate() {} });
  page.evaluateHandle = async () => ({ evaluate: async () => false });
  page.screenshot = async ({ path, style }) => {
    const shot = style ? style === inspector.CANVAS_ONLY_STYLE ? canvas : area : review;
    if (path) saved = shot;
    return shot;
  };
  const report = await inspector.inspectPage(page, parseArgs(['--out', game, '--wait', '0']));
  return { report, saved, page, inspector };
}

test('imports without executing the CLI or loading browser dependencies', () => {
  const result = spawnSync(process.execPath, ['--input-type=module', '-e',
    `await import(${JSON.stringify(inspectorUrl.href)}); console.log('imported');`],
  { encoding: 'utf8', timeout: 5000 });
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout, 'imported\n');
  assert.equal(result.stderr, '');
});

test('CLI help works without browser dependencies', () => {
  const result = spawnSync(process.execPath, [fileURLToPath(inspectorUrl), '--help'],
    { encoding: 'utf8', timeout: 5000 });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /--run-id ID/);
  assert.match(result.stdout, /unknown states must throw/);
  assert.match(result.stdout, /setPausedForScreenshot/);
});

test('CLI help preserves the realpath entrypoint when invoked through a linked path', async (t) => {
  const { root, installed, script, game } = await isolatedInspector(t);
  const windows = process.platform === 'win32';
  const alias = path.join(root, windows ? 'linked skill' : 'linked inspector.mjs');
  await symlink(windows ? installed : script, alias, windows ? 'junction' : 'file');
  const linked = windows ? path.join(alias, path.basename(script)) : alias;
  const result = spawnSync(process.execPath, [linked, '--help'], { cwd: game, encoding: 'utf8', timeout: 5000 });
  assert.equal(result.status, 0, result.stderr);
  assert.match(result.stdout, /Usage: inspect-threejs-canvas/);
});

test('installed inspector resolves both dependencies from the game cwd fallback', async (t) => {
  const { game, inspector } = await isolatedInspector(t);
  await writeFile(path.join(game, 'package.json'), JSON.stringify({ name: 'fixture-game', private: true }));
  for (const name of ['@playwright/test', 'pngjs']) {
    await fixturePackage(game, name, `exports.origin = 'game'; exports.name = ${JSON.stringify(name)};`);
    const dependency = await inspector.loadDependency(name, game);
    assert.equal(dependency.origin, 'game');
    assert.equal(dependency.name, name);
  }
});

test('dependency lookup keeps the inspector-local package when available', async (t) => {
  const { installed, game, inspector } = await isolatedInspector(t);
  await fixturePackage(installed, 'pngjs', "exports.origin = 'installed';");
  await fixturePackage(game, 'pngjs', "exports.origin = 'game';");
  assert.equal((await inspector.loadDependency('pngjs', game)).origin, 'installed');
});

test('dependency fallback exposes dynamically assigned CommonJS exports', async (t) => {
  const { game, inspector } = await isolatedInspector(t);
  await fixturePackage(game, '@playwright/test', `
    const api = function test() {};
    Object.assign(api, { chromium: { launch() {} }, devices: { 'iPhone 13': { viewport: { width: 390 } } } });
    module.exports = api;
  `);
  const dependency = await inspector.loadDependency('@playwright/test', game);
  assert.equal(typeof dependency.chromium.launch, 'function');
  assert.equal(dependency.devices['iPhone 13'].viewport.width, 390);
});

test('missing dependencies name the package, project directory and install requirements', async (t) => {
  const { game, inspector } = await isolatedInspector(t);
  await assert.rejects(inspector.loadDependency('@threejs-inspector-fixture/missing', game), (error) => {
    assert.match(error.message, /Missing inspector dependency "@threejs-inspector-fixture\/missing"/);
    assert.match(error.message, /Install @playwright\/test and pngjs/);
    assert.ok(error.message.includes(game));
    return true;
  });
});

test('installed dependency errors are preserved instead of reported as absent packages', async (t) => {
  const { installed, game, inspector } = await isolatedInspector(t);
  await fixturePackage(installed, 'pngjs', "require('@threejs-inspector-fixture/missing-transitive');");
  await fixturePackage(game, 'pngjs', "exports.origin = 'game';");
  await assert.rejects(inspector.loadDependency('pngjs', game), (error) => {
    assert.equal(error.code, 'MODULE_NOT_FOUND');
    assert.match(error.message, /missing-transitive/);
    assert.doesNotMatch(error.message, /Missing inspector dependency/);
    return true;
  });
});

test('both packaged inspector copies are identical', async () => {
  assert.equal(await readFile(inspectorUrl, 'utf8'), await readFile(scaffoldInspectorUrl, 'utf8'));
});

test('the starter exposes a screenshot style and a dependency-free RGBA sampler', async () => {
  const { CANVAS_ONLY_STYLE, sampleImage } = await import(scaffoldInspectorUrl.href);
  assert.equal(typeof CANVAS_ONLY_STYLE, 'string');
  assert.deepEqual(sampleImage(image([0, 0, 0], [255, 255, 255])), {
    ok: true, reason: 'nonblank', alphaPixels: 1024, variance: 255, colorBuckets: 2,
  });
});

test('a uniform canvas is blank regardless of hue or brightness', () => {
  for (const rgb of [[255, 0, 0], [18, 42, 122], [0, 0, 0], [255, 255, 255]]) {
    const sample = sampleImage(image(rgb));
    assert.equal(sample.ok, false, rgb.join(','));
    assert.equal(sample.reason, 'low-variance');
    assert.equal(sample.variance, 0);
  }
});

test('a small change in one channel is visible even within a single dark color bucket', () => {
  const sample = sampleImage(image([2, 2, 2], [2, 3, 2]));
  assert.equal(sample.ok, true);
  assert.equal(sample.variance, 1);
  assert.equal(sample.colorBuckets, 1);
});

test('alpha variation counts even for a single white pixel on transparency', () => {
  const sprite = image([255, 255, 255]);
  for (let i = 3; i < sprite.data.length; i += 4) sprite.data[i] = 0;
  sprite.data[3] = 255;
  const sample = sampleImage(sprite);
  assert.equal(sample.ok, true);
  assert.equal(sample.alphaPixels, 1);
  assert.equal(sample.variance, 255);
});

test('fully transparent pixels carry no color evidence and a uniform translucent fill is blank', () => {
  const transparent = image([255, 0, 0], [0, 255, 0]);
  const translucent = image([35, 50, 220]);
  for (let i = 3; i < transparent.data.length; i += 4) {
    transparent.data[i] = 0;
    translucent.data[i] = 127;
  }
  for (const canvas of [transparent, translucent]) {
    const sample = sampleImage(canvas);
    assert.equal(sample.ok, false);
    assert.equal(sample.variance, 0);
  }
});

test('Chromium measures the drawing, not CSS clipping, letterboxing or the page background', async (t) => {
  let chromium;
  try {
    ({ chromium } = await loadDependency('@playwright/test'));
  } catch (error) {
    if (error.cause?.code !== 'MODULE_NOT_FOUND') throw error;
    return t.skip('offline helper lane: @playwright/test is not installed');
  }
  if (!existsSync(chromium.executablePath())) return t.skip('Playwright Chromium is not installed');
  const browser = await chromium.launch({ channel: 'chromium' });
  t.after(() => browser.close());
  for (const deviceScaleFactor of [1, 3]) {
    const page = await browser.newPage({ viewport: { width: 400, height: 300 }, deviceScaleFactor });
    for (const [name, parent, canvas, transparent] of [
      ['rounded canvas', '', 'border-radius:20px'],
      ['rounded parent', 'border-radius:20px;overflow:hidden', ''],
      ['clipped parent', 'width:60px;overflow:hidden', ''],
      ['clipped block margins', 'margin-top:20px;overflow:hidden', 'margin-top:10px'],
      ['clip path', 'clip-path:inset(8px)', ''],
      ['letterboxing', '', 'object-fit:contain'],
      ['border and padding', '', 'border:6px solid white;padding:3px 5px'],
      ['scaled border', '', 'border:6px solid white;transform:scale(2)'],
      ['border in a scaled parent', 'scale:1.37', 'border:6px solid white'],
      ['zoomed border', '', 'border:6px solid white;zoom:2'],
      ['uneven border turned by 90 degrees', 'transform:rotate(90deg)', 'border:solid white;border-width:2px 14px 6px 10px'],
      ['tilted border', '', 'border:6px solid white;transform:rotate(17deg)'],
      ['border in perspective', 'perspective:300px', 'border:6px solid white;transform:rotateY(35deg)'],
      ['fractional position', 'margin:.4px', 'border:1.5px solid white;width:90.3px;height:60.6px'],
      ['border with a transition', '', 'border:6px solid white;transition:all 3s;transform:scale(2)'],
      ['hard shadow', '', 'filter:drop-shadow(8px 8px 0 white)'],
      ['hard shadow of the parent', 'filter:drop-shadow(8px 8px 0 white)', 'border:6px solid white;transform:scale(2)'],
      ['filtered shadow of the parent', 'filter:saturate(1.25) drop-shadow(8px 8px 0 lime)', 'transform:scale(1.25)'],
      ['translucent parent', 'opacity:.5', 'border:6px solid white;transform:scale(1.5)'],
      ['transparent canvas', '', 'background:#111;border:6px solid white;transform:scale(2)', true],
    ]) {
      await t.test(`${name} at ${deviceScaleFactor}x`, async () => {
        for (const sprite of [false, true]) {
          await page.setContent(`<style>
            body { margin:0; padding:60px; background:#111 }
            main, canvas { display:block; width:96px; height:64px }
            main { ${parent} }
            canvas { ${canvas} }
            aside { position:absolute; left:100px; top:80px; background:white; transition:all 3s }
          </style><main><canvas width="64" height="64"></canvas></main><aside>HUD</aside>`);
          await page.evaluate(({ sprite, transparent }) => {
            const ctx = document.querySelector('canvas').getContext('2d');
            ctx.fillStyle = 'red';
            if (!transparent) ctx.fillRect(0, 0, 64, 64);
            ctx.fillStyle = 'white';
            if (sprite) ctx.fillRect(28, 30, 4, 4);
          }, { sprite, transparent });
          const appearance = () => page.evaluate(() => [document.documentElement.outerHTML,
            ...Array.from(document.querySelectorAll('canvas, aside'), (element) => {
              const css = getComputedStyle(element);
              return [css.visibility, css.borderTopColor, css.backgroundColor, css.objectPosition, css.filter].join();
            })]);
          const before = await appearance();
          const sample = await sampleCanvas(page);
          assert.deepEqual(await appearance(), before);
          assert.equal(sample.reason, sprite ? 'nonblank' : 'low-variance');
        }
      });
    }
    await page.close();
  }

  const page = await browser.newPage();
  for (const [name, css, script] of [
    ['a page that grows behind a fixed canvas', 'canvas { position:fixed; inset:0; width:100vw; height:100vh }',
      "aside.style.height = '900px';"],
    ['a clipping parent that grows around a fixed canvas', 'canvas { position:fixed; inset:0 } main { overflow:hidden; height:20px }',
      "main.style.height = '900px';"],
    ['a clipping parent that grows beyond the canvas', 'main { overflow:hidden; height:200px }', "main.style.height = '900px';"],
    ['a script that waits for the animation of another element', 'aside { animation:flash .3s }',
      `let on = true; aside.onanimationend = () => { on = false; };
        (function move() { canvas.style.marginLeft = on ? Math.random() * 16 + 'px' : 0; if (on) requestAnimationFrame(move); })();`],
  ]) {
    await t.test(`still canvas beside ${name}`, async () => {
      await page.setContent(`<style>@keyframes flash { to { opacity:.5 } } main, aside { transition:height 5s linear } ${css}</style>
        <main><canvas width="96" height="64"></canvas></main><aside style="height:10px"></aside>`);
      await page.evaluate((script) => {
        const [canvas, main, aside] = ['canvas', 'main', 'aside'].map((tag) => document.querySelector(tag));
        canvas.getContext('2d').fillRect(40, 30, 8, 8);
        main.getBoundingClientRect();
        new Function('canvas', 'main', 'aside', script)(canvas, main, aside);
      }, script);
      assert.equal((await sampleCanvas(page)).reason, 'nonblank');
    });
  }

  // Whatever changes between the two captures must not turn an empty canvas into a drawing.
  for (const [name, change, css = ''] of [
    ['page scrolled under a fixed canvas', () => window.scrollTo(0, 40), 'canvas { position:fixed; left:60px; top:60px }'],
    ['canvas border removed inside a fixed size', () => { document.querySelector('canvas').style.border = '0'; },
      'canvas { box-sizing:border-box; width:108px; height:76px }'],
    ['transformed parent grown around a fixed canvas', () => { document.querySelector('main').style.width = '300px'; },
      'main { transform:scale(1.2); overflow:hidden; width:70px; height:200px } canvas { position:fixed; left:0; top:0 }'],
    ['another canvas inserted first', () => document.body.prepend(document.createElement('canvas'))],
    ['page 1 px wider', () => { document.querySelector('aside').style.width = '1301px'; }],
    ['page much wider', () => { document.querySelector('aside').style.width = '1700px'; }],
    ['page narrower', () => { document.querySelector('aside').style.width = '10px'; }],
    ['page taller', () => { document.querySelector('aside').style.height = '1900px'; }],
    ['page shorter', () => { document.querySelector('aside').style.height = '10px'; }],
    ['page scrolled', () => window.scrollTo(10, 40)],
    ['canvas moved', () => { document.querySelector('canvas').style.marginLeft = '30px'; }],
    ['canvas resized', () => { document.querySelector('canvas').style.width = '150px'; }],
    ['canvas scaled', () => { document.querySelector('canvas').style.scale = '1.5'; }],
    ['canvas zoomed', () => { document.querySelector('canvas').style.zoom = '1.5'; }],
    ['canvas turned', () => { document.querySelector('canvas').style.rotate = '90deg'; }],
    ['canvas border grown', () => { document.querySelector('canvas').style.borderWidth = '20px'; }],
    ['canvas clipped', () => { document.querySelector('main').style.cssText = 'overflow:hidden;width:70px'; }],
    ['viewport resized', null],
  ]) {
    await t.test(`${name} between the captures`, async () => {
      for (const sprite of [false, true]) {
        const page = await browser.newPage();
        await page.setContent(`<style>
          body { margin:60px } canvas { display:block; border:6px solid white } aside { width:1300px; height:900px } ${css}
        </style><main><canvas width="96" height="64"></canvas></main><aside></aside>`);
        await page.evaluate((sprite) => {
          const ctx = document.querySelector('canvas').getContext('2d');
          ctx.fillStyle = 'red';
          ctx.fillRect(0, 0, 96, 64);
          ctx.fillStyle = 'white';
          if (sprite) ctx.fillRect(40, 30, 8, 8);
        }, sprite);
        const screenshot = page.screenshot.bind(page);
        let changes = 0;
        page.screenshot = async (options) => {
          const shot = await screenshot(options);
          if (options.style === CANVAS_ONLY_STYLE && changes === 0) {
            changes += 1;
            await (change ? page.evaluate(change) : page.setViewportSize({ width: 700, height: 500 }));
          }
          return shot;
        };
        // An inserted canvas is empty and becomes the inspected one.
        assert.equal((await sampleCanvas(page)).reason, sprite && !name.startsWith('another') ? 'nonblank' : 'low-variance');
        assert.equal(changes, 1);
        await page.close();
      }
    });
  }

  const shake = 'c.style.transform = `translate(${Math.random() * 16 - 8}px, ${Math.random() * 16 - 8}px)`; ';
  for (const [name, css, script, never] of [
    ['CSS animation', 'position:relative;animation:slide 1s infinite alternate linear', ''],
    ['transition', 'transition:transform .5s linear', "c.getBoundingClientRect(); c.style.transform = 'translateX(200px)';"],
    ['script', '', `const end = performance.now() + 400; (function move() { ${shake} if (performance.now() < end) requestAnimationFrame(move); })();`],
    ['growing body that clips it', '', `const { style } = document.body; document.documentElement.style.overflow = style.overflow = 'hidden';
      style.height = '40px'; style.transition = 'height .5s linear'; c.getBoundingClientRect(); style.height = '76px';`],
    ['endless script', '', `(function move() { ${shake} requestAnimationFrame(move); })();`, true],
  ]) {
    await t.test(`canvas moved by a ${name}`, async () => {
      for (const sprite of never ? [false] : [false, true]) {
        await page.setContent(`<style>
          @keyframes slide { from { left:0 } to { left:200px; transform:translateY(40px) } }
          body { margin:60px; background:#111 }
          canvas { display:block; border:6px solid white; ${css} }
        </style><canvas width="96" height="64"></canvas>`);
        await page.evaluate(({ script, sprite }) => {
          const c = document.querySelector('canvas');
          const ctx = c.getContext('2d');
          ctx.fillStyle = 'red';
          ctx.fillRect(0, 0, 96, 64);
          ctx.fillStyle = 'white';
          if (sprite) ctx.fillRect(40, 30, 8, 8);
          new Function('c', script)(c);
        }, { script, sprite });
        assert.equal((await sampleCanvas(page)).reason, never ? 'canvas-moved' : sprite ? 'nonblank' : 'low-variance');
      }
      if (name === 'CSS animation') {
        assert.equal(await page.evaluate(() => document.getAnimations()[0].playState), 'running');
      }
    });
  }
  await page.setViewportSize({ width: 500, height: 200 });
  await page.setContent(`<style>
    section { display:flex; width:200px }
    main { flex:1; overflow:hidden }
    canvas { display:block; margin:auto }
    aside { width:300px; transition:width 1s 1000s }
  </style><section><main><canvas width="120" height="64"></canvas><aside></aside></main></section>`);
  const dir = await mkdtemp(path.join(os.tmpdir(), 'inspector-flex-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  for (const sprite of [false, true]) {
    await t.test(`flex reflow: ${sprite ? 'right-edge sprite' : 'solid canvas'}`, async () => {
      await page.evaluate((sprite) => {
        const ctx = document.querySelector('canvas').getContext('2d');
        ctx.clearRect(0, 0, 120, 64);
        ctx.fillStyle = 'red';
        if (sprite) ctx.fillRect(116, 30, 4, 4);
        else ctx.fillRect(0, 0, 120, 64);
      }, sprite);
      const review = await page.screenshot({ fullPage: true });
      const file = path.join(dir, sprite ? 'sprite.png' : 'solid.png');
      const waiting = await page.evaluate((width) => {
        document.querySelector('aside').style.width = width;
        return document.getAnimations().length;
      }, sprite ? '280px' : '260px');
      const sample = await sampleCanvas(page, 'desktop', file);
      assert.equal(waiting, 1);
      assert.equal(await page.evaluate(() => document.getAnimations().length), 1, 'a layout transition was cut short');
      assert.deepEqual(sample.rect, { x: 48, y: 8, width: 120, height: 64 });
      assert.deepEqual(await readFile(file), review);
      assert.deepEqual(await page.screenshot({ fullPage: true }), review);
      assert.equal(sample.ok, sprite);
      assert.equal(sample.variance, sprite ? 255 : 0);
    });
  }
});

test('only the canvas contributes to the verdict and metrics, but the saved review keeps the HUD', async (t) => {
  const review = image([0, 0, 0], [255, 255, 255]);
  const { report, saved } = await captureFixture(t, image([0, 0, 0]), { review });
  assert.equal(saved, review);
  assert.equal(report.result.reason, 'low-variance');
  assert.equal(report.result.metrics.colorBuckets, 1);
});

test('only pixels inside the marked canvas area count, not its border, blended edge or shadow', async (t) => {
  const area = insetImage(40, 4, 32);
  for (let pixel = 0; pixel < 40 * 40; pixel += 1) {
    const [x, y] = [pixel % 40, Math.floor(pixel / 40)];
    if (x < 3 || y < 3 || x > 36 || y > 36) area.data[pixel * 4 + 3] = 0;
    else if (x === 3 || y === 3 || x === 36 || y === 36) area.data[pixel * 4 + 3] = 128;
  }
  area.data.fill(255, 0, 20);
  const { report, page, inspector } = await captureFixture(t, insetImage(40, 5, 30), { area });
  assert.equal(report.result.reason, 'low-variance');
  assert.deepEqual(report.result.rect, { x: 0, y: 0, width: 40, height: 40 });
  assert.equal(report.result.alphaPixels, 28 * 28);
  assert.equal(report.result.metrics.colorBuckets, 1);
  assert.deepEqual(await inspector.sampleCanvas(page), {
    ok: false, reason: 'low-variance', alphaPixels: 28 * 28, variance: 0, colorBuckets: 1,
  });
});

test('a canvas that moved while it was captured is captured again', async (t) => {
  const { page, inspector } = await captureFixture(t, image([0, 0, 0]));
  const moved = [true, true, false];
  const drawings = [image([0, 0, 0], [255, 255, 255]), image([0, 0, 0], [255, 255, 255]), image([0, 0, 0])];
  const { screenshot } = page;
  page.evaluateHandle = async () => ({ evaluate: async () => moved.shift() });
  page.screenshot = async (options) => (options.style === inspector.CANVAS_ONLY_STYLE ? drawings.shift() : screenshot(options));
  assert.equal((await inspector.sampleCanvas(page)).reason, 'low-variance');
  assert.deepEqual([moved.length, drawings.length], [0, 0]);
});

test('a failed capture stops watching the canvas', async (t) => {
  const { page, inspector } = await captureFixture(t, image([0, 0, 0]));
  let stopped = 0;
  page.evaluateHandle = async () => ({ evaluate: async () => { stopped += 1; } });
  page.screenshot = async () => { throw new Error('Timeout exceeded'); };
  await assert.rejects(inspector.sampleCanvas(page), /Timeout exceeded/);
  assert.equal(stopped, 1);
});

test('a canvas without visible pixels is too small to judge', async (t) => {
  const canvas = image([0, 0, 0], [255, 255, 255]);
  const { report } = await captureFixture(t, canvas, { area: { ...canvas, data: Buffer.alloc(canvas.data.length) } });
  assert.equal(report.result.reason, 'canvas-too-small');
});

test('a tiny drawn object on a plain canvas counts even between coarse samples', async (t) => {
  const canvas = insetImage(128, 65, 1);
  const { report } = await captureFixture(t, canvas);
  assert.equal(report.result.ok, true);
  assert.equal(report.result.variance, 255);
});

test('missing or incomplete renderer diagnostics are unreported, not a budget pass or capture failure', async (t) => {
  for (const renderer of [undefined, {}, { calls: 2 }]) {
    const { report } = await captureFixture(t, image([0, 0, 0], [255, 255, 255]), { renderer });
    const budget = report.result.renderBudget;
    assert.equal(budget?.withinBudget, null);
    assert.match(budget.note, /not reported/i);
    assert.match(summarize(report, 'r.json'), /^PASS .*budget=not-reported/);
  }
});

test('known overages are still reported when other metrics are missing', async (t) => {
  const { report } = await captureFixture(t, image([0, 0, 0], [255, 255, 255]), { renderer: { calls: 301 } });
  assert.equal(report.result.renderBudget.withinBudget, false);
  const line = summarize(report, 'r.json');
  assert.match(line, /over-budget=calls:301>300/);
  assert.match(line, /budget=not-reported/);
});

test('a complete renderer report can confirm the budget', async (t) => {
  const renderer = { calls: 10, triangles: 100, geometries: 1, textures: 0 };
  const { report } = await captureFixture(t, image([0, 0, 0], [255, 255, 255]), { renderer });
  assert.equal(report.result.renderBudget.withinBudget, true);
  assert.match(summarize(report, 'r.json'), /budget=ok/);
});

test('parses run IDs while preserving legacy null defaults', () => {
  const legacy = parseArgs([]);
  assert.equal(legacy.runId, null);
  assert.equal(legacy.state, null);
  assert.equal(legacy.seed, undefined);
  const args = parseArgs(['--state', 'boss.phase-2', '--seed', '0', '--run-id', 'run_2026-09', '--mobile', '--wait', '0']);
  assert.equal(args.state, 'boss.phase-2');
  assert.equal(args.seed, 0);
  assert.equal(args.runId, 'run_2026-09');
  assert.equal(args.mobile, true);
  assert.equal(args.wait, 0);
  assert.equal(parseArgs(['--out', '/tmp/capture evidence']).out, '/tmp/capture evidence');
});

test('rejects missing argument values and unsafe state/run identifiers', () => {
  for (const option of ['--state', '--seed', '--run-id', '--wait', '--url', '--out']) {
    assert.throws(() => parseArgs([option]), /Missing value/);
    assert.throws(() => parseArgs([option, '--mobile']), /Missing value/);
    assert.throws(() => parseArgs([option, '']), /Missing value/);
  }
  for (const option of ['--state', '--run-id']) {
    for (const value of ['../boss', '/tmp/boss', '..', 'a/b', 'a\\b', 'boss phase', 'boss\nstate', 'x'.repeat(129)]) {
      assert.throws(() => parseArgs([option, value]), /safe.*identifier/);
    }
  }
  assert.throws(() => parseArgs(['--unknown']), /Unknown argument/);
});

test('rejects invalid seeds, waits and URLs', () => {
  for (const value of ['NaN', 'Infinity', '1.5', '9007199254740992']) {
    assert.throws(() => parseArgs(['--seed', value]), /safe integer/);
  }
  for (const value of ['NaN', 'Infinity', '-1', '2147483648']) {
    assert.throws(() => parseArgs(['--wait', value]), /milliseconds/);
  }
  assert.throws(() => parseArgs(['--url', 'file:///tmp/game.html']), /http or https/);
});

test('legacy capture without explicit state or seed does not require hooks', async () => {
  const page = { evaluate() { assert.fail('hooks must not be consulted'); } };
  assert.deepEqual(await applyTestHooks(page), { requestedState: null, appliedState: null });
});

test('synchronous acknowledgement confirms the requested state', async () => {
  const page = mockPage({ setState(name) { return { state: name }; } });
  assert.deepEqual(await applyTestHooks(page, { state: 'boss' }), { requestedState: 'boss', appliedState: 'boss' });
});

test('awaits seed and asynchronous state acknowledgement in order, preserving hook receiver', async () => {
  const events = [];
  const hooks = {
    seeded: false,
    async seed(value) {
      assert.equal(value, 0);
      events.push('seed-start');
      await new Promise((resolve) => setImmediate(resolve));
      this.seeded = true;
      events.push('seed-ready');
    },
    async setState(name) {
      assert.equal(this.seeded, true);
      events.push('state-start');
      await new Promise((resolve) => setImmediate(resolve));
      events.push('state-ready');
      return { state: name };
    },
  };
  const applied = await applyTestHooks(mockPage(hooks), { state: 'late-wave', seed: 0 });
  assert.deepEqual(events, ['seed-start', 'seed-ready', 'state-start', 'state-ready']);
  assert.deepEqual(applied, { requestedState: 'late-wave', appliedState: 'late-wave' });
});

test('explicit state and seed require the hooks object', async () => {
  await assert.rejects(applyTestHooks(mockPage(undefined), { state: 'boss' }), /requires window.__THREE_GAME_TEST_HOOKS__/);
  await assert.rejects(applyTestHooks(mockPage(undefined), { seed: 1 }), /requires window.__THREE_GAME_TEST_HOOKS__/);
});

test('requires hook functions before any setup mutation', async () => {
  for (const setState of [undefined, null, true, 'boss', {}]) {
    await assert.rejects(applyTestHooks(mockPage({ setState }), { state: 'boss' }), /requires a setState function/);
  }
  for (const seed of [undefined, null, 1, {}]) {
    await assert.rejects(applyTestHooks(mockPage({ seed }), { seed: 1 }), /requires a seed function/);
  }
  let seeded = false;
  await assert.rejects(applyTestHooks(mockPage({ seed() { seeded = true; } }), { seed: 1, state: 'boss' }), /setState function/);
  assert.equal(seeded, false);
});

test('rejects no-op, missing, malformed and mismatched acknowledgements', async () => {
  for (const acknowledgement of [undefined, null, false, true, 'boss', {}, [], { state: 'active-play' }, { state: null }]) {
    const page = mockPage({ setState() { return acknowledgement; } });
    await assert.rejects(applyTestHooks(page, { state: 'boss' }), /must acknowledge/);
  }
  await assert.rejects(applyTestHooks(mockPage({ async setState() {} }), { state: 'boss' }), /must acknowledge/);
});

test('unknown states and rejected asynchronous setup propagate as failures', async () => {
  await assert.rejects(applyTestHooks(mockPage({ setState(name) { throw new Error(`Unknown test state: ${name}`); } }),
    { state: 'unknown' }), /Unknown test state: unknown/);
  await assert.rejects(applyTestHooks(mockPage({ async setState() { throw new Error('Model failed to load'); } }),
    { state: 'boss' }), /Model failed to load/);
});

test('seed-only requests await seeding without claiming a verified state', async () => {
  let seeded = false;
  const page = mockPage({ async seed() { await Promise.resolve(); seeded = true; } });
  assert.deepEqual(await applyTestHooks(page, { seed: 123 }), { requestedState: null, appliedState: null });
  assert.equal(seeded, true);
});

test('a failed seed prevents state setup', async () => {
  let stateCalled = false;
  const page = mockPage({
    async seed() { throw new Error('Seed failed'); },
    setState(name) { stateCalled = true; return { state: name }; },
  });
  await assert.rejects(applyTestHooks(page, { state: 'boss', seed: 123 }), /Seed failed/);
  assert.equal(stateCalled, false);
});

test('non-settling hooks time out rather than allowing an unverified capture', async () => {
  await assert.rejects(applyTestHooks(mockPage({ setState() { return new Promise(() => {}); } }),
    { state: 'boss', timeoutMs: 10 }), /did not finish within 10ms/);
  await assert.rejects(applyTestHooks(mockPage({ seed() { return new Promise(() => {}); } }),
    { seed: 1, timeoutMs: 10 }), /did not finish within 10ms/);
});

test('capture freezes immediately after async setup, before optional hooks and render frames', async () => {
  const events = [];
  let paused = false;
  const hooks = {
    async setState(name) {
      events.push('state-start');
      await new Promise((resolve) => setImmediate(resolve));
      events.push('state-ready');
      return { state: name };
    },
    async setReducedMotion(enabled) { assert.equal(enabled, true); assert.equal(paused, true); events.push('reduce-motion'); },
    async hideDebugUi(hidden) { assert.equal(hidden, true); assert.equal(paused, true); events.push('hide-debug'); },
    async setPausedForScreenshot(value) {
      paused = value;
      events.push(value ? 'pause' : 'unpause');
      await new Promise((resolve) => setImmediate(resolve));
      events.push(value ? 'pause-ready' : 'unpause-ready');
    },
  };
  const applied = await prepareCapture(mockPage(hooks, events), { state: 'boss', wait: 15 });
  assert.deepEqual(applied, { requestedState: 'boss', appliedState: 'boss' });
  assert.deepEqual(events, ['unpause', 'unpause-ready', 'state-start', 'state-ready', 'pause', 'pause-ready', 'reduce-motion', 'hide-debug', 'frame', 'frame']);
});

test('named captures prevent state drift during settling and keep frozen frames rendering', async () => {
  let state = 'initial';
  let paused = false;
  let transitionAttempted = false;
  let frames = 0;
  const hooks = {
    async setState(name) {
      await new Promise((resolve) => setImmediate(resolve));
      state = name;
      setTimeout(() => {
        transitionAttempted = true;
        if (!paused) state = 'complete';
      }, 0);
      return { state: name };
    },
    setPausedForScreenshot(value) { paused = value; },
  };
  const page = mockPage(hooks, [], Promise.resolve(), {
    requestAnimationFrame(fn) {
      return setImmediate(() => {
        assert.equal(paused, true);
        assert.equal(state, 'active-play');
        frames += 1;
        fn(0);
      });
    },
  });
  const applied = await prepareCapture(page, { state: 'active-play', wait: 20 });
  assert.equal(transitionAttempted, true, 'the settling interval must exercise the potential transition');
  assert.equal(applied.appliedState, state);
  assert.equal(frames, 2);
  assert.equal(paused, true, 'state stays frozen for pixel inspection and screenshots');
});

test('named captures require a pause function before mutating seed or state', async () => {
  for (const pause of [undefined, null, false, 'pause', {}]) {
    const hooks = {
      seed() { assert.fail('seed must not run without a pause hook'); },
      setState() { assert.fail('state must not run without a pause hook'); },
      setPausedForScreenshot: pause,
    };
    await assert.rejects(prepareCapture(mockPage(hooks), { state: 'active-play', seed: 1, wait: 0 }), /requires a setPausedForScreenshot function/);
  }
});

test('bot setup does not call pause or optional screenshot hooks', async () => {
  const hooks = {
    setState(name) { return { state: name }; },
    setPausedForScreenshot() { assert.fail('bot setup must remain unpaused'); },
    setReducedMotion() { assert.fail('bot setup must not change animation'); },
    hideDebugUi() { assert.fail('bot setup must not change UI'); },
  };
  assert.deepEqual(await applyTestHooks(mockPage(hooks), { state: 'active-play' }),
    { requestedState: 'active-play', appliedState: 'active-play' });
});

test('all post-setup readiness operations share a bounded preparation deadline', async (t) => {
  for (const stage of ['unpause', 'pause', 'reduced-motion', 'debug-ui', 'fonts', 'first-frame', 'second-frame', 'settle']) {
    await t.test(stage, async () => {
      const never = () => new Promise(() => {});
      const hooks = {
        setState(name) { return { state: name }; },
        setPausedForScreenshot(paused) {
          if (stage === (paused ? 'pause' : 'unpause')) return never();
        },
        setReducedMotion() { if (stage === 'reduced-motion') return never(); },
        hideDebugUi() { if (stage === 'debug-ui') return never(); },
      };
      let frames = 0;
      const page = mockPage(hooks, [], stage === 'fonts' ? never() : Promise.resolve(), {
        requestAnimationFrame(fn) {
          frames += 1;
          if (stage === 'first-frame' || stage === 'second-frame' && frames === 2) return undefined;
          return setImmediate(fn);
        },
      });
      await assert.rejects(prepareCapture(page, { state: 'active-play', wait: stage === 'settle' ? 100 : 0, timeoutMs: 15 }),
        /Capture preparation did not finish within 15ms/);
    });
  }
});

test('fonts and render frames are bounded for captures without a named state too', async () => {
  await assert.rejects(prepareCapture(mockPage(undefined, [], new Promise(() => {})), { timeoutMs: 10 }),
    /Capture preparation did not finish within 10ms/);
});

test('host deadline handles a browser evaluate that never responds', async () => {
  const page = { evaluate() { return new Promise(() => {}); } };
  await assert.rejects(prepareCapture(page, { state: 'active-play', timeoutMs: 10 }), /Capture preparation did not finish within 10ms/);
  await assert.rejects(applyTestHooks(page, { seed: 1, timeoutMs: 10 }), /Test hooks did not finish within 10ms/);
});

test('preparation uses one total deadline instead of restarting it for each hook', async () => {
  const delay = () => new Promise((resolve) => setTimeout(resolve, 30));
  const hooks = {
    async setState(name) { await delay(); return { state: name }; },
    setPausedForScreenshot() {},
    setReducedMotion: delay,
  };
  await assert.rejects(prepareCapture(mockPage(hooks), { state: 'active-play', timeoutMs: 45 }),
    /Capture preparation did not finish within 45ms/);
});

test('a timed-out hook cannot resume later preparation steps', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout', 'Date'] });
  let finishHook;
  let enterHook;
  const entered = new Promise((resolve) => { enterHook = resolve; });
  let nextStepCalled = false;
  const hooks = {
    setState(name) { return { state: name }; },
    setPausedForScreenshot() {},
    setReducedMotion() { return new Promise((resolve) => { finishHook = resolve; enterHook(); }); },
    hideDebugUi() { nextStepCalled = true; },
  };
  // The host can time out before the browser runs its own timer, so that one never fires here.
  const page = mockPage(hooks, [], Promise.resolve(), { Date, setTimeout: () => 0 });
  const rejected = assert.rejects(prepareCapture(page, { state: 'active-play', timeoutMs: 15 }),
    /did not finish within 15ms/);
  await entered;
  t.mock.timers.tick(15);
  await rejected;
  finishHook();
  await new Promise(setImmediate);
  assert.equal(nextStepCalled, false);
});

test('legacy and seed-only capture do not silently enable optional screenshot controls', async () => {
  const events = [];
  const hooks = {
    seed() { events.push('seed'); },
    setReducedMotion() { assert.fail('not a named-state capture'); },
    setPausedForScreenshot() { assert.fail('not a named-state capture'); },
  };
  const applied = await prepareCapture(mockPage(hooks, events), { seed: 1, wait: 0 });
  assert.deepEqual(applied, { requestedState: null, appliedState: null });
  assert.deepEqual(events, ['seed', 'frame', 'frame']);
  assert.deepEqual(await prepareCapture(mockPage(undefined), { wait: 0 }), { requestedState: null, appliedState: null });
});

test('failed state capture reports requested state and run ID without claiming or taking a screenshot', async () => {
  const events = [];
  const args = parseArgs(['--state', 'boss', '--run-id', 'current-run', '--mobile']);
  const report = await inspectPage(mockPage({ setState() {}, setPausedForScreenshot() {} }, events), args);
  assert.equal(report.url, args.url);
  assert.equal(report.mode, 'mobile');
  assert.equal(report.requestedState, 'boss');
  assert.equal(report.appliedState, null);
  assert.equal(report.state, null);
  assert.equal(report.runId, 'current-run');
  assert.equal(report.screenshotPath, null);
  assert.equal(report.seed, null);
  assert.equal(report.gpu, null);
  assert.equal(report.result.ok, false);
  assert.equal(report.result.reason, 'capture-failed');
  assert.match(report.result.error, /must acknowledge/);
  assert.deepEqual(report.consoleErrors, []);
  assert.deepEqual(report.pageErrors, []);
  assert.deepEqual(events, ['navigate', 'canvas-visible']);
});

test('post-setup failure reports no applied state or screenshot', async () => {
  const events = [];
  const hooks = {
    setState(name) { return { state: name }; },
    setPausedForScreenshot() {},
    setReducedMotion() { return new Promise(() => {}); },
  };
  const args = { ...parseArgs(['--state', 'boss', '--run-id', 'current-run']), timeoutMs: 15 };
  const report = await inspectPage(mockPage(hooks, events), args);
  assert.equal(report.requestedState, 'boss');
  assert.equal(report.appliedState, null);
  assert.equal(report.state, null);
  assert.equal(report.screenshotPath, null);
  assert.equal(report.result.ok, false);
  assert.match(report.result.error, /Capture preparation did not finish within 15ms/);
  assert.deepEqual(events, ['navigate', 'canvas-visible']);
});

test('failed seed-only capture retains the legacy null run ID and no state', async () => {
  const report = await inspectPage(mockPage({}), parseArgs(['--seed', '0']));
  assert.equal(report.requestedState, null);
  assert.equal(report.appliedState, null);
  assert.equal(report.state, null);
  assert.equal(report.runId, null);
  assert.equal(report.seed, 0);
  assert.equal(report.result.ok, false);
  assert.equal(report.screenshotPath, null);
});

test('settle wait defaults to zero for frozen named states and 750ms for current-view captures', () => {
  assert.equal(parseArgs([]).wait, null);
  assert.equal(settleWait(null, 'active-play'), 0);
  assert.equal(settleWait(null, null), 750);
  assert.equal(settleWait(40, 'active-play'), 40);
});

test('manifest mode rejects single-capture flags and reads declared captures', () => {
  for (const flag of [['--state', 'boss'], ['--mobile'], ['--run-id', 'x'], ['--out', 'dir']]) {
    assert.throws(() => parseArgs(['--manifest', 'artifacts/evidence.json', ...flag]), /--manifest declares each capture/);
  }
  const captures = readManifestCaptures({
    version: 1,
    runId: 'pass-1',
    captures: [
      { mode: 'desktop', state: 'active-play', report: 'artifacts/pass-1/desktop-active-play.json' },
      { mode: 'mobile', state: null, report: 'artifacts/pass-1/mobile.json' },
    ],
  });
  assert.deepEqual(captures[0], { mobile: false, state: 'active-play', runId: 'pass-1',
    reportPath: 'artifacts/pass-1/desktop-active-play.json', screenshotPath: 'artifacts/pass-1/desktop-active-play.png' });
  assert.equal(captures[1].mobile, true);
  assert.equal(captures[1].state, null);
});

test('a preview manifest rejects the development URL before any browser work', () => {
  const targetUrl = 'http://127.0.0.1:4188/';
  const manifest = { version: 1, runId: 'preview', targetUrl,
    captures: [{ mode: 'desktop', state: null, report: 'artifacts/preview.json' }] };
  assert.throws(() => readManifestCaptures(manifest, parseArgs([]).url), /targetUrl/);
  assert.equal(readManifestCaptures(manifest, targetUrl)[0].targetUrl, targetUrl);
});

test('manifest captures are validated before any browser work', () => {
  const base = { version: 1, runId: 'pass-1' };
  assert.throws(() => readManifestCaptures({ ...base, captures: [] }), /nonempty captures/);
  assert.throws(() => readManifestCaptures({ ...base, runId: '../x', captures: [{}] }), /safe/);
  assert.throws(() => readManifestCaptures({ ...base, captures: [{ mode: 'tablet', state: null, report: 'a.json' }] }), /desktop or mobile/);
  assert.throws(() => readManifestCaptures({ ...base, captures: [{ mode: 'desktop', report: 'a.json' }] }), /requires state/);
  assert.throws(() => readManifestCaptures({ ...base, captures: [{ mode: 'desktop', state: '../boss', report: 'a.json' }] }), /safe/);
  assert.throws(() => readManifestCaptures({ ...base, captures: [{ mode: 'desktop', state: null, report: 'a.png' }] }), /\.json path/);
});

test('manifest outputs cannot collide through case, relative segments or path separators', () => {
  for (const report of ['out/game.json', 'Out/Game.json', './out/game.json', 'out\\game.json', 'out/a/../game.json']) {
    assert.throws(() => readManifestCaptures({
      runId: 'pass-1', captures: [
        { mode: 'desktop', state: null, report: 'out/game.json' },
        { mode: 'mobile', state: null, report },
      ],
    }), /duplicate|collision/i, report);
  }
});

test('a report cannot overwrite an image through another name for the same file', async (t) => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'inspector-outputs-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const imagePath = path.join(dir, 'first.png');
  const alias = path.join(dir, 'second.json');
  await writeFile(imagePath, 'previous capture');
  await link(imagePath, alias);
  for (const report of [alias, imagePath]) {
    assert.throws(() => readManifestCaptures({
      runId: 'pass-1', captures: [
        { mode: 'desktop', state: null, report: path.join(dir, 'first.json') },
        { mode: 'mobile', state: null, report },
      ],
    }), /duplicate|collision/i);
  }
});

test('new outputs cannot collide through a linked folder or file', async (t) => {
  const dir = await mkdtemp(path.join(os.tmpdir(), 'inspector-links-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const at = (...names) => path.join(dir, ...names);
  await mkdir(at('images', 'inner'), { recursive: true });
  await symlink(at('images'), at('alias'), 'junction');
  const read = (...reports) => readManifestCaptures({ runId: 'pass-1',
    captures: reports.map((report) => ({ mode: 'desktop', state: null, report })) });
  const collisions = [
    [at('images', 'sample.json'), at('alias', 'sample.json')],
    [at('images', 'new', 'deep', 'sample.json'), at('alias', 'new', 'deep', 'sample.json')],
    [at('images', 'sample.json'), path.relative('.', at('alias', 'sample.json'))],
    [at('images', '\u039f\u03a3.json'), at('alias', '\u03bf\u03c3.json')],
    [at('caf\u00e9.json'), at('cafe\u0301.json')],
    [at('\uc815\uc6d0.json'), at('\uc815\uc6d0'.normalize('NFD') + '.json')],
  ];
  if (process.platform !== 'win32') {
    await symlink('images/later.json', at('dangling.json'));
    await symlink('images/inner', at('inside'));
    collisions.push([at('images', 'later.json'), at('dangling.json')],
      [at('images', 'sample.json'), `${dir}/inside/../sample.json`],
      [at('images', 'inner', 'sample.json'), `${dir}/missing/../inside/sample.json`]);
    assert.equal(read(at('sample.json'), `${dir}/missing/../inside/../sample.json`).length, 2);
  }
  for (const reports of collisions) assert.throws(() => read(...reports), /duplicate output path/, reports[1]);
  assert.equal(read(at('images', 'first.json'), at('alias', 'second.json'), at('sample.json')).length, 3);
  assert.equal(read(at('Ma\u00dfe.json'), at('Masse.json')).length, 2);
});

test('browser errors are counted in full but stored deduplicated and capped', async () => {
  const listeners = {};
  const page = { ...mockPage({ setState() {}, setPausedForScreenshot() {} }), on(event, fn) { listeners[event] = fn; } };
  const pending = inspectPage(page, parseArgs(['--state', 'boss']));
  for (let i = 0; i < 50; i += 1) listeners.console({ type: () => 'error', text: () => (i < 30 ? `error ${i}` : 'error 0') });
  listeners.console({ type: () => 'error', text: () => 'x'.repeat(2000) });
  listeners.pageerror(new Error('boom'));
  const report = await pending;
  assert.equal(report.consoleErrorCount, 51);
  assert.equal(report.consoleErrors.length, 20);
  assert.equal(report.pageErrorCount, 1);
  assert.deepEqual(report.pageErrors, ['boom']);
});

test('summary is one line with status, metrics, budget and file paths', () => {
  const report = {
    mode: 'mobile', requestedState: 'active-play', runId: 'pass-1', screenshotPath: 'artifacts/p/mobile-active-play.png',
    gpu: { renderer: 'ANGLE (Apple)', softwareRendered: false }, consoleErrors: [], pageErrors: [],
    consoleErrorCount: 0, pageErrorCount: 0,
    result: { ok: true, metrics: { colorEntropyBits: 4.2, edgeDensity: 0.081, luminance: { contrast: 131 }, dominantColorShare: 0.2 },
      renderBudget: { rows: [{ metric: 'calls', actual: 180, limit: 150, ok: false }, { metric: 'triangles', actual: 1, limit: 2, ok: true }] } },
  };
  const line = summarize(report, 'artifacts/p/mobile-active-play.json');
  assert.doesNotMatch(line, /\n/);
  assert.match(line, /^PASS mobile active-play run=pass-1 gpu=hardware entropy=4.2 edges=0.081 contrast=131 dominant=0.2 over-budget=calls:180>150/);
  assert.match(line, /report=artifacts\/p\/mobile-active-play.json png=artifacts\/p\/mobile-active-play.png$/);
  const failed = summarize({ ...report, consoleErrorCount: 3, consoleErrors: ['bad texture'], result: { ok: false, reason: 'capture-failed', error: 'hook timeout' } }, 'r.json');
  assert.match(failed, /^FAIL mobile active-play .*reason=capture-failed error="hook timeout".*consoleErrors=3 first="bad texture"/);
});
