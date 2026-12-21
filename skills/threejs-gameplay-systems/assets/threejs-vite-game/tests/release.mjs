import { expect, test } from '@playwright/test';
import { writeFile } from 'node:fs/promises';
import { inspectPage } from '../scripts/inspect-threejs-canvas.mjs';

// Exercise the built game through player controls. Adapt the pickup and HUD
// assertion together when replacing the sample arena.
test('production preview renders and responds to player input', async ({ page, baseURL, isMobile }, info) => {
  const url = new URL('?debug', baseURL).href;
  const report = await inspectPage(page, {
    url, targetUrl: url, mobile: isMobile, screenshotPath: info.outputPath('canvas.png'),
  });
  try {
    expect(report.result, JSON.stringify(report.result)).toMatchObject({ ok: true });
    expect(report.verifiedUrl).toBe(url);
    expect(await page.evaluate(() => !!window.__THREE_GAME_TEST_HOOKS__)).toBe(false);
    await expect(page.locator('.lil-gui')).toHaveCount(0);

    await collectRelay(page, isMobile);
    await page.screenshot({ path: info.outputPath('after-pickup.png') });
    expect(report.consoleErrors).toEqual([]);
    expect(report.pageErrors).toEqual([]);
  } finally {
    // The inspector's listeners keep updating the report during gameplay.
    await writeFile(info.outputPath('canvas.json'), JSON.stringify({ ...report, buildType: 'production' }, null, 2));
  }
});

async function collectRelay(page, isMobile) {
  const score = page.locator('#score-value');
  await expect(score).toHaveText('0');
  // Move diagonally towards the relay at (4.5, 3.8).
  if (isMobile) {
    const stick = page.locator('#touch-stick');
    await expect(stick).toBeVisible();
    const box = await stick.boundingBox();
    const session = await page.context().newCDPSession(page);
    const point = { x: box.x + box.width * 0.8, y: box.y + box.height * 0.8 };
    await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [point] });
    try {
      await expect(score).toHaveText('1');
    } finally {
      await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    }
  } else {
    await page.keyboard.down('KeyD');
    await page.keyboard.down('KeyS');
    try {
      await expect(score).toHaveText('1');
    } finally {
      await page.keyboard.up('KeyD');
      await page.keyboard.up('KeyS');
    }
  }
}
