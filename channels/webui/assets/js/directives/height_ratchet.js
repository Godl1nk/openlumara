function heightRatchet(el, getActive, effect, cleanup) {
  let peak = 0;
  let ro = null;
  let onResize = null;
  let settling = null;
  let closing = null;

  const viewportCapPx = () => {
    const scroller = el.closest('#messages');
    if (scroller?.clientHeight) return scroller.clientHeight;
    return document.documentElement.clientHeight || window.innerHeight;
  };

  const capPx = () => {
    const cssCap = parseFloat(getComputedStyle(el).maxHeight);
    return Math.min(Number.isFinite(cssCap) ? cssCap : Infinity, viewportCapPx());
  };

  const apply = () => {
    const h = Math.min(peak, capPx());
    el.style.minHeight = h > 0 ? h + 'px' : '';
  };

  // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 17:28 +08:00 harness:Claude
  const emptySpace = () => {
    const contentEnd = el.getBoundingClientRect().bottom - parseFloat(getComputedStyle(el).paddingBottom);
    return contentEnd - el.firstElementChild.getBoundingClientRect().bottom;
  };

  const record = () => {
    if (settling !== null) return;
    // closing small gaps too makes the chat go down and up at every step
    if (emptySpace() > viewportCapPx() / 3) {
      closing ??= setTimeout(closeEmptySpace, 1000);
    } else {
      clearTimeout(closing);
      closing = null;
    }
    peak = Math.min(Math.max(peak, el.clientHeight), capPx());
    apply();
  };

  const settleAt = (height) => {
    clearTimeout(settling);
    clearTimeout(closing);
    closing = null;
    peak = height;
    apply();
    // longer than the boxes take to fold (250ms) and the empty space to close (350ms)
    settling = setTimeout(() => {
      settling = null;
      record();
    }, 400);
  };

  // steps that fold by themselves
  const closeEmptySpace = () => {
    const height = el.clientHeight;
    settleAt(height - emptySpace());
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    el.animate([{ minHeight: height + 'px' }, { minHeight: el.style.minHeight }], { duration: 350, easing: 'ease-in-out' });
  };

  // a box you close yourself
  const onToggle = (event) => {
    if (event.target.closest('.agent-chain-header, .header, .node-dot, .reasoning-wrapper')) settleAt(0);
  };

  const stop = () => {
    el.removeEventListener('click', onToggle, true);
    clearTimeout(settling);
    clearTimeout(closing);
    settling = closing = null;
    if (ro !== null) {
      ro.disconnect();
      ro = null;
    }
    if (onResize !== null) {
      window.removeEventListener('resize', onResize);
      onResize = null;
    }
    peak = 0;
    el.style.minHeight = '';
  };

  const start = () => {
    peak = 0;
    onResize = () => apply();
    window.addEventListener('resize', onResize);
    el.addEventListener('click', onToggle, true);
    ro = new ResizeObserver(record);
    ro.observe(el);
    ro.observe(el.firstElementChild);
    record();
  };

  effect(() => {
    getActive((active) => {
      if (active) {
        if (ro === null) start();
      } else if (ro !== null) {
        stop();
      }
    });
  });

  cleanup(stop);
}
