import assert from 'node:assert/strict';
import test from 'node:test';
import { chromium, expect } from '@playwright/test';
import { PNG } from 'pngjs';

function capture(width, height) {
  const png = new PNG({ width, height });
  png.data.fill(255);
  return { name: 'frame.png', mimeType: 'image/png', buffer: PNG.sync.write(png) };
}

test('compare local frames at fit and original size without sending files', async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1200, height: 720 } });
  const requests = [];
  page.on('request', req => { if (/^https?:/.test(req.url())) requests.push(req.url()); });
  await page.goto(new URL('../../skills/game-art-direction/assets/compare.html', import.meta.url).href);
  const inputs = page.locator('input[type=file]');
  const views = page.locator('.view');
  const warning = page.locator('#warning');
  const a = capture(960, 600);
  await inputs.first().setInputFiles(a);
  await inputs.last().setInputFiles(capture(390, 844));
  await expect(page.locator('output')).toHaveText(['960 × 600', '390 × 844']);
  await expect(warning).toContainText('Dimensions differ');
  for (const width of [1200, 390]) {
    await page.setViewportSize({ width, height: 720 });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
    for (const view of await views.all()) {
      assert.ok(await view.evaluate(v => v.clientWidth >= v.scrollWidth && v.clientHeight >= v.scrollHeight));
    }
  }
  await inputs.last().setInputFiles(a);
  await expect(page.locator('output').last()).toHaveText('960 × 600');
  await expect(warning).toBeEmpty();
  await page.getByLabel('Original size').check();
  await page.getByLabel('Grayscale').check();
  for (const img of await page.locator('img').all()) {
    await expect(img).toHaveCSS('width', '960px');
    await expect(img).toHaveCSS('filter', 'grayscale(1)');
  }
  await inputs.first().setInputFiles({ ...a, buffer: Buffer.from('broken') });
  await expect(page.locator('output').first()).toContainText('Cannot read');
  await expect(views.first().locator('img')).toHaveCount(0);
  await expect(views.last().locator('img')).toHaveCount(1);
  await inputs.last().setInputFiles(capture(960, 540));
  await expect(page.locator('output')).toHaveText(['Cannot read this image', '960 × 540']);
  await expect(warning).toBeEmpty();
  await inputs.first().setInputFiles(a);
  await expect(warning).toContainText('Dimensions differ');
  await inputs.last().setInputFiles([]);
  await expect(warning).toBeEmpty();
  await inputs.last().setInputFiles(capture(800, 600));
  await expect(warning).toContainText('Dimensions differ');
  assert.deepEqual(requests, []);
});
