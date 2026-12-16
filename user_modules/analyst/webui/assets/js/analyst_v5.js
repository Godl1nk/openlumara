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

    document.addEventListener("alpine:init", () => {
        Alpine.store("analyst", {
            plotUrls: {},
            plotLoading: {},
            expanded: {},
            details: {},
            savedDocs: {},

            outputs(turn) {
                if (!turn || turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        if (toolDisplayName(tool) !== "analyst_run") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.id !== "string" || typeof item?.link !== "string") continue;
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

            async loadPlot(plot) {
                if (!plot?.id || this.plotUrls[plot.id] || this.plotLoading[plot.id]) return;
                this.plotLoading[plot.id] = true;
                try {
                    const response = await fetch(url("plot", {id: plot.id}));
                    if (!response.ok) return;
                    const blob = await response.blob();
                    this.plotUrls = {...this.plotUrls, [plot.id]: URL.createObjectURL(blob)};
                } catch {
                    // ignore transient plot fetch errors
                } finally {
                    delete this.plotLoading[plot.id];
                }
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
    });
})();
