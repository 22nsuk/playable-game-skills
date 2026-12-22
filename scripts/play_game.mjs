// Called by evaluate_gameplay.py against an isolated static production build.
import assert from 'node:assert/strict';
import { join } from 'node:path';
import { chromium, expect } from '@playwright/test';
import { PNG } from 'pngjs';

const [game, mode, url, folder] = process.argv.slice(2);
const touch = mode === 'touch';
const state = page => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__);
const capture = (page, name) => page.screenshot({ path: join(folder, name + '.png') });

async function checkCanvas(page) {
  const canvas = page.locator('#game-canvas');
  await expect(canvas).toBeVisible();
  const { data } = PNG.sync.read(await canvas.screenshot());
  const colors = new Set();
  for (let i = 0; i < data.length; i += 4 * 61) {
    colors.add(data.readUInt32BE(i) & 0xf8f8f800);
  }
  assert(colors.size > 8, 'Blank or nearly uniform gameplay canvas');
}

async function finger(page, selector) {
  const control = page.locator(selector);
  await expect(control).toBeInViewport();
  const box = await control.boundingBox();
  const session = await page.context().newCDPSession(page);
  return (type, x = 0, y = 0) => session.send('Input.dispatchTouchEvent', {
    type,
    touchPoints: type === 'touchEnd' ? [] : [{
      x: box.x + box.width * (0.5 + 0.4 * x),
      y: box.y + box.height * (0.5 + 0.4 * y),
    }],
  });
}

async function loadGame(page, target) {
  const response = await page.goto(target);
  assert(response?.ok(), 'Failed to load ' + target);
  await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__?.frame > 2);
  assert.equal(page.url(), target);
  if (game === 'relay') {
    assert.equal(await page.evaluate(() => !!window.__THREE_GAME_TEST_HOOKS__), false,
      'Relay test hooks exposed at ' + target);
    assert.equal(await page.locator('.lil-gui').count(), 0, 'Relay tuning panel exposed at ' + target);
    console.log('No Relay development controls at', target);
  }
}

// Runs in Chromium. Read the clock and diagnostics in one task so a second
// cannot roll over between reads. A display:contents wrapper has no own box.
function readRelayHud(selector) {
  function hasInk(fill) {
    if (fill.startsWith('rgb(')) return true; // Chromium serializes opaque sRGB this way.
    // Let the browser parse alpha, including wide-gamut colors.
    const pixel = new OffscreenCanvas(1, 1).getContext('2d');
    pixel.fillStyle = fill;
    pixel.fillRect(0, 0, 1, 1);
    return pixel.getImageData(0, 0, 1, 1).data[3] > 0;
  }

  function visibleRun(node) {
    const style = getComputedStyle(node.parentElement);
    if (style.visibility !== 'visible' || !hasInk(style.webkitTextFillColor || style.color)) return false;

    // Intersect the text range with the viewport and clipping ancestors.
    let left = 0, top = 0, right = innerWidth, bottom = innerHeight;
    let nextClip = node.parentElement;
    for (let box = node.parentElement; box; box = box.parentElement) {
      const css = getComputedStyle(box);
      const hasBox = css.display !== 'contents';
      if (hasBox && (css.opacity === '0' || css.contentVisibility === 'hidden')) return false;

      // Follow the containing block for overflow. Check opacity on the full DOM path.
      // Chromium reports a null offsetParent for viewport-fixed elements.
      if (box !== nextClip) continue;
      const positioned = hasBox && (css.position === 'absolute' || css.position === 'fixed');
      nextClip = positioned ? box.offsetParent : box.parentElement;
      if (!hasBox || (css.overflowX === 'visible' && css.overflowY === 'visible')) continue;
      const bounds = box.getBoundingClientRect();
      if (css.overflowX !== 'visible') {
        left = Math.max(left, bounds.left);
        right = Math.min(right, bounds.right);
      }
      if (css.overflowY !== 'visible') {
        top = Math.max(top, bounds.top);
        bottom = Math.min(bottom, bounds.bottom);
      }
    }
    const range = document.createRange();
    range.selectNodeContents(node);
    return [...range.getClientRects()].some(rect =>
      Math.max(left, rect.left) < Math.min(right, rect.right) &&
      Math.max(top, rect.top) < Math.min(bottom, rect.bottom));
  }

  const diagnostics = window.__THREE_GAME_DIAGNOSTICS__;
  const element = document.querySelector(selector);
  if (!element) return { diagnostics, displayed: null };
  const nodes = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
    if (node.data.trim() && !visibleRun(node)) return { diagnostics, displayed: null };
  }
  return { diagnostics, displayed: element.innerText.trim().replace(/\s+/g, ' ') };
}

