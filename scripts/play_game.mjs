// Called by evaluate_gameplay.py against an isolated static production build.
import assert from 'node:assert/strict';
import { join } from 'node:path';
import { readRelayHud } from './relay_hud.mjs';

function unavailable(error) {
  console.error(error);
  console.error('NOT RUN: Browser prerequisite unavailable:', error.message.split('\n')[0]);
  process.exit(2);
}

const { chromium, expect } = await import('@playwright/test').catch(unavailable);
const { PNG } = await import('pngjs').catch(unavailable);
const [game, mode, url, folder] = process.argv.slice(2);
const touch = mode === 'touch';
const waitLimit = 12000;
const state = page => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__);
const capture = (page, name) => page.screenshot({ path: join(folder, name + '.png') });

class NotRun extends Error {}

function diagnostic(data, path) {
  const value = path.split('.').reduce((current, key) => current?.[key], data);
  if (value === undefined) throw new NotRun(`Missing diagnostics field: ${path}`);
  return value;
}

async function waitForObservation(page, condition, argument) {
  const deadline = Date.now() + waitLimit;
  while (true) {
    const handle = await page.waitForFunction(condition, argument);
    const result = await handle.jsonValue();
    if (!result.missing) return result;
    // A game can publish a field a few frames after the screen that needs it.
    if (Date.now() > deadline) throw new NotRun(`Missing diagnostics field: ${result.missing}`);
    await page.waitForTimeout(20);
  }
}

function waitForFrame(page, after) {
  return waitForObservation(page, previous => {
    const frame = window.__THREE_GAME_DIAGNOSTICS__?.frame;
    return frame === undefined ? { missing: 'frame' } : frame > previous;
  }, after);
}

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
  try {
    const response = await page.goto(target);
    if (!response?.ok()) throw new Error('Failed to load ' + target);
    await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__?.frame > 2);
  } catch (error) {
    throw new NotRun(`Loading game or waiting for diagnostics.frame: ${error.message}`);
  }
  assert.equal(page.url(), target);
  if (game === 'relay') {
    assert.equal(await page.evaluate(() => !!window.__THREE_GAME_TEST_HOOKS__), false,
      'Relay test hooks exposed at ' + target);
    assert.equal(await page.locator('.lil-gui').count(), 0, 'Relay tuning panel exposed at ' + target);
    console.log('No Relay development controls at', target);
  }
}

async function relayState(page) {
  const { diagnostics, displayed } = await page.evaluate(readRelayHud, '#timer-value');
  const elapsed = diagnostic(diagnostics, 'elapsed');
  const frame = diagnostics.frame ?? 'unknown';
  assert(Number.isFinite(elapsed), 'Invalid clock at frame ' + frame);
  const expected = [Math.floor(elapsed / 60), Math.floor(elapsed % 60)]
    .map(n => String(n).padStart(2, '0')).join(':');
  assert.equal(displayed, expected,
    `Relay timer HUD at frame ${frame} expected ${expected}, saw ${displayed ?? 'no visible timer'}`);
  return { elapsed, read: field => diagnostic(diagnostics, field) };
}

async function expectHudText(page, selector, text, message) {
  // Keep the exact copy contract while allowing CSS to capitalize visible text.
  await expect(page.locator(selector), message).toHaveText(text);
  await expect.poll(async () => {
    const { displayed } = await page.evaluate(readRelayHud, selector);
    return displayed?.toLowerCase();
  }, { message }).toBe(text.toLowerCase());
}

// On a slow machine many frames pass between two samples. Keeping them all lets
// a pickup be judged on the frame where the score changed.
function recordFrames(page) {
  return page.evaluateHandle(() => {
    const frames = [];
    const record = () => {
      const { elapsed, score, complete, player } = window.__THREE_GAME_DIAGNOSTICS__ ?? {};
      const position = { x: player?.position?.x, z: player?.position?.z };
      frames.push({ elapsed, score, complete, player: { position } });
      requestAnimationFrame(record);
    };
    requestAnimationFrame(record);
    return frames;
  });
}

