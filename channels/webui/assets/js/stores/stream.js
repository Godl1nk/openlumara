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
        if (this.isStreamingChat(chatId)) return true;
        return (this.streamingChatIds ?? []).length >= Math.max(1, Number(this.maxConcurrency || 1));
    },

    queuedForChat(chatId) {
        if (!chatId) return [];
        return (this.queuedMessages ?? []).filter(item => item.chat_id === chatId);
    },

    queuedOtherChats(chatId) {
        return (this.queuedMessages ?? []).filter(item => item.chat_id !== chatId);
    },

    queueGlobalIndex(itemId) {
        const idx = (this.queuedMessages ?? []).findIndex(item => item.id === itemId);
        return idx >= 0 ? idx + 1 : 1;
    },

    async sendQueuedNow(itemId) {
        if (!itemId) return;
        await simpleSocketSend({ type: 'queue_send_now', id: itemId });
    },

    async removeQueued(itemId) {
        if (!itemId) return;
        await simpleSocketSend({ type: 'queue_remove', id: itemId });
    },

    async clearChatQueue(chatId) {
        if (!chatId) return;
        await simpleSocketSend({ type: 'queue_clear', chat_id: chatId });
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
    tokens_per_second: null,
    lastTimings: null,

    resetTokenRate() {
        this.tokens_per_second = null;
        this.lastTimings = null;
    },

    applyServerTimings(timings) {
        if (!timings || typeof timings !== 'object') return;
        const next = { ...(this.lastTimings || {}) };
        for (const key of ['predicted_per_second', 'predicted_n', 'predicted_ms', 'prompt_per_second', 'prompt_n', 'prompt_ms', 'cache_n']) {
            const val = Number(timings[key]);
            if (Number.isFinite(val) && val >= 0) next[key] = val;
        }
        if (!(next.prompt_per_second > 0) && next.prompt_n > 0 && next.prompt_ms > 0) {
            next.prompt_per_second = (next.prompt_n / next.prompt_ms) * 1000;
        }
        if (!(next.predicted_per_second > 0) && next.predicted_n > 0 && next.predicted_ms > 0) {
            next.predicted_per_second = (next.predicted_n / next.predicted_ms) * 1000;
        }
        this.lastTimings = next;
        const rate = next.predicted_per_second;
        if (Number.isFinite(rate) && rate > 0) this.tokens_per_second = rate;
    },

    applyPromptProgress(progress) {
        if (!progress || typeof progress !== 'object') return;
        const cache = Number(progress.cache) || 0;
        const processed = Number(progress.processed) || 0;
        const total = Number(progress.total) || 0;
        const timeMs = Number(progress.time_ms) || 0;
        const newTokens = Math.max(0, processed - cache);
        const update = {};
        if (cache >= 0 && total > 0) update.cache_n = cache;
        if (newTokens > 0) update.prompt_n = newTokens;
        if (timeMs > 0) update.prompt_ms = timeMs;
        if (newTokens > 0 && timeMs > 0) update.prompt_per_second = (newTokens / timeMs) * 1000;
        if (Object.keys(update).length) this.applyServerTimings(update);
    },

    hydrateChatTimings(timings) {
        if (!timings || typeof timings !== 'object') return;
        if (this.lastTimings !== null || this.tokens_per_second !== null) return;
        this.applyServerTimings(timings);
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
            const trigger = this.$refs.tokTrigger || this.$el;
            const rect = trigger.getBoundingClientRect();
            const top = Math.round(rect.bottom + 10);
            const maxRight = Math.max(12, window.innerWidth - 310);
            const right = Math.max(12, Math.min(Math.round(window.innerWidth - rect.right), maxRight));
            this.popupStyle = `top: ${top}px; right: ${right}px;`;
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
            clearTimeout(this.closeTimer);
            if (this.pinned) {
                this.pinned = false;
                this.open = false;
            } else {
                this.positionPopup();
                this.pinned = true;
                this.open = true;
            }
        },

        closeAll() {
            clearTimeout(this.closeTimer);
            this.pinned = false;
            this.open = false;
        },

        get timings() {
            return Alpine.store('stream').lastTimings || Alpine.store('chat').contextBreakdown?.last_timings || null;
        },

        get cacheStats() {
            return Alpine.store('chat').contextBreakdown?.cache_stats || null;
        },

        get isLive() {
            return Alpine.store('stream').isStreamingChat(Alpine.store('chat').selectedChat);
        },

        get decodeRate() {
            const rate = Alpine.store('stream').tokens_per_second ?? this.timings?.predicted_per_second;
            return Number.isFinite(rate) && rate > 0 ? rate : null;
        },

        get prefillRate() {
            const rate = this.timings?.prompt_per_second;
            return Number.isFinite(rate) && rate > 0 ? rate : null;
        },

        get liveCache() {
            const t = this.timings;
            if (t && Number.isFinite(t.cache_n) && Number.isFinite(t.prompt_n)) {
                const total = t.cache_n + t.prompt_n;
                if (total > 0) {
                    return { cached: t.cache_n, total, hitRate: (t.cache_n / total) * 100 };
                }
            }
            const c = this.cacheStats;
            if (c && c.last_total > 0) {
                return { cached: c.last_cached, total: c.last_total, hitRate: c.last_hit_rate };
            }
            return null;
        },

        get timeSplit() {
            const promptMs = this.timings?.prompt_ms || 0;
            const genMs = this.timings?.predicted_ms || 0;
            const total = promptMs + genMs;
            if (total <= 0) return null;
            const prefillPct = Math.round((promptMs / total) * 100);
            return { promptMs, genMs, total, prefillPct, genPct: 100 - prefillPct };
        },

        fmtNum(val) {
            return Number.isFinite(val) ? Math.round(val).toLocaleString() : '—';
        },

        fmtRate(val) {
            if (!Number.isFinite(val) || val <= 0) return '—';
            return (val >= 1000 ? Math.round(val).toLocaleString() : val.toFixed(1)) + ' tok/s';
        },

        fmtMs(ms) {
            if (!Number.isFinite(ms) || ms <= 0) return '—';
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