async function relayState(page) {
  const { diagnostics, displayed } = await page.evaluate(readRelayHud, '#timer-value');
  const { elapsed, frame } = diagnostics;
  assert(Number.isFinite(elapsed), 'Invalid clock at frame ' + frame);
  const expected = [Math.floor(elapsed / 60), Math.floor(elapsed % 60)]
    .map(n => String(n).padStart(2, '0')).join(':');
  assert.equal(displayed, expected,
    `Relay timer HUD at frame ${frame} expected ${expected}, saw ${displayed ?? 'no visible timer'}`);
  return diagnostics;
}

async function expectHudText(page, selector, text, message) {
  // Keep the exact copy contract while allowing CSS to capitalize visible text.
  await expect(page.locator(selector), message).toHaveText(text);
  await expect.poll(async () => {
    const { displayed } = await page.evaluate(readRelayHud, selector);
    return displayed?.toLowerCase();
  }, { message }).toBe(text.toLowerCase());
}

async function relay(page) {
  const completionText = 'Relay grid online';
  await expectHudText(page, '#score-value', '0', 'Starting score');
  await expectHudText(page, '#status-line', 'Collect relays', 'Starting HUD');
  const initial = await relayState(page);
  assert.equal(initial.score, 0);
  assert.equal(initial.complete, false);
  let pickupElapsed = initial.elapsed;
  await checkCanvas(page);
  await capture(page, 'start');

  // Steer by observation. The game continues to simulate between input events.
  const stick = touch && await finger(page, '#touch-stick');
  const keys = ['KeyD', 'KeyA', 'KeyS', 'KeyW'];
  let held = [];
  const targets = [[4.5, 3.8], [8.2, 1.4], [8, -3], [3, -4.8],
    [-3, -5], [-8, -4], [-7.5, 3.5], [-1.5, 4.7]];
  for (const [i, [x, z]] of targets.entries()) {
    const pickup = i + 1;
    const final = pickup === targets.length;
    let lastElapsed = pickupElapsed;
    if (touch) await stick('touchStart');
    try {
      const deadline = Date.now() + 12000;
      while (true) {
        const d = await relayState(page);
        assert(d.elapsed >= lastElapsed,
          `Invalid clock on the way to pickup ${pickup} (${lastElapsed} -> ${d.elapsed})`);
        if (d.score !== i) {
          assert.equal(d.score, pickup, 'One pickup must count once');
          assert(Math.hypot(x - d.player.position.x, z - d.player.position.z) < 1.6,
            'Score changed away from the expected relay');
          assert.equal(d.complete, final, 'Completion must match the eighth pickup');
          console.log('pickup', d.score, d.player.position, d.elapsed);
          // A clock that resumed after contact could already have ticked by this sample.
          assert(lastElapsed > pickupElapsed,
            `Clock did not advance from score ${i} to ${pickup} (${pickupElapsed} -> ${lastElapsed})`);
          if (final) {
            assert(Math.floor(lastElapsed) > Math.floor(initial.elapsed),
              'No visible timer tick observed before completion');
          }
          pickupElapsed = d.elapsed;
          break;
        }
        lastElapsed = d.elapsed;
        assert(Date.now() < deadline, 'Unreachable relay ' + pickup);
        const dx = x - d.player.position.x;
        const dz = z - d.player.position.z;
        if (touch) {
          const length = Math.max(1, Math.hypot(dx, dz));
          await stick('touchMove', dx / length, dz / length);
        } else {
          const wanted = keys.filter((_, k) => [dx, -dx, dz, -dz][k] > 0.55);
          for (const key of held) if (!wanted.includes(key)) await page.keyboard.up(key);
          for (const key of wanted) if (!held.includes(key)) await page.keyboard.down(key);
          held = wanted;
        }
        await page.waitForFunction(frame => window.__THREE_GAME_DIAGNOSTICS__.frame > frame, d.frame);
      }
    } finally {
      if (touch) await stick('touchEnd');
      for (const key of held) await page.keyboard.up(key);
      held = [];
    }
    await expectHudText(page, '#score-value', String(pickup), 'Visible score at pickup ' + pickup);
    if (!final) {
      // Sample now. Retrying a negative assertion could wait out a premature message.
      const hint = (await page.locator('#status-line').innerText()).trim().replace(/\s+/g, ' ');
      assert.notEqual(hint.toLowerCase(), completionText.toLowerCase(),
        'Early completion HUD at pickup ' + pickup);
    }
    if (pickup === 1) {
      await checkCanvas(page);
      await capture(page, 'play');
    }
    if (pickup === targets.length - 1) await capture(page, 'penultimate');
  }
  await expectHudText(page, '#status-line', completionText, 'Completion HUD');
  const end = await relayState(page);
  assert.equal(end.elapsed, pickupElapsed, 'Clock continued after the eighth pickup');
  await page.waitForFunction(frame => window.__THREE_GAME_DIAGNOSTICS__.frame > frame + 5, end.frame);
  assert.equal((await relayState(page)).elapsed, end.elapsed, 'Clock continued after completion');
  await expectHudText(page, '#score-value', '8', 'Final score');
  await capture(page, 'finish');
  return 'The HUD timer tracked play and each pickup scored once. Completion appeared and the clock stopped at eight.';
}

