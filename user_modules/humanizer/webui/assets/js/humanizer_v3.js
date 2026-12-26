// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-26 16:40 +08:00 harness:Claude
document.addEventListener("alpine:init", () => Alpine.store("humanizer", {
    draft: "",
    tone: "natural",
    rewrite: "",
    model: "",
    changed: null,  // numbers and links that differ, once the rewrite is done
    error: "",
    busy: false,
    copied: false,
    elapsed: 0,
    maxChars: 0,  // set by the template
    _request: null,
    _words: new Intl.Segmenter(undefined, {granularity: "word"}),

    get overLimit() {
        return this.draft.length > this.maxChars;
    },

    get canRun() {
        return Boolean(this.draft.trim()) && !this.overLimit;
    },

    get status() {
        if (this.busy) return `${this.rewrite ? "Writing" : "Thinking"}… ${this.elapsed}s`;
        return this.rewrite && this.model ? `Written by ${this.model}` : "";
    },

    count(text) {
        const words = [...this._words.segment(text)].filter(part => part.isWordLike).length;
        return `${words.toLocaleString()} ${words === 1 ? "word" : "words"}`;
    },

    async run() {
        if (this.busy) return this._request.abort();
        if (!this.canRun) return;
        Object.assign(this, {busy: true, rewrite: "", model: "", changed: null, error: "", elapsed: 0});
        this._request = new AbortController();
        const timer = setInterval(() => this.elapsed++, 1000);
        try {
            await this._read();
            if (!this.changed && !this.error) this.error = "The connection was lost before the rewrite was finished.";
        } catch (error) {
            if (error.name !== "AbortError") this.error = error.message;
        } finally {
            clearInterval(timer);
            this.busy = false;
        }
    },

    async _read() {
        const response = await fetch("/api/ext/humanizer/rewrite", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({draft: this.draft, tone: this.tone}),
            signal: this._request.signal,
        });
        if (!response.headers.get("content-type")?.startsWith("text/event-stream")) {
            throw new Error((await response.json()).data ?? "Aegis refused the request.");
        }
        const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
        let rest = "";
        for (let part; !(part = await reader.read()).done;) {
            const events = (rest + part.value).split("\n\n");
            rest = events.pop();
            for (const event of events) {
                const {text = "", ...news} = JSON.parse(event.slice("data: ".length));
                this.rewrite += text;
                Object.assign(this, news);
            }
        }
    },

    async paste() {
        try {
            this.draft = await navigator.clipboard.readText() || this.draft;
            this.error = "";
        } catch {
            this.error = "The browser didn't allow reading the clipboard. Paste into the draft instead.";
        }
    },

    clear() {
        Object.assign(this, {draft: "", rewrite: "", changed: null, error: ""});
    },

    useAsDraft() {
        Object.assign(this, {draft: this.rewrite.trim(), rewrite: "", changed: null, error: ""});
    },

    async copy() {
        try {
            await navigator.clipboard.writeText(this.rewrite.trim());
            this.copied = true;
            setTimeout(() => { this.copied = false; }, 1600);
        } catch {
            this.error = "Could not copy. Select the text and copy it yourself.";
        }
    },
}));
