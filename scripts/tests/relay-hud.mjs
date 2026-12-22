import assert from 'node:assert/strict';
import test from 'node:test';
import { chromium } from '@playwright/test';
import { PNG } from 'pngjs';
import { readRelayHud } from '../relay_hud.mjs';

test('Relay HUD visibility agrees with painted digits at overflow edges', async t => {
  const browser = await chromium.launch();
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 320 } });

  async function checkDigit(visible) {
    // Only the digit paints white. Establish the fixture's result independently of layout APIs.
    const { data } = PNG.sync.read(await page.screenshot());
    const painted = data.some((v, i) => i % 4 === 0 && v > 128);
    assert.equal(painted, visible, 'Unexpected Chromium rendering');
    const { displayed } = await page.evaluate(readRelayHud, '#score-value');
    assert.equal(displayed, painted ? '7' : null);
  }

  await page.setContent(`
    <style>
      body { margin: 0; background: black }
      main {
        position: relative; overflow: hidden; transform-origin: top left;
        width: 48px; height: 48px; padding: 24px; border: 52px solid transparent;
      }
      span { position: absolute; color: white; font: 32px/1 sans-serif }
    </style>
    <main><span id="score-value">7</span></main>
  `);

  for (const [name, x, y, scale, visible] of [
    ['content', 32, 32, 1, true],
    ['padding', 2, 32, 1, true],
    ['left border', -40, 32, 1, false],
    ['right border', 102, 32, 1, false],
    ['top border', 32, -44, 1, false],
    ['bottom border', 32, 104, 1, false],
    ['scaled border', -22, 32, 1.5, false],
    ['scaled padding', 2, 32, 0.5, true],
  ]) {
    await t.test(name, async () => {
      await page.evaluate(({ x, y, scale }) => {
        document.querySelector('main').style.transform = 'scale(' + scale + ')';
        const digit = document.querySelector('#score-value');
        digit.style.left = x + 'px';
        digit.style.top = y + 'px';
      }, { x, y, scale });
      await checkDigit(visible);
    });
  }

  for (const [name, rule, visible] of [
    ['body overflow propagates to viewport', '', true],
    ['root overflow keeps body clipping local', 'html { overflow: hidden }', false],
    ['both root axes must be visible', 'html { overflow-y: clip }', false],
    ['root containment prevents propagation', 'html { contain: layout }', false],
    ['body size container prevents propagation', 'body { container-type: inline-size }', false],
    ['scroll-state alone allows propagation', 'body { container-type: scroll-state }', true],
    ['body content visibility implies containment', 'body { content-visibility: auto }', false],
  ]) {
    await t.test(name, async () => {
      await page.setContent(`<!doctype html>
        <style>
          html { background: black }
          body { margin: 0; position: relative; width: 48px; height: 48px; overflow: hidden }
          span { position: absolute; left: 96px; top: 8px; color: white; font: 32px/1 sans-serif }
          ${rule}
        </style>
        <span id="score-value">7</span>
      `);
      await checkDigit(visible);
    });
  }
});
