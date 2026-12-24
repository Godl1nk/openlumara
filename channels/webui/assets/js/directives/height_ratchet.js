function heightRatchet(el, getActive, effect, cleanup) {
  let peak = 0;
  let ro = null;
  let onResize = null;
  let settling = null;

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

  const record = () => {
    if (settling !== null) return;
    peak = Math.min(Math.max(peak, el.clientHeight), capPx());
    apply();
  };

  // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 18:45 +08:00 harness:Claude
  // a box you close yourself gives its space back, one that closes by itself keeps it
  const onToggle = (event) => {
    if (!event.target.closest('.agent-chain-header, .header, .node-dot, .reasoning-wrapper')) return;
    clearTimeout(settling);
    peak = 0;
    el.style.minHeight = '';
    // longer than the boxes take to fold (250ms)
    settling = setTimeout(() => {
      settling = null;
      record();
    }, 400);
  };

  const stop = () => {
    el.removeEventListener('click', onToggle, true);
    clearTimeout(settling);
    settling = null;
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
