import { expect, test, type Page } from '@playwright/test';

// Checks of the browser host and the view: what the player sees and hears
// around the rules. The rules themselves are checked in tests/rules.ts.

declare global {
  interface Window {
    audioContexts: AudioContext[];
    loseContext: WEBGL_lose_context;
  }
}

const diagnostics = (page: Page) => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__!);

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    const Original = window.AudioContext;
    window.audioContexts = [];
    window.AudioContext = class extends Original {
      constructor() {
        super();
        window.audioContexts.push(this);
      }
    };
  });
  await page.route('**/src/main.ts', (route) => route.fulfill({
    contentType: 'application/javascript',
    body: "import '/tests/game.fixture.ts';",
  }));
  await page.goto('/');
  await page.waitForFunction(() => (window.__THREE_GAME_DIAGNOSTICS__?.frame ?? 0) > 3);
});

test('the player points its nose where it moves', async ({ page }) => {
  // The cone's tip lies 0.25 along its own y axis, 0.83 in front of the body.
  const tip = () => page.evaluate(() => {
    const [body, nose] = window.game['view']['player'].group.children.map((part) => part.matrixWorld.elements);
    const ahead = (axis: number) => Math.round((nose[12 + axis] + nose[4 + axis] * 0.25 - body[12 + axis]) * 10) / 10;
    return { x: ahead(0), z: ahead(2) };
  });
  for (const [key, x, z] of [
    ['ArrowRight', 0.8, 0], ['ArrowLeft', -0.8, 0], ['ArrowUp', 0, -0.8], ['ArrowDown', 0, 0.8],
  ] as const) {
    await page.keyboard.down(key);
    await expect.poll(tip, key).toEqual({ x: expect.closeTo(x, 5), z: expect.closeTo(z, 5) });
    await page.keyboard.up(key);
  }
});

test('the view draws between two steps while HUD and diagnostics show the rules', async ({ page }) => {
  await page.keyboard.down('KeyD');
  const shown = await page.evaluate(() => {
    const { game } = window;
    const loop = game['loop'];
    loop.stop();
    const now = performance.now() + 1000;
    game['run'].elapsedSteps = 59;
    loop.frame(now);
    loop['pending'] = 0;
    loop.frame(now + 25);
    return {
      drawn: game['view']['player'].group.position.x,
      previous: game['previous'].x,
      current: game['run'].x,
      reported: window.__THREE_GAME_DIAGNOSTICS__!.player.position.x,
      elapsed: window.__THREE_GAME_DIAGNOSTICS__!.elapsed,
      steps: game['run'].elapsedSteps,
      timer: document.querySelector('#timer-value')!.textContent,
    };
  });
  await page.keyboard.up('KeyD');
  expect(shown.current).toBeGreaterThan(shown.previous);
  expect(shown.drawn).toBeCloseTo((shown.previous + shown.current) / 2, 6);
  expect(shown.reported).toBe(shown.current);
  expect(shown.elapsed).toBe(shown.steps / 60);
  expect(shown.timer).toBe('00:01');
});