async function relay(page) {
  const completionText = 'Relay grid online';
  await expectHudText(page, '#score-value', '0', 'Starting score');
  await expectHudText(page, '#status-line', 'Collect relays', 'Starting HUD');
  const initial = await relayState(page);
  assert.equal(initial.read('score'), 0);
  assert.equal(initial.read('complete'), false);
  let pickupElapsed = initial.elapsed;
  let shownElapsed = initial.elapsed;
  const recorded = await recordFrames(page);
  const frames = [];
  await checkCanvas(page);
  await capture(page, 'start');

  // Steer by observation. The game continues to simulate between input events.
  const stick = touch && await finger(page, '#touch-stick');
  const keys = ['KeyD', 'KeyA', 'KeyS', 'KeyW'];
  let held = [];
  // A slow machine releases the controls late. In this order the player does not
  // coast from one relay straight into another.
  const targets = [[4.5, 3.8], [-3, -5], [-1.5, 4.7], [-7.5, 3.5],
    [-8, -4], [3, -4.8], [8, -3], [8.2, 1.4]];
  for (const [i, [x, z]] of targets.entries()) {
    const pickup = i + 1;
    const final = pickup === targets.length;
    let lastElapsed = pickupElapsed;
    if (touch) await stick('touchStart');
    try {
      const deadline = Date.now() + 12000;
      while (true) {
        const d = await relayState(page);
        if (d.read('score') < targets.length) shownElapsed = d.elapsed;
        frames.push(...await recorded.evaluate(list => list.splice(0)));
        let contact;
        while (!contact && frames.length) {
          const frame = frames.shift();
          const elapsed = diagnostic(frame, 'elapsed');
          assert(elapsed >= lastElapsed,
            `Invalid clock on the way to pickup ${pickup} (${lastElapsed} -> ${elapsed})`);
          if (diagnostic(frame, 'score') === i) lastElapsed = elapsed;
          else contact = frame;
        }
        if (contact) {
          const { score, elapsed } = contact;
          assert.equal(score, pickup, 'One pickup must count once');
          assert(Math.hypot(x - diagnostic(contact, 'player.position.x'),
            z - diagnostic(contact, 'player.position.z')) < 1.6,
          'Score changed away from the expected relay');
          assert.equal(diagnostic(contact, 'complete'), final, 'Completion must match the eighth pickup');
          console.log('pickup', score, contact.player.position, elapsed);
          // A clock that resumed on contact could already have ticked on this frame.
          assert(lastElapsed > pickupElapsed,
            `Clock did not advance from score ${i} to ${pickup} (${pickupElapsed} -> ${lastElapsed})`);
          if (final) {
            assert(Math.floor(shownElapsed) > Math.floor(initial.elapsed),
              'No visible timer tick observed before completion');
          }
          pickupElapsed = elapsed;
          break;
        }
        assert(Date.now() < deadline, 'Unreachable relay ' + pickup);
        const dx = x - d.read('player.position.x');
        const dz = z - d.read('player.position.z');
        if (touch) {
          const length = Math.max(1, Math.hypot(dx, dz));
          await stick('touchMove', dx / length, dz / length);
        } else {
          const wanted = keys.filter((_, k) => [dx, -dx, dz, -dz][k] > 0.55);
          for (const key of held) if (!wanted.includes(key)) await page.keyboard.up(key);
          for (const key of wanted) if (!held.includes(key)) await page.keyboard.down(key);
          held = wanted;
        }
        await waitForFrame(page, d.read('frame'));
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
  await waitForFrame(page, end.read('frame') + 5);
  assert.equal((await relayState(page)).elapsed, end.elapsed, 'Clock continued after completion');
  await expectHudText(page, '#score-value', '8', 'Final score');
  await capture(page, 'finish');
  return 'The HUD timer tracked play and each pickup scored once. Completion appeared and the clock stopped at eight.';
}

async function enterMatch(page) {
  const activate = async () => {
    const button = page.locator('#menu button:focus');
    await expect(button).toBeInViewport();
    await expect(button).toBeEnabled();
    if (!touch) return page.keyboard.press('Enter');
    // tap() waits for the element to stop moving, which a looping cue never does.
    const box = await button.boundingBox();
    await page.touchscreen.tap(box.x + box.width / 2, box.y + box.height / 2);
  };
  const start = page.locator('[data-intent="start"]');
  await start.waitFor({ state: 'visible' });
  await expect(start).toBeFocused();
  await capture(page, 'start');
  const menus = ['teamSelect', 'versus', 'match'];
  const entered = [];
  const ready = previous => waitForObservation(page, before => {
    const screen = window.__THREE_GAME_DIAGNOSTICS__?.screen;
    if (screen === undefined) return { missing: 'screen' };
    if (screen === 'match') return { screen };
    if (!document.querySelector('#menu button:enabled:focus')) return false;
    // Story presses can finish a line or turn a page without changing screen or button.
    const text = document.querySelector('#story-text')?.textContent;
    const complete = !!document.querySelector('.story.complete');
    if (before && screen === before.screen && text === before.text && complete === before.complete) return false;
    return { screen, text, complete };
  }, previous);
  let current = await ready();
  for (let step = 0; step < 60 && entered.at(-1) !== 'match'; step += 1) {
    const before = current;
    await activate();
    current = await ready(before);
    const { screen } = current;
    if (screen !== before.screen) {
      entered.push(screen);
      console.log('entered', screen);
    }
  }
  assert.deepEqual(entered.filter(screen => menus.includes(screen)), menus,
    `Expected ${menus.join(' > ')}, entered ${entered.join(' > ')}; the adapter may not match a redesign`);
}

async function flameDodge(page) {
  try {
    await enterMatch(page);
  } catch (error) {
    if (error.name !== 'TimeoutError') throw error;
    throw new NotRun(`Flame Dodge adapter timed out waiting for the menus: ${error.message}`);
  }
  await waitForObservation(page, () => {
    const phase = window.__THREE_GAME_DIAGNOSTICS__?.phase;
    return phase === undefined ? { missing: 'phase' } : phase === 'play';
  });
  await expect(page.locator('#hud')).toBeVisible();
  await expect(page.locator('#touch-controls')).toBeVisible({ visible: touch });
  const start = await state(page);
  assert.equal(diagnostic(start, 'inputMode'), mode);
  assert.equal(diagnostic(start, 'cameraMode'), touch ? 'behind' : 'side');
  assert.equal(diagnostic(start, 'team'), 'flares');
  assert(diagnostic(start, 'player.hasBall'));
  const startX = diagnostic(start, 'player.position.x');
  const stick = touch && await finger(page, '#touch-stick');
  if (touch) await stick('touchStart', 0, 1);
  else await page.keyboard.down('KeyA');
  try {
    await waitForObservation(page, start => {
      const x = window.__THREE_GAME_DIAGNOSTICS__?.player?.position?.x;
      return x === undefined ? { missing: 'player.position.x' } : x < start - 0.4;
    }, startX);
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
  assert.equal(diagnostic(paused, 'screen'), 'paused');
  await capture(page, 'pause');
  await waitForFrame(page, diagnostic(paused, 'frame') + 3);
  const still = await state(page);
  const pausedAt = diagnostic(paused, 'elapsed');
  assert.equal(diagnostic(still, 'elapsed'), pausedAt);
  for (const field of ['player.position.x', 'player.position.z']) {
    assert.equal(diagnostic(still, field), diagnostic(paused, field));
  }
  const position = diagnostic(paused, 'player.position');
  assert.deepEqual(diagnostic(still, 'player.position'), position);
  console.log('paused', pausedAt, position);
  if (touch) await resume.tap();
  else await page.keyboard.press('Escape');
  await expect(page.locator('#menu')).toBeHidden();
  await waitForObservation(page, t => {
    const elapsed = window.__THREE_GAME_DIAGNOSTICS__?.elapsed;
    return elapsed === undefined ? { missing: 'elapsed' } : elapsed > t;
  }, pausedAt);
  const shoot = touch && await finger(page, '#btn-throw');
  if (touch) await shoot('touchStart');
  else await page.keyboard.down('KeyJ');
  try {
    const charge = await waitForObservation(page, () => {
      const charge = window.__THREE_GAME_DIAGNOSTICS__?.player?.charge;
      return charge === undefined ? { missing: 'player.charge' } : charge > 0.3 && charge;
    });
    console.log('charged', charge);
  } finally {
    if (touch) await shoot('touchEnd');
    else await page.keyboard.up('KeyJ');
  }
  const { ball } = await waitForObservation(page, () => {
    const ball = window.__THREE_GAME_DIAGNOSTICS__?.ball;
    if (ball?.mode === undefined) return { missing: 'ball.mode' };
    if (ball.mode !== 'shot') return false;
    if (ball.ownerTeam === undefined) return { missing: 'ball.ownerTeam' };
    return ball.ownerTeam === 0 && { ball };
  });
  console.log('shot', ball);
  await capture(page, 'shot');
  return 'Default team started, moved, froze under pause, resumed and launched a charged shot.';
}

const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] }).catch(unavailable);
console.log('Chromium', browser.version(), game, mode);
const errors = [];
let page;
try {
  page = await browser.newPage({
    viewport: touch ? { width: 390, height: 844 } : { width: 1280, height: 720 },
    hasTouch: touch, isMobile: touch, serviceWorkers: 'block',
  });
  page.setDefaultTimeout(waitLimit);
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
  if (!errors.length && (error instanceof NotRun || error.name === 'TimeoutError')) {
    console.error('NOT RUN:', error.message.split('\n')[0]);
    process.exitCode = 2;
  } else {
    process.exitCode = 1;
  }
  if (page && !page.isClosed()) await capture(page, 'failure').catch(console.error);
} finally {
  await browser.close();
}
