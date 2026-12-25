// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:15 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/analyst/";
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "Analyst request failed.";
    const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;
    const sizeLabel = bytes => bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(1)} KB` : `${(bytes / 1024 / 1024).toFixed(2)} MB`;

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:45 +08:00 harness:Claude
    // the light mode colours in our styles follow this; first in line, so nothing reads the old one
    window.addEventListener("theme-changed", ({ detail }) => {
        document.documentElement.dataset.themeMode = detail.mode;
    }, true);

    // The original OpenLumara cannot show pictures from a module: they need the header that only fetch() adds.
    if (typeof isImageToolView !== "function") {
        const pictures = new Map();
        const loadPicture = async source => {
            const response = await fetch(source);
            return response.headers.get("content-type").startsWith("image/") ? URL.createObjectURL(await response.blob()) : null;
        };
        document.addEventListener("alpine:init", () => {
            Alpine.directive("image-tool-file", (image, { expression }, { evaluate }) => { image.src = evaluate(expression); });
        });
        document.addEventListener("error", async ({ target }) => {
            const source = target.src;
            if (target.tagName !== "IMG" || !source.startsWith(location.origin + prefix + "plot")) return;
            if (!pictures.has(source)) pictures.set(source, loadPicture(source).catch(() => null));
            const picture = await pictures.get(source);
            if (!picture) return;
            target.dataset.imageToolView = source.slice(location.origin.length);
            target.src = picture;
        }, true);
    }

    document.addEventListener("alpine:init", () => {
        Alpine.store("analyst", {
            expanded: {},
            details: {},
            savedDocs: {},  // file id -> its id in Documents
            drafts: {},  // run id -> the code being edited
            running: {},  // run id -> when its own version was started
            showsOriginal: {},
            now: Date.now(),

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
            outputs(turn) {
                const results = (turn.steps ?? []).flatMap(step => step.tool_calls ?? [])
                    .filter(tool => toolDisplayName(tool) === "analyst_run").map(toolResponse);
                return results.filter(result => result?.status === "success" && result.content?.id).map(result => result.content);
            },

            fileLabel(file) {
                return `${file.extension.toUpperCase()} · ${sizeLabel(file.size)}`;
            },

            runsLabel(runs) {
                const errors = runs.filter(run => !run.ok).length;
                const spent = runs.reduce((sum, run) => sum + run.duration_ms, 0);
                return [plural(runs.length, "Python run"), errors ? plural(errors, "error") : "",
                    spent < 1000 ? `${spent} ms` : `${(spent / 1000).toFixed(1)}s`].filter(Boolean).join(" · ");
            },

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 23:40 +08:00 harness:Claude
            // a reply can have the plot in its text already
            inReply(turn, plot) {
                return (turn.final_messages ?? []).some(message => message.content?.includes(plot.url));
            },

            async toggleInspect(runId) {
                this.expanded[runId] = !this.expanded[runId];
                if (!this.expanded[runId] || this.details[runId]) return;
                try {
                    this.details[runId] = await simpleApiFetch(url("open", {id: runId}));
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                    this.expanded[runId] = false;
                }
            },

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 12:50 +08:00 harness:Claude
            version(runId) {
                const original = this.details[runId];
                return this.showsOriginal[runId] ? original : original?.edited_by_user ?? original;
            },

            secondsRunning(runId) {
                return Math.max(0, Math.round((this.now - this.running[runId]) / 1000));
            },

            indent(field, runId) {
                field.setRangeText("    ", field.selectionStart, field.selectionEnd, "end");
                this.drafts[runId] = field.value;
            },

            async runDraft(runId) {
                const code = this.drafts[runId];
                if (this.running[runId] || !code?.trim()) return;
                this.now = this.running[runId] = Date.now();
                const clock = setInterval(() => { this.now = Date.now(); }, 1000);
                try {
                    let edited = await simpleApiPost(prefix + "rerun", {id: runId, code});
                    while (edited.running) edited = await simpleApiPost(prefix + "rerun", {id: runId});
                    this.details[runId].edited_by_user = edited;
                    this.showsOriginal[runId] = false;
                    if (edited.ok) delete this.drafts[runId];
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                } finally {
                    clearInterval(clock);
                    delete this.running[runId];
                }
            },

            stop(target) {
                simpleApiPost(prefix + "stop", target).catch(error => Alpine.store("ui").toast(message(error)));
            },

            async download(route, {id, name}) {
                try {
                    const response = await fetch(url(route, {id}));
                    if (!response.headers.has("content-disposition")) throw Error((await response.json()).data);
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(await response.blob());
                    link.download = name;
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            async saveToDocs(file) {
                try {
                    const saved = await simpleApiPost(prefix + "save_doc", {id: file.id});
                    this.savedDocs[file.id] = saved.id;
                    Alpine.store("ui").toast(`Saved "${saved.name}" to Documents.`);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
        });

        // the AI's Python takes a while: say so, and offer to stop it
        Alpine.data("analystLive", () => ({
            timer: null,
            seconds: null,
            stopping: false,

            get chatId() {
                const chatId = Alpine.store("chat").selectedChat;
                return Alpine.store("stream").chatToolNames?.[chatId] === "analyst_run" ? chatId : null;
            },

            init() {
                this.follow(this.chatId);
                this.$watch("chatId", chatId => this.follow(chatId));
            },

            follow(chatId) {
                clearTimeout(this.timer);
                this.seconds = null;
                this.stopping = false;
                if (!chatId) return;
                const ask = async () => {
                    const answer = await simpleApiFetch(url("running", {chat_id: chatId})).catch(() => null);
                    if (this.chatId !== chatId) return;
                    this.seconds = answer?.seconds;
                    this.timer = setTimeout(ask, 1000);
                };
                this.timer = setTimeout(ask, 2000);
            },
        }));
    });
})();
