// -- AI GENERATED CODE (GPT-6) :: 2026-11-21 16:39:24 +08:00 harness:Codex
let STREAM_STORE = {
    state: 'idle',
    turn: [],
    processing: {},

    // nested agentchains (compaction, subagents) keyed by stream id;
    // render inline under the parent step that spawned them
    nestedChains: {},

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

    // messages sent while the current turn is still running
    queued: [],

    // -- AI GENERATED CODE (GPT-6.2-Sol) :: 2026-11-24 09:29 +08:00 harness:Codex
    tokens_per_second: null,

    resetTokenRate() {
        this.tokens_per_second = null;
    },

    applyServerTimings(timings) {
        const rate = timings?.predicted_per_second;
        if (Number.isFinite(rate) && rate > 0) this.tokens_per_second = rate;
    },
    // -- AI GENERATED CODE (GPT-6.2-Astra) :: 2026-11-30 08:10 +08:00 harness:Codex
    pendingPrompts: [],
    get pendingAsk() { return this.pendingPrompts.find(prompt => prompt.type === 'ask'); },
    get pendingConfirm() { return this.pendingPrompts.find(prompt => prompt.type === 'confirm'); },

    // -- AI GENERATED CODE (GPT-6) :: 2026-11-30 19:01 +08:00 harness:Codex
    get pendingForm() { return this.pendingPrompts.find(prompt => prompt.type === 'form' || prompt.type === 'wizard'); },

    async clear(preserveQueued = false) {
        if (typeof AudioManager !== 'undefined') AudioManager.stopProcessingSound();
        this.state = 'idle';
        this.turn = [];
        this.nestedChains = {};
        this.userMsg = null;
        this.processing = {};
        this.modelLoad = null;
        if (!preserveQueued) this.queued = [];
    }
}