test('losing the graphics pauses game and sound until they return', async ({ page }) => {
  const notice = page.getByRole('alert');
  const sound = () => page.evaluate(() => window.audioContexts[0]?.state);
  await expect(notice).toBeHidden();
  await page.keyboard.down('KeyD');
  await expect.poll(async () => (await diagnostics(page)).player.speed).toBeGreaterThan(3);
  await expect.poll(sound).toBe('running');

  await page.evaluate(() => {
    const canvas = document.querySelector<HTMLCanvasElement>('#game-canvas')!;
    window.loseContext = canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!;
    window.loseContext.loseContext();
  });
  await expect(notice).toBeVisible();
  await expect.poll(sound).toBe('suspended');
  const lost = await diagnostics(page);
  await page.waitForTimeout(600);
  expect(await diagnostics(page)).toEqual(lost);

  const caughtUp = await page.evaluate((elapsed) => new Promise<number>((resolve) => {
    const watch = () => {
      const now = window.__THREE_GAME_DIAGNOSTICS__!.elapsed;
      if (now > elapsed) resolve(now - elapsed);
      else requestAnimationFrame(watch);
    };
    window.loseContext.restoreContext();
    watch();
  }), lost.elapsed);
  expect(caughtUp).toBeLessThan(0.11);
  await expect(notice).toBeHidden();
  await expect.poll(sound).toBe('running');
  // The hold from before the interruption is gone; a new press moves again.
  await page.keyboard.up('KeyD');
  await expect.poll(async () => (await diagnostics(page)).player.speed).toBeLessThan(0.1);
  await page.keyboard.down('KeyA');
  await expect.poll(async () => (await diagnostics(page)).player.speed).toBeGreaterThan(3);
  await page.keyboard.up('KeyA');
  expect((await diagnostics(page)).renderer.calls).toBeGreaterThan(0);
});

test.describe('the first gesture opens the sound', () => {
  // The narrow layout shows the stick on every device.
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });
  const sounds = (page: Page) => page.evaluate(() => window.audioContexts.map(({ state }) => state));

  test('a mouse press does, so a held stick is heard at its first relay', async ({ page }) => {
    const box = (await page.locator('#touch-stick').boundingBox())!;
    await page.mouse.move(box.x + box.width * 0.8, box.y + box.height * 0.8);
    await page.mouse.down();
    await expect.poll(() => sounds(page)).toEqual(['running']);
    await expect(page.locator('#score-value')).toHaveText('1');
    await page.mouse.up();
    expect(await sounds(page)).toEqual(['running']);
  });

  test('a touch does when the finger lifts, because browsers refuse it before', async ({ page }) => {
    const box = (await page.locator('#touch-stick').boundingBox())!;
    const session = await page.context().newCDPSession(page);
    await session.send('Input.dispatchTouchEvent', {
      type: 'touchStart', touchPoints: [{ x: box.x + box.width * 0.8, y: box.y + box.height / 2 }],
    });
    await expect.poll(async () => (await diagnostics(page)).player.speed).toBeGreaterThan(1);
    expect(await sounds(page)).toEqual([]);
    await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    await expect.poll(() => sounds(page)).toEqual(['running']);
  });
});

test('a disposed game stays silent', async ({ page }) => {
  await page.evaluate(() => window.game.dispose());
  await page.keyboard.press('KeyW');
  await page.mouse.click(200, 400);
  await page.evaluate(() => window.game['audio'].pickup(0));
  expect(await page.evaluate(() => window.audioContexts.length)).toBe(0);
});

test('disposing a game closes its sound', async ({ page }) => {
  await page.keyboard.press('KeyW');
  await expect.poll(() => page.evaluate(() => window.audioContexts[0]?.state)).toBe('running');
  await page.evaluate(() => {
    window.game.dispose();
    window.game['audio'].pickup(0);
  });
  await page.keyboard.press('KeyW');
  await expect.poll(() => page.evaluate(() => window.audioContexts.map(({ state }) => state))).toEqual(['closed']);
});

test('disposing a game frees its GPU resources', async ({ page }) => {
  const memory = await page.evaluate(() => {
    const { memory } = window.game['view']['renderer'].info;
    const used = { ...memory };
    window.game.dispose();
    return { used, left: { ...memory } };
  });
  expect(memory.used.geometries).toBeGreaterThan(0);
  expect(memory.used.textures).toBeGreaterThan(1);
  expect(memory.left.geometries).toBe(0);
  // Three.js keeps one lighting table that all its renderers share.
  expect(memory.left.textures).toBeLessThanOrEqual(1);
});

