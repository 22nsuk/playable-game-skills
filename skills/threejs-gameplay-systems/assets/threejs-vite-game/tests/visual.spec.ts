import { expect, test } from '@playwright/test';
import { sampleCanvas } from '../scripts/inspect-threejs-canvas.mjs';

// Sample arena assertions: port real-input, rendering and motion checks to
// the game's declared loop and controls when replacing the scaffold mechanics.

test('a solid color behind the HUD does not count as a rendered game', async ({ page }) => {
  await page.route('**/src/main.ts', (route) => route.fulfill({
    contentType: 'application/javascript',
    body: `import '/src/styles.css';
      const context = document.querySelector('#game-canvas').getContext('2d');
      context.fillStyle = 'red';
      context.fillRect(0, 0, 300, 150);
      document.body.dataset.painted = 'true';`,
  }));
  await page.goto('/');
  await expect(page.locator('body')).toHaveAttribute('data-painted', 'true');
  await expect(page.locator('#status-line')).toBeVisible();
  expect(await sampleCanvas(page)).toMatchObject({ ok: false, reason: 'low-variance' });
});

test('renders a nonblank interactive game canvas', async ({ page }, testInfo) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') consoleErrors.push(message.text());
  });
  page.on('pageerror', (error) => pageErrors.push(error.message));

  await page.goto('/');
  await expect(page.locator('#game-canvas')).toBeVisible();
  await page.waitForFunction(() => (window.__THREE_GAME_DIAGNOSTICS__?.frame ?? 0) > 10);

  const sample = await sampleCanvas(page);
  expect(sample, JSON.stringify(sample)).toMatchObject({ ok: true });

  const before = await page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__?.player.position.z ?? 0);

  if (testInfo.project.name.includes('mobile')) {
    const stick = page.locator('#touch-stick');
    await expect(stick).toBeVisible();
    const box = await stick.boundingBox();
    expect(box).not.toBeNull();
    if (box) {
      await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
      await page.mouse.down();
      await page.mouse.move(box.x + box.width / 2, box.y + box.height * 0.05, { steps: 6 });
      await page.waitForTimeout(450);
      await page.mouse.up();
    }
  } else {
    await page.keyboard.down('KeyW');
    await page.waitForTimeout(450);
    await page.keyboard.up('KeyW');
  }

  await expect
    .poll(async () => page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__?.player.position.z ?? 0))
    .toBeLessThan(before - 0.3);

  const screenshot = await page.screenshot({ fullPage: true });
  await testInfo.attach(`${testInfo.project.name}-game`, {
    body: screenshot,
    contentType: 'image/png',
  });

  expect(consoleErrors).toEqual([]);
  expect(pageErrors).toEqual([]);
});

test('live reduced motion preserves movement and is distinct from capture stabilization', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop-chrome', 'Keyboard movement and media preference are exercised in desktop Chromium.');
  await page.setViewportSize({ width: 700, height: 720 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await page.waitForFunction(() => (window.__THREE_GAME_DIAGNOSTICS__?.frame ?? 0) > 10);
  const setCaptureComfort = (enabled: boolean) => page.evaluate(value =>
    window.__THREE_GAME_TEST_HOOKS__!.setReducedMotion(value), enabled);
  const assertReducedMotion = async () => {
    // Observe new simulation frames, not the hook's immediate stabilized pose.
    // A moving player's bob would leave the rest height within this interval.
    const start = await page.evaluate(() => {
      const d = window.__THREE_GAME_DIAGNOSTICS__!;
      return { frame: d.frame, elapsed: d.elapsed };
    });
    await page.waitForFunction(({ frame, elapsed }) => {
      const d = window.__THREE_GAME_DIAGNOSTICS__!;
      if (d.frame <= frame) return false;
      if (Math.abs(d.player.position.y - 0.06) > 1e-6) {
        throw new Error('Decorative player bob is active under reduced motion');
      }
      return d.elapsed >= elapsed + 0.4 && d.player.speed > 1;
    }, start);
  };
  const assertNormalMotion = async () => {
    const frame = await page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__!.frame);
    await page.waitForFunction(previousFrame => {
      const d = window.__THREE_GAME_DIAGNOSTICS__!;
      return d.frame > previousFrame && d.player.speed > 1 && Math.abs(d.player.position.y - 0.06) > 0.01;
    }, frame);
  };
  await page.keyboard.down('KeyW');
  try {
    await page.waitForFunction(() => {
      const p = window.__THREE_GAME_DIAGNOSTICS__?.player;
      return p && p.speed > 1 && p.position.z < -0.3;
    });
    expect(await page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__!.player.position.y)).toBeCloseTo(0.06, 5);
    await page.getByRole('button', { name: 'Dash' }).press('Enter');
    await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__!.player.speed > 6.3);
    await page.waitForFunction(() => window.__THREE_GAME_DIAGNOSTICS__!.player.speed < 5.9);
    await setCaptureComfort(false);
    await assertReducedMotion();
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    await assertNormalMotion();

    await setCaptureComfort(true);
    expect(await page.evaluate(() => window.__THREE_GAME_DIAGNOSTICS__!.player.position.y)).toBeCloseTo(0.06, 5);
    await assertReducedMotion();
    await setCaptureComfort(false);
    await assertNormalMotion();

    // The latest system setting wins when the capture override is released,
    // even when the preference changed while the override was active.
    await setCaptureComfort(true);
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await assertReducedMotion();
    await setCaptureComfort(false);
    await assertReducedMotion();
    await page.emulateMedia({ reducedMotion: 'no-preference' });
    await assertNormalMotion();
  } finally {
    await page.keyboard.up('KeyW');
  }
});
