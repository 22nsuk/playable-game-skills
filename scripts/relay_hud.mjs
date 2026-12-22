// Runs in Chromium. Read the clock and diagnostics in one task so a second
// cannot roll over between reads. A display:contents wrapper has no own box.
export function readRelayHud(selector) {
  function hasInk(fill) {
    if (fill.startsWith('rgb(')) return true; // Chromium serializes opaque sRGB this way.
    // Let the browser parse alpha, including wide-gamut colors.
    const pixel = new OffscreenCanvas(1, 1).getContext('2d');
    pixel.fillStyle = fill;
    pixel.fillRect(0, 0, 1, 1);
    return pixel.getImageData(0, 0, 1, 1).data[3] > 0;
  }

  function hasContainment(css) {
    // Size and anchored containers imply containment. Scroll-state alone does not.
    return css.contain !== 'none' || css.contentVisibility !== 'visible' ||
      (css.containerType !== 'normal' && css.containerType !== 'scroll-state');
  }

  function bodyOverflowUsesViewport(body) {
    // CSS Overflow §3.3. The viewport is already included in the intersection.
    const root = getComputedStyle(document.documentElement);
    return root.overflowX === 'visible' && root.overflowY === 'visible' &&
      !hasContainment(root) && !hasContainment(body);
  }

  function establishesContainingBlock(css, position) {
    const absolute = position === 'absolute';
    if (absolute && css.position !== 'static') return true;
    if (css.contentVisibility === 'auto' || /\b(layout|paint|strict|content)\b/.test(css.contain)) return true;

    const effects = ['transform', 'translate', 'rotate', 'scale', 'perspective',
      'filter', 'backdrop-filter', 'offset-path'];
    if (css.transformStyle === 'preserve-3d' || effects.some(prop => css.getPropertyValue(prop) !== 'none')) {
      return true;
    }
    return css.willChange.split(/,\s*/).some(prop => effects.includes(prop) ||
      prop === 'transform-style' || prop === 'contain' || (absolute && prop === 'position'));
  }

  function containingBlock(box, position) {
    // CSSOM View also returns body and effective zoom boundaries as offset
    // parents. Only those ambiguous results need a containing-block search.
    const parent = box.offsetParent;
    if (!parent || (parent !== document.body && parent.currentCSSZoom === box.currentCSSZoom)) return parent;
    for (let ancestor = parent; ancestor; ancestor = ancestor.parentElement) {
      const css = getComputedStyle(ancestor);
      if (css.display !== 'contents' && establishesContainingBlock(css, position)) return ancestor;
    }
    return null;
  }

  function clipBounds(box) {
    // Client geometry excludes borders and scrollbars. Map it from layout
    // units to the same viewport coordinates as the text, including HUD scale.
    const bounds = box.getBoundingClientRect();
    const scaleX = box.offsetWidth ? bounds.width / box.offsetWidth : 1;
    const scaleY = box.offsetHeight ? bounds.height / box.offsetHeight : 1;
    const left = bounds.left + box.clientLeft * scaleX;
    const top = bounds.top + box.clientTop * scaleY;
    return {
      left, top,
      right: left + box.clientWidth * scaleX,
      bottom: top + box.clientHeight * scaleY,
    };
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
      if (box !== nextClip) continue;
      const positioned = hasBox && (css.position === 'absolute' || css.position === 'fixed');
      nextClip = positioned ? containingBlock(box, css.position) : box.parentElement;
      // Ordinary inline text has no client area and does not clip overflow.
      if (!hasBox || css.display === 'inline' || box === document.documentElement) continue;
      if (css.overflowX === 'visible' && css.overflowY === 'visible') continue;
      if (box === document.body && bodyOverflowUsesViewport(css)) continue;
      const bounds = clipBounds(box);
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
