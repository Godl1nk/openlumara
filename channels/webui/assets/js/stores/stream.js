// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 16:39:24 +08:00 harness:Codex
let STREAM_STORE = {
    state: 'idle',
    generation: 0,
    streamingChatIds: [],
    peekEnabled: localStorage.getItem('streamPeekEnabled') !== 'false',
    activePeekEnabled: localStorage.getItem('streamPeekActiveEnabled') === 'true',
    chatTitles: {},
    chatStates: {},
    chatProgress: {},
    queuedMessages: [],
    maxConcurrency: 1,
    chatToolNames: {},
    turn: [],
    processing: {},

    nestedChains: {},

    isStreaming() {
        return (this.streamingChatIds ?? []).length > 0;
    },

    isStreamingChat(chatId) {
        return Boolean(chatId) && (this.streamingChatIds ?? []).includes(chatId);
    },

    // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 15:37 +08:00 harness:Antigravity
    willQueue(chatId) {
        return this.isStreamingChat(chatId) || this.streamingChatIds.length >= this.maxConcurrency;
    },

    queuedForChat(chatId) {
        return this.queuedMessages.filter(item => item.chat_id === chatId);
    },

    queuedOtherChats(chatId) {
        return this.queuedMessages.filter(item => item.chat_id !== chatId);
    },

    queuePosition(itemId) {
        return this.queuedMessages.findIndex(item => item.id === itemId) + 1;
    },

    entryVisible: {},

    setEntryVisible(chatId, visible) {
        if (visible) {
            this.entryVisible[chatId] = true;
        } else {
            delete this.entryVisible[chatId];
        }
    },

    isEntryVisible(chatId) {
        return Boolean(this.entryVisible[chatId]);
    },

    // attach_step 0 == spawned before the parent's first step
    nestedChildren(parentStreamId, attachStep) {
        if (parentStreamId == null) return [];
        return Object.values(this.nestedChains).filter(
            c => c.parent_id === parentStreamId && c.attach_step === attachStep
        );
    },

    // llama.cpp router model-load progress ({status, stage, percent}), null when idle
    modelLoad: null,

    finalMessage: [],

    // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-09 14:42 +08:00 harness:Antigravity
    // what the model server reports: prompt_* is reading, predicted_* writing, cache_n what it still remembered
    lastTimings: null,

    applyTimings(timings) {
        this.lastTimings = { ...this.lastTimings, ...timings };
    },

    applyPromptProgress({ cache = 0, processed = 0, time_ms = 0 }) {
        const read = processed - cache;
        if (read <= 0 || !time_ms) return;
        this.applyTimings({ cache_n: cache, prompt_n: read, prompt_ms: time_ms, prompt_per_second: read / time_ms * 1000 });
    },

    // -- AI GENERATED CODE (GPT-6) :: 2026-12-04 17:48 +08:00 harness:Codex
    pendingPrompts: [],
    promptFor(type) {
        const selected = Alpine.store('chat').selectedChat;
        return this.pendingPrompts.find(p => p.type === type && (p.chat_id == null || p.chat_id === selected));
    },
    get pendingAsk() { return this.promptFor('ask'); },
    get confirmQueue() {
        const selected = Alpine.store('chat').selectedChat;
        return this.pendingPrompts.filter(p => p.type === 'confirm' && (p.chat_id == null || p.chat_id === selected));
    },
    get pendingConfirm() { return this.confirmQueue[0]; },
    get pendingWizard() { return this.promptFor('wizard'); },

    async clear() {
        if (typeof AudioManager !== 'undefined') AudioManager.stopProcessingSound();
        this.generation++;
        this.state = 'idle';
        this.turn = [];
        this.nestedChains = {};
        this.userMsg = null;
        this.processing = {};
        this.modelLoad = null;
    }
}

function streamCardData(chatId) {
    return {
        sid: chatId,
        title() {
            const t = Alpine.store('stream').chatTitles[this.sid];
            return t || 'generating..';
        },
        peek() {
            return Alpine.store('chat').peekPreview(this.sid);
        },
        detailsHidden() {
            const mode = localStorage.getItem('stepDisplayMode') || 'default';
            if (mode === 'steps') return true;
            if (localStorage.getItem('collapseChainDefault') === 'true') return true;
            return window.CHAIN_EXPANSION_ENABLED === false;
        },
        thinkingHidden() {
            const mode = localStorage.getItem('stepDisplayMode') || 'default';
            return mode === 'thinking' || this.detailsHidden();
        },
        peekLine() {
            if (this.detailsHidden()) {
                return this.state() ? 'writing..' : '';
            }
            const raw = this.peek();
            if (!raw) return '';
            const lines = raw.trimEnd().split('\n');
            return lines[lines.length - 1] || '';
        },
        reasoningPeekLine() {
            if (this.thinkingHidden()) return '';
            const raw = Alpine.store('chat').reasoningPeekPreview(this.sid);
            if (!raw) return '';
            const lines = raw.trimEnd().split('\n');
            return lines[lines.length - 1] || '';
        },
        toolName() {
            return (Alpine.store('stream').chatToolNames ?? {})[this.sid] || '';
        },
        toolLabel() {
            if (this.detailsHidden()) return 'Processing..';
            const name = this.toolName();
            return name ? `calling ${name}` : 'calling tool';
        },
        state() {
            return (Alpine.store('stream').chatStates ?? {})[this.sid] || '';
        },
        toolBusy() {
            const s = this.state();
            return s === 'calling_tools' || s === 'processing_tools';
        },
        thinking() {
            return this.state() === 'thinking';
        },
        pct() {
            const p = (Alpine.store('stream').chatProgress ?? {})[this.sid];
            if (!p) return null;
            const v = Number(p.percent);
            return Number.isFinite(v) ? Math.min(Math.max(v, 0), 100) : 0;
        }
    };
}

