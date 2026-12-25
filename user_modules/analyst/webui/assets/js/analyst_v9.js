// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-16 16:15 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/analyst/";
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "Analyst request failed.";
    const formatBytes = bytes => {
        const size = Number(bytes) || 0;
        if (size <= 0) return "";
        if (size < 1024) return `${size} B`;
        if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
        return `${(size / (1024 * 1024)).toFixed(2)} MB`;
    };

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
            savedDocs: {},
            drafts: {},  // run id -> the code being edited
            running: {},  // run id -> when its own version was started
            showsOriginal: {},
            now: Date.now(),

            outputs(turn) {
                if (!turn || turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        if (toolDisplayName(tool) !== "analyst_run") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.id !== "string") continue;
                        found.set(item.id, item);
                    }
                }
                return [...found.values()];
            },

            plots(turn) {
                const items = [];
                for (const run of this.outputs(turn)) {
                    for (const plot of run.plots ?? []) {
                        items.push({ ...plot, _runTitle: run.title, _runOk: run.ok, _durationMs: run.duration_ms });
                    }
                }
                return items;
            },

            files(turn) {
                const items = [];
                for (const run of this.outputs(turn)) {
                    for (const file of run.files ?? []) {
                        items.push({ ...file, _runTitle: run.title });
                    }
                }
                return items;
            },

            fileSubtitle(file) {
                const parts = [];
                if (file?.extension) parts.push(String(file.extension).toUpperCase());
                const sizeText = formatBytes(file?.size);
                if (sizeText) parts.push(sizeText);
                if (file?._runTitle) parts.push(file._runTitle);
                return parts.join(" · ");
            },

            runSummary(turn) {
                const runs = this.outputs(turn);
                const count = runs.length;
                const errors = runs.filter(run => !run.ok).length;
                const totalMs = runs.reduce((sum, run) => sum + (Number(run.duration_ms) || 0), 0);
                const duration = totalMs >= 1000 ? `${(totalMs / 1000).toFixed(1)}s` : `${totalMs} ms`;
                const parts = [`${count} Python ${count === 1 ? "run" : "runs"}`];
                if (errors > 0) parts.push(`${errors} ${errors === 1 ? "error" : "errors"}`);
                parts.push(duration);
                return { count, errors, allOk: errors === 0, label: parts.join(" · ") };
            },

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 23:40 +08:00 harness:Claude
            // a reply can have the plot in its text already
            inReply(turn, plot) {
                return (turn.final_messages ?? []).some(message => message.content?.includes(plot.url));
            },

            async toggleInspect(runId) {
                const next = !this.expanded[runId];
                this.expanded = {...this.expanded, [runId]: next};
                if (next && !this.details[runId]) {
                    try {
                        const data = await simpleApiFetch(url("open", {id: runId}));
                        this.details = {...this.details, [runId]: data};
                    } catch (error) {
                        Alpine.store("ui").toast(message(error));
                        this.expanded = {...this.expanded, [runId]: false};
                    }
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

            async downloadPlot(plot) {
                try {
                    const response = await fetch(url("plot", {id: plot.id, download: 1}));
                    if (!response.ok) throw Error("Plot unavailable.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = plot.name || "plot.png";
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            async downloadFile(file) {
                try {
                    const response = await fetch(url("file", {id: file.id}));
                    if (!response.ok) throw Error("File unavailable.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = file.name || "output";
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            async saveToDocs(file) {
                try {
                    const saved = await simpleApiPost(prefix + "save_doc", {id: file.id});
                    this.savedDocs = {...this.savedDocs, [file.id]: saved.id || true};
                    Alpine.store("ui").toast(`Saved "${saved.name}" to Documents.`);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
        });

        // the AI's Python takes a while: say so, and offer to stop it
        let liveTimer;
        Alpine.data("analystLive", () => ({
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
                clearTimeout(liveTimer);
                this.seconds = null;
                this.stopping = false;
                if (!chatId) return;
                const ask = async () => {
                    const answer = await simpleApiFetch(url("running", {chat_id: chatId})).catch(() => null);
                    if (this.chatId !== chatId) return;
                    this.seconds = answer?.seconds;
                    liveTimer = setTimeout(ask, 1000);
                };
                liveTimer = setTimeout(ask, 2000);
            },
        }));
    });
})();
