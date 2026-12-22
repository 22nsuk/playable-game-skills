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
    ['relative body clips the absolute digit', 'html { overflow: hidden }', false],
    ['static body is only the offset parent', 'html { overflow: hidden } body { position: static }', true],
    ['transformed static body clips the absolute digit',
      'html { overflow: hidden } body { position: static; transform: translateZ(0) }', false],
    ['style containment alone leaves the digit viewport-relative',
      'body { position: static; contain: style }', true],
    ['layout containment establishes the containing block',
      'body { position: static; contain: layout }', false],
    ['fixed digit escapes relative body', 'html { overflow: hidden } span { position: fixed }', true],
    ['fixed digit stays inside transformed body',
      'html { overflow: hidden } body { transform: translateZ(0) } span { position: fixed }', false],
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

  // A zoom boundary can also be an offset parent without establishing the
  // containing block. The outer clip must still apply after skipping it.
  for (const [name, rule, visible] of [
    ['absolute digit escapes zoom boundary', '', true],
    ['relative zoom boundary clips absolute digit', 'div { position: relative }', false],
    ['opacity hint does not establish a containing block', 'div { will-change: opacity }', true],
    ['filter hint establishes a containing block', 'div { will-change: opacity, filter }', false],
    ['outer containing block still clips', 'main { width: 72px }', false],
    ['opacity still applies between containing blocks', 'div { opacity: 0 }', false],
    ['fixed digit escapes positioned zoom boundary', 'div { position: relative } span { position: fixed }', true],
  ]) {
    await t.test(name, async () => {
      await page.setContent(`<!doctype html>
        <style>
          body { margin: 0; background: black; pointer-events: none }
          main { transform: translateZ(0); overflow: hidden; width: 240px }
          div { width: 48px; height: 64px; overflow: hidden }
          span { zoom: 1.25; position: absolute; left: 96px; top: 8px; color: white; font: 32px/1 sans-serif }
          ${rule}
        </style>
        <main><div><span id="score-value">7</span></div></main>
      `);
      await checkDigit(visible);
    });
  }
});