async function flameDodge(page) {
  const activate = async () => {
    const button = page.locator('#menu button:focus');
    await expect(button).toBeInViewport();
    if (touch) await button.tap();
    else await page.keyboard.press('Enter');
  };
  await expect(page.locator('[data-intent="start"]:focus')).toBeVisible();
  await capture(page, 'start');
  for (const screen of ['teamSelect', 'versus', 'match']) {
    await activate();
    await expect.poll(async () => (await state(page)).screen).toBe(screen);
    console.log('entered', screen);
  }
  await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__.phase === 'play');
  await expect(page.locator('#hud')).toBeVisible();
  await expect(page.locator('#touch-controls')).toBeVisible({ visible: touch });
  const start = await state(page);
  assert.equal(start.inputMode, mode);
  assert.equal(start.cameraMode, touch ? 'behind' : 'side');
  assert.equal(start.team, 'flares');
  assert(start.player.hasBall);
  const stick = touch && await finger(page, '#touch-stick');
  if (touch) await stick('touchStart', 0, 1);
  else await page.keyboard.down('KeyA');
  try {
    await page.waitForFunction(x => window.__THREE_GAME_DIAGNOSTICS__.player.position.x < x - 0.4,
      start.player.position.x);
  } finally {
    if (touch) await stick('touchEnd');
    else await page.keyboard.up('KeyA');
  }
  await checkCanvas(page);
  await capture(page, 'play');
  if (touch) await page.locator('#btn-pause').tap();
  else await page.keyboard.press('Escape');
  const resume = page.locator('[data-intent="resume"]');
  await expect(resume).toBeInViewport();
  const paused = await state(page);
  assert.equal(paused.screen, 'paused');
  await capture(page, 'pause');
  await page.waitForFunction(frame => window.__THREE_GAME_DIAGNOSTICS__.frame > frame + 3, paused.frame);
  const still = await state(page);
  assert.equal(still.elapsed, paused.elapsed);
  assert.deepEqual(still.player.position, paused.player.position);
  console.log('paused', paused.elapsed, paused.player.position);
  if (touch) await resume.tap();
  else await page.keyboard.press('Escape');
  await expect(page.locator('#menu')).toBeHidden();
  await page.waitForFunction(t => window.__THREE_GAME_DIAGNOSTICS__.elapsed > t, paused.elapsed);
  const shoot = touch && await finger(page, '#btn-throw');
  if (touch) await shoot('touchStart');
  else await page.keyboard.down('KeyJ');
  try {
    await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__.player.charge > 0.3);
    console.log('charged', (await state(page)).player.charge);
  } finally {
    if (touch) await shoot('touchEnd');
    else await page.keyboard.up('KeyJ');
  }
  await page.waitForFunction(() => {
    const { ball } = window.__THREE_GAME_DIAGNOSTICS__;
    return ball.mode === 'shot' && ball.ownerTeam === 0;
  });
  console.log('shot', (await state(page)).ball);
  await capture(page, 'shot');
  return 'Default team started, moved, froze under pause, resumed and launched a charged shot.';
}

let browser;
try {
  browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  console.log('Chromium', browser.version(), game, mode);
} catch (error) {
  console.error(error);
  process.exit(2);
}
const errors = [];
let page;
try {
  page = await browser.newPage({
    viewport: touch ? { width: 390, height: 844 } : { width: 1280, height: 720 },
    hasTouch: touch, isMobile: touch, serviceWorkers: 'block',
  });
  page.setDefaultTimeout(12000);
  await page.route('**/*', route => route.request().url().startsWith(url) ? route.continue() : route.abort());
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  if (game === 'relay') await loadGame(page, new URL('?debug', url).href);
  await loadGame(page, url);
  const observed = await ({ relay, 'flame-dodge': flameDodge })[game](page);
  const verifiedUrl = page.url();
  assert.equal(verifiedUrl, url);
  await page.close();
  assert.deepEqual(errors, []);
  console.log(JSON.stringify({ observed, verifiedUrl }));
} catch (error) {
  console.error(error, errors);
  process.exitCode = 1;
  if (page && !page.isClosed()) await capture(page, 'failure').catch(console.error);
} finally {
  await browser.close();
}
