// Runs in Chromium. Read the clock and diagnostics in one task so a second
// cannot roll over between reads.
export async function readRelayHud(selector) {
  function hasInk(fill) {
    if (fill.startsWith('rgb(')) return true; // Chromium serializes opaque sRGB this way.
    // Let the browser parse alpha, including wide-gamut colors.
    const pixel = new OffscreenCanvas(1, 1).getContext('2d');
    pixel.fillStyle = fill;
    pixel.fillRect(0, 0, 1, 1);
    return pixel.getImageData(0, 0, 1, 1).data[3] > 0;
  }

  function overlaps(a, b) {
    return Math.max(a.left, b.left) < Math.min(a.right, b.right) &&
      Math.max(a.top, b.top) < Math.min(a.bottom, b.bottom);
  }

  // Signed distances inward from the border box, in unscaled layout pixels.
  function clipInsets(box, css, margin) {
    // Computed CSS omits the default padding-box and can omit a zero length.
    const parts = margin.split(' ');
    const extra = parseFloat(parts.find(part => part.endsWith('px'))) || 0;
    if (parts.includes('border-box')) {
      return { left: -extra, right: -extra, top: -extra, bottom: -extra };
    }
    const content = parts.includes('content-box');
    const inset = (edge, padding) => edge + (content ? parseFloat(padding) : 0) - extra;
    return {
      left: inset(box.clientLeft, css.paddingLeft),
      right: inset(box.offsetWidth - box.clientLeft - box.clientWidth, css.paddingRight),
      top: inset(box.clientTop, css.paddingTop),
      bottom: inset(box.offsetHeight - box.clientTop - box.clientHeight, css.paddingBottom),
    };
  }

  function clipContents(text, box, bounds, css) {
    const paint = css.contentVisibility === 'auto' || /\b(paint|strict|content)\b/.test(css.contain);
    const x = paint || css.overflowX !== 'visible';
    const y = paint || css.overflowY !== 'visible';
    if (!x && !y) return;
    // In Chromium single-axis clips and scroll containers keep the client edge.
    const useMargin = x && y && [css.overflowX, css.overflowY].every(v => v === 'visible' || v === 'clip');
    const edges = clipInsets(box, css, useMargin ? css.overflowClipMargin : '0px');
    if (x) {
      const scale = box.offsetWidth ? bounds.width / box.offsetWidth : 1;
      text.left = Math.max(text.left, bounds.left + edges.left * scale);
      text.right = Math.min(text.right, bounds.right - edges.right * scale);
    }
    if (y) {
      const scale = box.offsetHeight ? bounds.height / box.offsetHeight : 1;
      text.top = Math.max(text.top, bounds.top + edges.top * scale);
      text.bottom = Math.min(text.bottom, bounds.bottom - edges.bottom * scale);
    }
  }

  function visibleRect(rect, start, entries) {
    const text = {
      left: Math.max(0, rect.left), right: Math.min(innerWidth, rect.right),
      top: Math.max(0, rect.top), bottom: Math.min(innerHeight, rect.bottom),
    };
    // IntersectionObserver accepts elements, not text nodes. Use the first
    // real box overlapping the run, including when a wrapper has no box.
    for (let box = start; box; box = box.parentElement) {
      const css = getComputedStyle(box);
      if (css.display === 'contents') continue;
      const entry = entries.get(box);
      if (!entry) return false;
      if (css.display !== 'inline' && box !== document.documentElement) {
        clipContents(text, box, entry.boundingClientRect, css);
      }
      if (text.left >= text.right || text.top >= text.bottom) return false;
      if (overlaps(text, entry.boundingClientRect)) return overlaps(text, entry.intersectionRect);
    }
    return true;
  }

  function visibleRun(node, entries) {
    const style = getComputedStyle(node.parentElement);
    if (style.visibility !== 'visible' || !hasInk(style.webkitTextFillColor || style.color)) return false;
    for (let box = node.parentElement; box; box = box.parentElement) {
      const css = getComputedStyle(box);
      if (css.display !== 'contents' && (css.opacity === '0' || css.contentVisibility === 'hidden')) return false;
    }
    const range = document.createRange();
    range.selectNodeContents(node);
    return [...range.getClientRects()].some(rect => visibleRect(rect, node.parentElement, entries));
  }

  // Observe after the game has updated this frame's HUD, including labels
  // that are replaced wholesale on each animation frame.
  await new Promise(requestAnimationFrame);
  const element = document.querySelector(selector);
  if (!element) return { diagnostics: window.__THREE_GAME_DIAGNOSTICS__, displayed: null };
  // Use Chromium's actual clip chain, including containing blocks, paint
  // containment and viewport propagation. Never insert probes into the HUD.
  const entries = await new Promise(resolve => {
    const observer = new IntersectionObserver(records => {
      observer.disconnect();
      resolve(new Map(records.map(record => [record.target, record])));
    });
    for (let box = element; box; box = box.parentElement) observer.observe(box);
    for (const child of element.querySelectorAll('*')) observer.observe(child);
  });

  const diagnostics = window.__THREE_GAME_DIAGNOSTICS__;
  const nodes = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
    if (node.data.trim() && !visibleRun(node, entries)) return { diagnostics, displayed: null };
  }
  return { diagnostics, displayed: element.innerText.trim().replace(/\s+/g, ' ') };
}
