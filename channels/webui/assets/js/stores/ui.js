const _interruptBound = new WeakSet();

// support phones and portrait-view on tablets
window.isMobileViewport = () =>
    window.innerWidth <= 768 ||
    (window.matchMedia('(orientation: portrait)').matches && window.innerWidth <= 1024);

// pump throttle; see directives/autoscroll.js for the full story
window.AUTOSCROLL_PUMP_MS ??= 0;

// how quickly the chat follows a reply: higher is tighter, lower is softer
const SPRING_RATE = 10;

UI_STORE = {
    scrollThreshold: 50,
    errors: [],
    currentModal: null,
    notice: null,

    shouldScroll: true,
    showScrollButton: false,
    scrollToTurnIndex: null,

    toastMsg: null,
    _toastTimer: null,

    toast(msg, ms = 2000) {
        this.toastMsg = msg;
        clearTimeout(this._toastTimer);
        this._toastTimer = setTimeout(() => { this.toastMsg = null; }, ms);
    },

    _suppressScroll: false,
    _pumpRaf: null,
    _pumpEl: null,
    _pumpLast: 0,
    _pumpPrevTop: 0,
    _pumpPrevHeight: 0,
    _pumpTop: 0,
    _pumpSpeed: 0,
    _pumpSettleUntil: 0,

    _updateShouldScroll(el) {
        const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
        this.shouldScroll = distFromBottom < this.scrollThreshold;

        this.showScrollButton = distFromBottom > Math.max(el.clientHeight * 0.75, 400);
    },

    _stopPump() {
        if (this._pumpRaf !== null) cancelAnimationFrame(this._pumpRaf);
        this._pumpRaf = null;
        this._suppressScroll = false;
    },

    // one step of the pump. false once at the bottom.
    _pumpHop(dt) {
        const el = this._pumpEl;
        if (!el) return false;

        const bottom = el.scrollHeight - el.clientHeight;
        const remaining = bottom - el.scrollTop;

        if (remaining <= 1) {
            el.scrollTo({ top: bottom, behavior: 'instant' });
            this._stopPump();
            this._pumpSettleUntil = performance.now() + 2000;
            this._updateShouldScroll(el);
            return false;
        }

        this._pumpPrevHeight = el.scrollHeight;
        el.scrollTo({ top: this._springTop(bottom, dt), behavior: 'instant' });
        return true;
    },

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 00:25 +08:00 harness:Claude
    // a spring without a bounce: a new line joins the movement that is already there. Closing a part
    // of the gap instead starts every line with a jolt, and on a fast screen the last steps round to 0
    _springTop(bottom, dt) {
        // the browser moved the chat itself. scrollTop is rounded, so a difference of 1 is normal
        const actualTop = this._pumpEl.scrollTop;
        if (Math.abs(actualTop - this._pumpTop) > 1) this._pumpTop = actualTop;

        const seconds = Math.min(dt, 100) / 1000;
        const fade = Math.exp(-SPRING_RATE * seconds);
        const offset = this._pumpTop - bottom;
        const push = (this._pumpSpeed + SPRING_RATE * offset) * seconds;
        this._pumpSpeed = (this._pumpSpeed - SPRING_RATE * push) * fade;
        this._pumpTop = bottom + (offset + push) * fade;
        return this._pumpTop;
    },

    _pumpStep(now) {
        // dt from rAF timestamps: hop size adapts to refresh rate and hiccups
        const dt = now - this._pumpLast;
        if (dt >= window.AUTOSCROLL_PUMP_MS) {
            this._pumpLast = now;
            if (!this._pumpHop(dt)) {
                this._pumpRaf = null;
                return;
            }
        }
        this._pumpRaf = requestAnimationFrame((t) => this._pumpStep(t));
    },

    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-12-07 08:26 +08:00 harness:Codex
    _bindScrollInterrupts(el) {
        if (!_interruptBound.has(el)) {
            _interruptBound.add(el);

            const abort = () => {
                if (this._pumpRaf !== null) {
                    this._stopPump();
                    this._updateShouldScroll(el);
                }
                this._chaseStop?.();
            };

            el.addEventListener('wheel', (e) => {
                if (e.deltaY < 0) abort();
            }, { passive: true });

            let touchY = null;
            el.addEventListener('touchstart', (e) => {
                touchY = e.touches.length ? e.touches[0].clientY : null;
            }, { passive: true });
            el.addEventListener('touchmove', (e) => {
                if (touchY === null || !e.touches.length) return;
                if (e.touches[0].clientY - touchY > 10) {
                    touchY = null;
                    abort();
                }
            }, { passive: true });

            el.addEventListener('scroll', () => {
                if (this._pumpRaf === null) return;
                const top = el.scrollTop;
                const wentUp = top < this._pumpPrevTop - 1;
                this._pumpPrevTop = top;
                if (!wentUp) return;
                if (el.scrollHeight < this._pumpPrevHeight) return;
                this._stopPump();
                this._updateShouldScroll(el);
            }, { passive: true });

            el.addEventListener('load', () => {
                if (this._pumpRaf !== null) return;
                if (this._chaseStop) return;
                if (performance.now() > this._pumpSettleUntil) return;
                if (!this.shouldScroll) return;
                if (el.scrollHeight - el.clientHeight - el.scrollTop > 1) {
                    this._pumpScrollToBottom(el);
                }
            }, true);
        }
    },

    _pumpScrollToBottom(el) {
        if (this.userScrolling) return;

        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            this._stopPump();
            // instant: global scroll-behavior:smooth would animate this jump
            el.scrollTo({ top: el.scrollHeight, behavior: 'instant' });
            return;
        }

        this._bindScrollInterrupts(el);

        this._suppressScroll = true;
        this._pumpEl = el;
        this._pumpPrevTop = el.scrollTop;
        this._pumpPrevHeight = el.scrollHeight;

        if (this._pumpRaf === null) {
            // seed with current time: the first hop must see a frame-sized dt
            this._pumpLast = performance.now();
            this._pumpTop = el.scrollTop;
            this._pumpSpeed = 0;
            this._pumpRaf = requestAnimationFrame((t) => this._pumpStep(t));
        }
    },

    windowWidth: window.innerWidth,
    isMobile: false,

    showSidebar: true,

    sidebarCollapsed: false,

    sidebarWidth: parseInt(localStorage.getItem('sidebarWidth')) || 288,
    sidebarResizing: false,

    startSidebarResize(e) {
        if (this._sidebarDrag) {
            e.preventDefault();
            return;
        }

        e.preventDefault();
        this.sidebarResizing = true;

        const startX = e.clientX;
        const startWidth = this.sidebarWidth;
        const pointerId = e.pointerId;
        const target = e.currentTarget || e.target;

        try {
            target.setPointerCapture(pointerId);
        } catch (err) {}

        const onMove = (ev) => {
            if (ev.pointerId !== undefined && ev.pointerId !== pointerId) return;
            this.sidebarWidth = Math.min(560, Math.max(220, startWidth + ev.clientX - startX));
        };

        let ended = false;
        const onEnd = (ev) => {
            if (ev && ev.pointerId !== undefined && ev.pointerId !== pointerId) return;
            if (ended) return;

            ended = true;
            this.sidebarResizing = false;
            this._sidebarDrag = null;
            localStorage.setItem('sidebarWidth', String(this.sidebarWidth));

            window.removeEventListener('pointermove', onMove);
            window.removeEventListener('pointerup', onEnd);
            window.removeEventListener('pointercancel', onEnd);
            window.removeEventListener('blur', onEnd);
            if (target) target.removeEventListener('lostpointercapture', onEnd);

            try {
                if (target.hasPointerCapture(pointerId)) target.releasePointerCapture(pointerId);
            } catch (err) {}
        };

        this._sidebarDrag = { pointerId, cleanup: onEnd };

        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onEnd);
        window.addEventListener('pointercancel', onEnd);
        window.addEventListener('blur', onEnd);
        if (target) target.addEventListener('lostpointercapture', onEnd);
    },

    resetSidebarWidth() {
        if (this._sidebarDrag) this._sidebarDrag.cleanup();
        this.sidebarWidth = 288;
        localStorage.setItem('sidebarWidth', '288');
    },

    expandReasoning: true,
    _floatingInputObserver: null,

    observeFloatingInput() {
        const input = document.getElementById('input');
        if (!input) return;

        let lastHeight = -1;
        let shownHeight = 0;
        let first = true;

        const update = () => {
            const height = input.offsetHeight;
            if (height === lastHeight) return;

            lastHeight = height;
            // it has none while a page covers the chat. setting it styles the whole page again
            if (height && height !== shownHeight) {
                shownHeight = height;
                document.documentElement.style.setProperty('--floating-input-height', `${height}px`);
            }

            if (!first && this.shouldScroll) {
                this.forceScrollToBottom('messages');
            }

            first = false;
        };

        update();

        if (!this._floatingInputObserver) {
            this._floatingInputObserver = new ResizeObserver(update);
        }

        this._floatingInputObserver.observe(input);
    },

    _bottomAnchorObserver: null,

    observeBottomAnchor() {
        const el = document.getElementById('messages');
        if (!el) return;

        let lastClientHeight = el.clientHeight;

        if (!this._bottomAnchorObserver) {
            this._bottomAnchorObserver = new ResizeObserver(() => {
                const height = el.clientHeight;
                if (height === lastClientHeight) return;

                const shrunk = height < lastClientHeight;
                lastClientHeight = height;

                if (!shrunk || !this.shouldScroll) return;

                this.forceScrollToBottom('messages');
            });
        }

        this._bottomAnchorObserver.observe(el);
    },

    _contentGrowthObserver: null,

    observeContentGrowth() {
        const el = document.getElementById('messages');
        if (!el || this._contentGrowthObserver) return;

        this._contentGrowthObserver = new MutationObserver(() => {
            if (!this.shouldScroll) return;
            if (this._pumpRaf !== null) return;
            if (this._chaseStop) return;
            if (el.scrollHeight - el.clientHeight - el.scrollTop > 1) {
                this._pumpScrollToBottom(el);
            }
        });

        this._contentGrowthObserver.observe(el, { childList: true, subtree: true });
    },

    applySidebarViewport() {
        if (this.isMobile) { this.showSidebar = false; return; }

        this.showSidebar = localStorage.getItem('showSidebar') !== 'false';
    },

    // i dunno wtf is going on here but somehow theres some race condition in alpine's x-show that makes the sidebarShown flag get desynced. qwen flash next made a hacky fix here but wtf
    // here's qwen flash next's original comment that attempts to explain this:
    //
    // hacky workaround for an alpine x-show desync (mobile, 2026-12-20):
    // the showSidebar flag is sync but display:none lands frames later via a promise
    // chain. racing toggles drop one hide on purpose (cancelled-transition rejections
    // are swallowed), leaving flag=false while the sidebar stays visible. that sticks
    // forever, because x-show ignores same-value writes from then on.
    //
    // so we reconcile: after each write, wait out alpine's chain, then force
    // _x_doHide/_x_doShow if the element still disagrees. mobile only.
    //
    // x-if would make desync impossible but kills x-transition; the real fix might be
    // upstream in alpine. for now, this'll do.
    //
    // TODO: find a better way. this is ridiculous. ~Rose22
    //
    // BEGIN HACKY FIX
    syncSidebarDom() {
        const el = document.getElementById('sidebar');
        if (!el || !this.isMobile) return;

        const want = this.showSidebar;
        const visible = getComputedStyle(el).display !== 'none';
        if (want === visible) return;

        if (visible) {
            if (typeof el._x_doHide === 'function') el._x_doHide();
            else el.style.display = 'none';
        } else {
            if (typeof el._x_doShow === 'function') el._x_doShow();
            else el.style.removeProperty('display');
        }
    },

    checkSidebarLater(tries) {
        requestAnimationFrame(() => {
            const el = document.getElementById('sidebar');
            if (!el || !this.isMobile) return;
            if (tries > 0 && (el._x_hidePromise || el._x_transitioning)) {
                this.checkSidebarLater(tries - 1);
                return;
            }
            this.syncSidebarDom();
        });
    },

    armSidebarGuard() {
        const store = Alpine.store('ui');
        const probe = Object.getOwnPropertyDescriptor(store, 'showSidebar')
            || Object.getOwnPropertyDescriptor(UI_STORE, 'showSidebar');

        if (!probe || !('value' in probe)) return;

        let val = probe.value;

        Object.defineProperty(store, 'showSidebar', {
            configurable: true,
            enumerable: true,
            get: () => val,
            set: (v) => {
                const changed = v !== val;
                val = v;

                if (changed) {
                    this.checkSidebarLater(120);
                    return;
                }

                requestAnimationFrame(() => this.syncSidebarDom());
            },
        });

        const el = document.getElementById('sidebar');
        if (!el) return;

        new MutationObserver(() => {
            requestAnimationFrame(() => this.checkSidebarLater(1));
        }).observe(el, { attributes: true, attributeFilter: ['style'] });
    },
    // END HACKY FIX

    async init() {
        this.windowWidth = window.innerWidth;
        this.isMobile = window.isMobileViewport();

        this.applySidebarViewport();

        this.sidebarCollapsed = localStorage.getItem("sidebarCollapsed") === 'true';

        this.expandReasoning = localStorage.getItem("expandReasoning") !== 'false';

        this.observeFloatingInput();
        this.observeBottomAnchor();
        this.observeContentGrowth();
        this.watchUserScrolling();
        this.armSidebarGuard();
    },

    sidebarTab: localStorage.getItem('sidebarTab') || '',

    setSidebarCollapsed(collapsed) {
        this.sidebarCollapsed = Boolean(collapsed);
        localStorage.setItem('sidebarCollapsed', String(this.sidebarCollapsed));
    },

    sidebarTabs() {
        return [...document.querySelectorAll('.sidebar-tab-list .sidebar-tab[data-tab]')]
            .map(b => b.dataset.tab);
    },

    setSidebarTab(tab) {
        if (this.sidebarTab !== tab) {
            this.sidebarTab = tab;
            localStorage.setItem('sidebarTab', tab);
        }

        if (this.sidebarCollapsed) this.setSidebarCollapsed(false);
    },

    saveSidebarVisibility() {
        if (!this.isMobile) localStorage.setItem('showSidebar', String(this.showSidebar));
    },

    showSidebarPanel() {
        if (this.showSidebar) return;

        this.showSidebar = true;
        this.saveSidebarVisibility();
    },

    cycleSidebarTab(direction) {
        const tabs = this.sidebarTabs();
        if (tabs.length < 2) { this.toast('No sidebar tabs to cycle through'); return; }

        this.showSidebarPanel();

        const idx = tabs.indexOf(this.sidebarTab);
        if (idx === -1) {
            this.setSidebarTab(direction < 0 ? tabs[tabs.length - 1] : tabs[0]);
            return;
        }

        this.setSidebarTab(tabs[(idx + direction + tabs.length) % tabs.length]);
    },

    async toggleSidebar() {
        if (this._sidebarDrag) this._sidebarDrag.cleanup();
        this.showSidebar = !this.showSidebar;
        this.saveSidebarVisibility();
    },

    settingsCategory: null,

    async openModal(name, category = null) {
        if (this.currentModal === 'settings' && name !== 'settings') {
            const settings = Alpine.store('settings');
            if (settings.hasChanges &&
                !confirm('You have unsaved settings changes. Open the other dialog without saving?')) {
                return;
            }
        }

        this.settingsCategory = (name === 'settings') ? category : null;
        this.currentModal = name;

        if (name === 'logs') {
            await Alpine.nextTick();

            const el = document.getElementById('log-container');
            if (el) el.scrollTop = el.scrollHeight;
        }
    },
    async closeModal() {
        this.currentModal = null;
    },

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 22:30 +08:00 harness:Claude
    // on iPhone and iPad hold_place.js does it, so every version there behaves the same
    browserHoldsPlace: CSS.supports('overflow-anchor', 'auto') && !CSS.supports('-webkit-touch-callout', 'none'),
    fingerDown: false,
    userScrolling: false,
    chatScrolledAt: 0,

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 21:20 +08:00 harness:Claude
    // following a reply must not pull against a finger, a trackpad or the glide after it
    watchUserScrolling() {
        const messages = document.getElementById('messages');
        if (!messages) return;

        let glideTimer = null;
        let followedAt = null;
        const waitForGlide = () => {
            clearTimeout(glideTimer);
            glideTimer = setTimeout(() => {
                this.userScrolling = false;
                // onScroll() is throttled and can miss the last bit
                this._updateShouldScroll(messages);
                // only tapped or held, not scrolled
                if (followedAt === null || Math.abs(messages.scrollTop - followedAt) > 5) return;
                this.shouldScroll = true;
                this.scrollToBottom();
            }, 300);
        };
        const onTouchEnd = () => { this.fingerDown = false; waitForGlide(); };

        messages.addEventListener('touchstart', (event) => {
            clearTimeout(glideTimer);
            if (!this.userScrolling) {
                const following = this.shouldScroll && Alpine.store('stream').state !== 'idle';
                followedAt = following ? messages.scrollTop : null;
            }
            this.fingerDown = this.userScrolling = true;
            if (this._pumpRaf !== null) this._stopPump();
            // a reply can replace the text under the finger, then the chat never hears the touch end
            for (const type of ['touchend', 'touchcancel']) event.target.addEventListener(type, onTouchEnd, { once: true });
        }, { passive: true });

        messages.addEventListener('wheel', (event) => {
            if (event.deltaY >= 0) return;
            followedAt = null;
            this.userScrolling = true;
            waitForGlide();
        }, { passive: true });

        messages.addEventListener('scroll', () => {
            this.chatScrolledAt = performance.now();
            if (this.userScrolling && !this.fingerDown) waitForGlide();
        }, { passive: true });
    },

    async chatSettled() {
        const messages = document.getElementById('messages');
        // at the very top nothing glides on, so the next page can come between two swipes
        const moving = () => (messages.scrollTop === 0 ? this.fingerDown : this.userScrolling);
        while (moving() || performance.now() - this.chatScrolledAt < 100) {
            await new Promise(resolve => setTimeout(resolve, 50));
        }
    },

    // @scroll handler: toggles shouldScroll when near the bottom
    onScroll(containerId = 'messages') {
        const el = document.getElementById(containerId);
        if (!el) return;

        if (this._suppressScroll) return;

        this._updateShouldScroll(el);

        Alpine.store('chat').schedulePromptPinRecompute();
    },

    // -- AI GENERATED CODE (GPT-6.2-Astra) :: 2026-11-30 08:10 +08:00 harness:Codex
    _chaseStop: null,

    async _chaseToBottom(el) {
        this._chaseStop?.();
        this._stopPump();
        this._bindScrollInterrupts(el);
        this._suppressScroll = true;
        let lastTop = el.scrollTop;
        let lastHeight = el.scrollHeight;
        const pin = () => {
            el.scrollTo({ top: el.scrollHeight, behavior: 'instant' });
            lastTop = el.scrollTop;
        };
        const stop = () => {
            el.removeEventListener('load', pin, true);
            el.removeEventListener('scroll', checkPosition);
            this._chaseStop = null;
            this._suppressScroll = false;
            this._updateShouldScroll(el);
        };
        const checkPosition = () => {
            if (el.scrollTop < lastTop - 1 && el.scrollHeight >= lastHeight) stop();
        };

        this._chaseStop = stop;
        el.addEventListener('load', pin, true);
        el.addEventListener('scroll', checkPosition);
        let quietFrames = 0;
        try {
            for (let frame = 0; frame < 90 && quietFrames < 3; frame++) {
                await Alpine.nextTick();
                if (this._chaseStop !== stop) return;
                pin();
                await new Promise(resolve => requestAnimationFrame(resolve));
                quietFrames = el.scrollHeight === lastHeight ? quietFrames + 1 : 0;
                lastHeight = el.scrollHeight;
            }
        } finally {
            if (this._chaseStop === stop) stop();
        }
    },

    async scrollToBottom(containerId = 'messages', instant = false) {
        if (!this.shouldScroll) return;

        const el = document.getElementById(containerId);
        if (!el) return;

        if (instant) {
            await this._chaseToBottom(el);
            return;
        }

        // -- AI GENERATED CODE (GPT-6.2-Astra) :: 2026-11-30 07:57 +08:00 harness:Codex
        if (this._pumpRaf !== null || this._chaseStop) return;
        Alpine.nextTick(() => {
            if (this.shouldScroll && this._pumpRaf === null && !this._chaseStop) this._pumpScrollToBottom(el);
        });
    },

    async forceScrollToBottom(containerId = 'messages') {
        const el = document.getElementById(containerId);
        if (!el) return;

        this.shouldScroll = true;
        this.showScrollButton = false;

        await this._chaseToBottom(el);
    },

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 15:40 +08:00 harness:Claude
    // the down arrow. While a swipe still glides, scrollTo is ignored, and late positions look like
    // scrolling up, which ends the chase. Only a box that can't scroll stops the glide
    async tapScrollToBottom() {
        const messages = document.getElementById('messages');
        if (messages && window.matchMedia('(pointer: coarse)').matches) {
            messages.style.overflowY = 'hidden';
            for (let frame = 0; frame < 2; frame++) await new Promise(resolve => requestAnimationFrame(resolve));
            messages.style.overflowY = '';
        }

        await this.forceScrollToBottom();
    },

    async scrollToTurn(turnIndex) {
        if (turnIndex === null || turnIndex === undefined) return;

        const container = document.getElementById('messages');
        if (!container) return;

        this._chaseStop?.();
        this.shouldScroll = false;
        this._stopPump();

        let lastTop = -1;
        for (let i = 0; i < 24; i++) {
            await Alpine.nextTick();

            const el = document.querySelector(`[data-turn-index="${turnIndex}"]`);
            if (!el) { break; }

            const containerRect = container.getBoundingClientRect();
            const elementRect = el.getBoundingClientRect();
            const offset = elementRect.top - containerRect.top - (containerRect.height / 2) + (elementRect.height / 2);
            container.scrollTo({ top: container.scrollTop + offset, behavior: 'instant' });

            await new Promise(resolve => requestAnimationFrame(resolve));
            if (container.scrollTop === lastTop) break;
            lastTop = container.scrollTop;
        }

        this._updateShouldScroll(container);
        this.scrollToTurnIndex = null;
    }
}
