// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 16:39:24 +08:00 harness:Codex
let STREAM_STORE = {
    state: 'idle',
    streamingChatIds: [],
    turn: [],
    processing: {},

    nestedChains: {},

    isStreaming() {
        return (this.streamingChatIds ?? []).length > 0;
    },

    isStreamingChat(chatId) {
        return Boolean(chatId) && (this.streamingChatIds ?? []).includes(chatId);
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

    // pending ui.ask / ui.confirm / ui.wizard prompts for the active chat
    pendingAsk: null,
    pendingConfirm: null,
    pendingWizard: null,

    async clear() {
        if (typeof AudioManager !== 'undefined') AudioManager.stopProcessingSound();
        this.state = 'idle';
        this.turn = [];
        this.nestedChains = {};
        this.userMsg = null;
        this.processing = {};
        this.modelLoad = null;
        this.pendingAsk = null;
        this.pendingConfirm = null;
        this.pendingWizard = null;
    }
}