function peekVisibilityData(chatId) {
    return {
        peekObserver: null,
        initPeek(el) {
            let peekVisible = false;
            const observer = new IntersectionObserver((obs) => {
                const ratio = obs[0].intersectionRatio;
                const next = peekVisible ? ratio > 0.15 : ratio > 0.5;
                if (next !== peekVisible) {
                    peekVisible = next;
                    Alpine.store('stream').setEntryVisible(chatId, next);
                }
            }, { root: el.closest('.chats'), threshold: [0, 0.15, 0.5, 1] });
            observer.observe(el);
            this.peekObserver = observer;
        },
        destroy() {
            if (this.peekObserver) {
                this.peekObserver.disconnect();
                this.peekObserver = null;
            }
            Alpine.store('stream').setEntryVisible(chatId, false);
        }
    };
}

// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-09 14:42 +08:00 harness:Antigravity
function tokRatePopover() {
    return {
        open: false,
        pinned: false,
        closeTimer: null,
        popupStyle: '',

        positionPopup() {
            const rect = this.$refs.tokTrigger.getBoundingClientRect();
            const maxRight = Math.max(12, window.innerWidth - 310);
            const right = Math.max(12, Math.min(Math.round(window.innerWidth - rect.right), maxRight));
            this.popupStyle = `top: ${Math.round(rect.bottom + 10)}px; right: ${right}px;`;
        },

        show() {
            clearTimeout(this.closeTimer);
            this.positionPopup();
            this.open = true;
        },

        keepOpen() {
            clearTimeout(this.closeTimer);
        },

        scheduleHide() {
            if (this.pinned) return;
            clearTimeout(this.closeTimer);
            this.closeTimer = setTimeout(() => { this.open = false; }, 140);
        },

        togglePin() {
            if (this.pinned) {
                this.closeAll();
            } else {
                this.show();
                this.pinned = true;
            }
        },

        closeAll() {
            clearTimeout(this.closeTimer);
            this.pinned = false;
            this.open = false;
        },

        get timings() {
            return Alpine.store('stream').lastTimings ?? Alpine.store('chat').contextBreakdown?.last_timings;
        },

        get cacheStats() {
            return Alpine.store('chat').contextBreakdown?.cache_stats;
        },

        get isLive() {
            return Alpine.store('stream').isStreamingChat(Alpine.store('chat').selectedChat);
        },

        get decodeRate() {
            return this.timings?.predicted_per_second || null;
        },

        get liveCache() {
            const { cache_n: cached, prompt_n: read } = this.timings ?? {};
            if (cached + read > 0) return { cached, hitRate: cached / (cached + read) * 100 };
            const stats = this.cacheStats;
            return stats?.last_total > 0 ? { cached: stats.last_cached, hitRate: stats.last_hit_rate } : null;
        },

        get timeSplit() {
            const { prompt_ms: promptMs = 0, predicted_ms: genMs = 0 } = this.timings ?? {};
            if (!(promptMs + genMs)) return null;
            const prefillPct = Math.round(promptMs / (promptMs + genMs) * 100);
            return { promptMs, genMs, prefillPct, genPct: 100 - prefillPct };
        },

        fmtNum(value) {
            return Number.isFinite(value) ? Math.round(value).toLocaleString() : '—';
        },

        fmtRate(value) {
            if (!value) return '—';
            return (value >= 1000 ? Math.round(value).toLocaleString() : value.toFixed(1)) + ' tok/s';
        },

        fmtMs(ms) {
            if (!ms) return '—';
            return ms >= 1000 ? `${(ms / 1000).toFixed(1)}s` : `${Math.round(ms)} ms`;
        }
    };
}

window.PEEK_SCROLL_DAMP ??= 0.35;

window.initPeekScroller = function (el) {
    if (el._peekScroller) return;

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    let pumpRaf = null;
    let pumpLast = 0;

    const dampFor = (dt) => {
        const base = window.PEEK_SCROLL_DAMP;
        if (base >= 1) return 1;
        return 1 - Math.pow(1 - base, Math.min(dt, 100) / (1000 / 60));
    };

    const stopPump = () => {
        if (pumpRaf !== null) {
            cancelAnimationFrame(pumpRaf);
            pumpRaf = null;
        }
    };

    const pumpHop = (dt) => {
        if (el.clientWidth === 0) return false;
        const max = el.scrollWidth - el.clientWidth;
        const remaining = max - el.scrollLeft;
        if (remaining <= 1) {
            el.scrollLeft = max;
            return false;
        }
        el.scrollLeft += remaining * dampFor(dt);
        return true;
    };

    const pumpStep = (now) => {
        const dt = now - pumpLast;
        pumpLast = now;
        if (!pumpHop(dt)) {
            pumpRaf = null;
            return;
        }
        pumpRaf = requestAnimationFrame(pumpStep);
    };

    const startPump = () => {
        if (el.clientWidth === 0) return;
        const max = el.scrollWidth - el.clientWidth;
        if (reducedMotion.matches || max - el.scrollLeft <= 1) {
            el.scrollLeft = max;
            return;
        }
        if (pumpRaf === null) {
            pumpLast = performance.now();
            pumpRaf = requestAnimationFrame(pumpStep);
        }
    };

    const observer = new MutationObserver(startPump);
    if (el.firstElementChild) {
        observer.observe(el.firstElementChild, { childList: true, characterData: true, subtree: true });
    }
    el._peekScroller = observer;

    if (el.clientWidth > 0) el.scrollLeft = el.scrollWidth;
};
