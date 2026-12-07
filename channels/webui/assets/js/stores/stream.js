// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 16:39:24 +08:00 harness:Codex
let STREAM_STORE = {
    state: 'idle',
    generation: 0,
    streamingChatIds: [],
    chatTitles: {},
    chatStates: {},
    chatProgress: {},
    turn: [],
    processing: {},

    nestedChains: {},

    isStreaming() {
        return (this.streamingChatIds ?? []).length > 0;
    },

    isStreamingChat(chatId) {
        return Boolean(chatId) && (this.streamingChatIds ?? []).includes(chatId);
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

    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 09:29 +08:00 harness:Codex
    tokens_per_second: null,

    resetTokenRate() {
        this.tokens_per_second = null;
    },

    applyServerTimings(timings) {
        const rate = timings?.predicted_per_second;
        if (Number.isFinite(rate) && rate > 0) this.tokens_per_second = rate;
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
        peekLine() {
            const raw = this.peek();
            if (!raw) return '';
            const lines = raw.trimEnd().split('\n');
            return lines[lines.length - 1] || '';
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
            if (this.state() !== 'processing') return null;
            const p = (Alpine.store('stream').chatProgress ?? {})[this.sid];
            return p && p.percent > 0 ? Math.min(p.percent, 100) : null;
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
