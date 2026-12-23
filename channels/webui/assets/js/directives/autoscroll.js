/* x-auto-scroll: bottom-following autoscroll.
 * Pure JS lerp pump: every rAF hop moves scrollTop itself by a fixed
 * fraction of the remaining gap (behavior: instant) - all easing is our
 * own exponential decay.
 * knobs, read fresh per hop (tweak live from the console; shared with
 * stores/ui.js, first file to load initialises):
 *   AUTOSCROLL_DAMP     gap fraction closed per hop at 60Hz (1 = teleport)
 *   AUTOSCROLL_PUMP_MS  hop throttle (0 = every frame; raising it means
 *                       DAMP must rise to keep overall speed)
 */
window.AUTOSCROLL_DAMP ??= 0.1;
window.AUTOSCROLL_PUMP_MS ??= 0;

function autoScroll(el) {
  // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 17:29 +08:00 harness:Antigravity
  // The chat store already follows streamed tokens. Only follow late DOM growth when not touching.
  if (el.id === 'messages') {
    const ui = Alpine.store('ui');
    let lastHeight = el.scrollHeight;
    let touching = false;
    const onTouchStart = () => { touching = ui.chatTouched = true; };
    const onTouchEnd = () => { touching = ui.chatTouched = false; lastHeight = el.scrollHeight; };
    el.addEventListener('touchstart', onTouchStart, { passive: true });
    el.addEventListener('touchend', onTouchEnd, { passive: true });
    el.addEventListener('touchcancel', onTouchEnd, { passive: true });
    const observer = new MutationObserver(() => {
      const height = el.scrollHeight;
      const grew = height > lastHeight;
      lastHeight = height;
      if (grew && !touching && ui.shouldScroll && height - el.clientHeight - el.scrollTop > 1) {
        ui.scrollToBottom();
      }
    });
    observer.observe(el, { childList: true, subtree: true });
    return () => {
      observer.disconnect();
      el.removeEventListener('touchstart', onTouchStart);
      el.removeEventListener('touchend', onTouchEnd);
      el.removeEventListener('touchcancel', onTouchEnd);
    };
  }

  let isAtBottom = true;
  let pumpRaf = null;
  let pumpLast = 0;

  let lastHeight = -1;

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

  const checkBottom = () => {
    const threshold = 50; // px tolerance
    isAtBottom = (el.scrollHeight - el.scrollTop - el.clientHeight) < threshold;
  };

  const stopPump = () => {
    if (pumpRaf !== null) {
      cancelAnimationFrame(pumpRaf);
      pumpRaf = null;
    }
  };

  // convert DAMP (60Hz reference) by actual frame time so on-screen speed
  // is identical at any refresh rate; dt capped so stalls converge in one hop
  const dampFor = (dt) => {
    const base = window.AUTOSCROLL_DAMP;
    if (base >= 1) return 1;
    return 1 - Math.pow(1 - base, Math.min(dt, 100) / (1000 / 60));
  };

  // one hop: close dampFor(dt) of the remaining gap; false once arrived
  const pumpHop = (dt) => {
    const bottom = el.scrollHeight - el.clientHeight;
    const remaining = bottom - el.scrollTop;
    if (remaining <= 1) {
      el.scrollTo({ top: bottom, behavior: 'instant' });
      stopPump();
      checkBottom();
      return false;
    }
    el.scrollTo({ top: el.scrollTop + remaining * dampFor(dt), behavior: 'instant' });
    return true;
  };

  // rAF driver, throttled by AUTOSCROLL_PUMP_MS; dt from rAF timestamps
  const pumpStep = (now) => {
    const dt = now - pumpLast;
    if (dt >= window.AUTOSCROLL_PUMP_MS) {
      pumpLast = now;
      if (!pumpHop(dt)) {
        pumpRaf = null;
        return;
      }
    }
    pumpRaf = requestAnimationFrame(pumpStep);
  };

  // only real upward movement gives up the pump; content-shrink clamps don't
  const giveUp = () => {
    stopPump();
    checkBottom();
  };

  let lastTop = el.scrollTop;

  const onScroll = () => {
    const top = el.scrollTop;
    const wentUp = top < lastTop - 1;
    lastTop = top;

    if (pumpRaf !== null) {
      if (wentUp && el.scrollHeight >= lastHeight) giveUp();
      return;
    }
    checkBottom();
  };

  const onWheel = (e) => {
    if (e.deltaY < 0) giveUp();
  };

  let touchY = null;
  const onTouchStart = (e) => {
    touchY = e.touches.length ? e.touches[0].clientY : null;
  };
  const onTouchMove = (e) => {
    if (touchY === null || !e.touches.length) return;
    if (e.touches[0].clientY - touchY > 10) {
      touchY = null;
      giveUp();
    }
  };

  el.addEventListener('scroll', onScroll);
  el.addEventListener('wheel', onWheel, { passive: true });
  el.addEventListener('touchstart', onTouchStart, { passive: true });
  el.addEventListener('touchmove', onTouchMove, { passive: true });

  el._autoScrollFollow = () => isAtBottom;

  const startPump = () => {
    if (reducedMotion.matches) {
      el.scrollTo({ top: el.scrollHeight, behavior: 'instant' });
      return;
    }

    if (pumpRaf === null) {
      // seed with current time: the first hop must see a frame-sized dt
      pumpLast = performance.now();
      pumpRaf = requestAnimationFrame(pumpStep);
    }
  };

  const observer = new MutationObserver(() => {
    if (!isAtBottom) return;
    if (pumpRaf !== null) return;

    const height = el.scrollHeight;
    if (height === lastHeight) return;
    lastHeight = height;

    startPump();
  });

  const onLoad = () => {
    if (!isAtBottom) return;
    if (pumpRaf !== null) return;
    lastHeight = el.scrollHeight;
    startPump();
  };
  el.addEventListener('load', onLoad, true);

  observer.observe(el, { childList: true, subtree: true });

  return () => {
    stopPump();
    el.removeEventListener('scroll', onScroll);
    el.removeEventListener('load', onLoad, true);
    el.removeEventListener('wheel', onWheel);
    el.removeEventListener('touchstart', onTouchStart);
    el.removeEventListener('touchmove', onTouchMove);
    observer.disconnect();
    if (el._autoScrollFollow) delete el._autoScrollFollow;
  };
}
