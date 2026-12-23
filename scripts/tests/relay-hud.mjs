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

  // Keep the text and its position constant. Only the ancestor's clip changes.
  for (const [name, rule, visible] of [
    ['layout containment allows overflow', 'contain: layout', true],
    ['paint containment clips visible overflow', 'contain: paint', false],
    ['combined containment clips', 'contain: style paint', false],
    ['content implies paint containment', 'contain: content', false],
    ['strict implies paint containment', 'contain: strict', false],
    ['auto content visibility implies paint containment', 'content-visibility: auto', false],
    ['paint containment respects clip margin', 'contain: paint; overflow-clip-margin: 80px', true],
    ['hidden overflow is stricter than clip margin',
      'contain: paint; overflow: hidden; overflow-clip-margin: 80px', false],
    ['overflow clip respects clip margin', 'overflow: clip; overflow-clip-margin: 80px', true],
    ['clip path clips visible overflow', 'clip-path: inset(0)', false],
  ]) {
    await t.test(name, async () => {
      await page.setContent(`<!doctype html>
        <style>
          body { margin: 0; background: black; pointer-events: none }
          main { position: relative; width: 48px; height: 48px; overflow: visible; ${rule} }
          span { position: absolute; left: 96px; top: 8px; color: white; font: 32px/1 sans-serif }
        </style>
        <main><span id="score-value">7</span></main>
      `);
      await checkDigit(visible);
    });
  }

  // The element can be visible when its own text is not, or have no box at all.
  for (const [name, rule, visible] of [
    ['visible text outside its own box', 'text-indent: 96px', true],
    ['zero-width box with visible text', 'width: 0', true],
    ['overflow hides indented text', 'text-indent: 96px; overflow: hidden', false],
    ['paint containment hides indented text', 'text-indent: 96px; contain: paint', false],
    ['clip margin allows indented text', 'text-indent: 96px; contain: paint; overflow-clip-margin: 80px', true],
    ['boxless label with visible text', 'display: contents', true],
    ['transparent fill', 'color: transparent', false],
  ]) {
    await t.test(name, async () => {
      await page.setContent(`<!doctype html>
        <style>
          body { margin: 0; background: black; pointer-events: none }
          main { height: 48px; color: white; font: 32px/1 sans-serif }
          span { display: block; width: 48px; height: 48px; white-space: nowrap; ${rule} }
        </style>
        <main><span id="score-value">7</span></main>
      `);
      await checkDigit(visible);
    });
  }

  // Keep the text directly inside the clipping box. An extra child element
  // would test the observer's ancestor clipping instead of the label's own clip.
  for (const [name, indent, margin, rule, visible] of [
    ['content edge excludes padding', -28, 'content-box', '', false],
    ['padding edge includes padding', -28, 'padding-box', '', true],
    ['small offset from content', -28, 'content-box 4px', '', false],
    ['expanded content edge', -28, '32px content-box', '', true],
    ['right padding with scaled content edge', 72, 'content-box', 'transform: scale(1.5)', false],
    ['right padding with scaled offset', 72, 'content-box 2em', 'transform: scale(1.5)', true],
    ['padding edge excludes border', -60, 'padding-box', '', false],
    ['border edge includes border', -60, 'border-box', '', true],
    ['expanded border edge', 152, 'border-box 32px', '', true],
    ['top padding beyond content', -28, 'content-box', 'writing-mode: vertical-lr', false],
    ['bottom padding inside padding edge', 72, 'padding-box', 'writing-mode: vertical-lr', true],
    ['bottom padding beyond content', 72, 'content-box', 'writing-mode: vertical-lr', false],
    ['paint clips at content edge', -28, 'content-box', 'overflow: visible; contain: paint', false],
    ['paint expands to border edge', -60, 'border-box', 'overflow: visible; contain: paint', true],
    ['hidden overflow keeps padding', -28, 'content-box', 'overflow: hidden', true],
    ['scroll container excludes border', -60, 'border-box 32px', 'overflow: auto', false],
    ['one-axis clip keeps padding', -28, 'content-box', 'overflow-y: visible', true],
    ['one-axis clip excludes border', -60, '32px', 'overflow-y: visible', false],
  ]) {
    await t.test(name, async () => {
      await page.setContent(`<!doctype html>
        <style>
          body { margin: 0; background: black }
          span {
            display: block; width: 56px; height: 56px; padding: 32px 48px 48px 32px;
            border: 36px solid transparent; transform-origin: top left;
            color: white; font: 24px/1 sans-serif; white-space: nowrap;
            overflow: clip; text-indent: ${indent}px; overflow-clip-margin: ${margin}; ${rule}
          }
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

  await t.test('timer and diagnostics agree when each frame replaces the HUD', async () => {
    await page.setContent('<!doctype html><main></main>');
    await page.evaluate(() => {
      const main = document.querySelector('main');
      let frame = 0;
      function tick() {
        window.__THREE_GAME_DIAGNOSTICS__ = { frame: ++frame };
        main.innerHTML = '<span id="timer-value"><b>' + frame + '</b></span>';
        requestAnimationFrame(tick);
      }
      tick();
    });
    let previous = 0;
    for (let i = 0; i < 5; i++) {
      const { diagnostics, displayed } = await page.evaluate(readRelayHud, '#timer-value');
      assert.ok(diagnostics.frame > previous);
      assert.equal(displayed, String(diagnostics.frame));
      previous = diagnostics.frame;
    }
  });
});
