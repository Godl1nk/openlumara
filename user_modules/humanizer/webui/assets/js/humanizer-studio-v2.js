// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:10 +08:00 harness:Claude
document.addEventListener("alpine:init", () => Alpine.store("humanizer", {
    draft: "",
    humanized: "",
    error: "",
    busy: false,
    copied: false,
    elapsed: 0,
    maxChars: 0,  // set by the template

    get overLimit() {
        return this.draft.length > this.maxChars;
    },

    get canRun() {
        return Boolean(this.draft.trim()) && !this.overLimit && !this.busy;
    },

    words(text) {
        const count = text.trim() ? text.trim().split(/\s+/).length : 0;
        return `${count} ${count === 1 ? "word" : "words"}`;
    },

    async run() {
        if (!this.canRun) return;
        this.busy = true;
        this.error = this.humanized = "";
        this.elapsed = 0;
        const timer = setInterval(() => this.elapsed++, 1000);
        try {
            this.humanized = await simpleApiPost("/api/ext/humanizer/humanize", { draft: this.draft });
        } catch (error) {
            this.error = String(error.message ?? error);
        } finally {
            this.busy = false;
            clearInterval(timer);
        }
    },

    async paste() {
        try {
            this.draft = await navigator.clipboard.readText() || this.draft;
            this.error = "";
        } catch {
            this.error = "Clipboard access was denied. Paste directly into the draft field.";
        }
    },

    clear() {
        this.draft = this.humanized = this.error = "";
    },

    useResult() {
        this.draft = this.humanized;
        this.humanized = this.error = "";
    },

    async copy() {
        try {
            await navigator.clipboard.writeText(this.humanized);
            this.copied = true;
            setTimeout(() => { this.copied = false; }, 1600);
        } catch {
            this.error = "Could not copy. Select the text manually instead.";
        }
    },
}));