test('layout is read when the canvas changes, not every frame', async ({ page }, info) => {
  const reads = await page.evaluate(async () => {
    let count = 0;
    for (const [type, names] of [
      [Element, ['clientWidth', 'clientHeight']],
      [HTMLElement, ['offsetWidth', 'offsetHeight']],
    ] as const) {
      for (const name of names) {
        const { get } = Object.getOwnPropertyDescriptor(type.prototype, name)!;
        Object.defineProperty(type.prototype, name, { configurable: true, get() { count += 1; return get!.call(this); } });
      }
    }
    const { getBoundingClientRect } = Element.prototype;
    Element.prototype.getBoundingClientRect = function () { count += 1; return getBoundingClientRect.call(this); };
    for (let frame = 0; frame < 20; frame += 1) await new Promise(requestAnimationFrame);
    return count;
  });
  expect(reads).toBe(0);

  const { dpr } = (await diagnostics(page)).canvas;
  const canvas = async () => (await diagnostics(page)).canvas;
  await page.setViewportSize({ width: 700, height: 500 });
  await expect.poll(canvas).toEqual({ clientWidth: 700, clientHeight: 500, width: 700 * dpr, height: 500 * dpr, dpr });

  // A window can move to a sharper monitor without changing its size. The phone
  // profile is already at the pixel ratio limit.
  if (info.project.name !== 'desktop-chrome') return;
  const session = await page.context().newCDPSession(page);
  await session.send('Emulation.setDeviceMetricsOverride', {
    width: 700, height: 500, deviceScaleFactor: 1.5, mobile: false,
  });
  await expect.poll(canvas).toEqual({ clientWidth: 700, clientHeight: 500, width: 1050, height: 750, dpr: 1.5 });
});

for (const [width, height, smallest] of [[320, 568, 12], [1280, 720, 12], [2560, 1440, 20]] as const) {
  test(`HUD text is readable and whole at ${width}x${height}`, async ({ page }, info) => {
    test.skip(width > 760 && info.project.name !== 'desktop-chrome', 'No phone has this size.');
    await page.setViewportSize({ width, height });
    await page.evaluate(() => {
      const run = window.game['run'];
      run.complete = true;
      run.elapsedSteps = (99 * 60 + 59) * 60;
    });
    await expect(page.locator('#timer-value')).toHaveText('99:59');
    await expect(page.locator('#status-line')).toHaveText('Relay grid online');
    const problems = await page.evaluate((smallest) => {
      const found: string[] = [];
      const inside = (inner: DOMRect, outer: { left: number; top: number; right: number; bottom: number }) =>
        inner.left >= outer.left - 1 && inner.right <= outer.right + 1 &&
        inner.top >= outer.top - 1 && inner.bottom <= outer.bottom + 1;
      const boxes = [...document.querySelectorAll<HTMLElement>('#hud > *, #touch-stick, #dash-button')]
        .filter((element) => element.offsetParent);
      for (const box of boxes) {
        const text = document.createRange();
        text.selectNodeContents(box);
        const bounds = box.getBoundingClientRect();
        if (!inside(bounds, { left: 0, top: 0, right: innerWidth, bottom: innerHeight })) found.push(`outside: ${box.innerText}`);
        if (box.id !== 'touch-stick' && !inside(text.getBoundingClientRect(), bounds)) found.push(`clipped: ${box.innerText}`);
        for (const other of boxes) {
          const next = other.getBoundingClientRect();
          if (other !== box && bounds.left < next.right && next.left < bounds.right &&
              bounds.top < next.bottom && next.top < bounds.bottom) found.push(`overlap: ${box.innerText}`);
        }
        for (const element of [box, ...box.querySelectorAll('*')]) {
          const size = parseFloat(getComputedStyle(element).fontSize);
          const ownText = [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.nodeValue!.trim());
          if (ownText && size < smallest) found.push(`${size}px: ${element.textContent}`);
        }
      }
      return found;
    }, smallest);
    await info.attach(`hud-${width}x${height}`, { body: await page.screenshot(), contentType: 'image/png' });
    expect(problems).toEqual([]);
  });
}
