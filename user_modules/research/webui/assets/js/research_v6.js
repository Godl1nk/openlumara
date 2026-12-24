// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 14:08 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/research/";
    const reportLink = /^#research\/([a-f0-9]{32})$/;
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "Research request failed.";
    const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;
    const duration = seconds => seconds < 90 ? `${Math.round(seconds)}s` : `${Math.round(seconds / 60)} min`;

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:45 +08:00 harness:Claude
    // the light mode colours in our styles follow this; first in line, so nothing reads the old one
    window.addEventListener("theme-changed", ({ detail }) => {
        document.documentElement.dataset.themeMode = detail.mode;
    }, true);

    document.addEventListener("alpine:init", () => {
        Alpine.store("research", {
            expanded: {},
            details: {},
            jobStates: {},
            _timers: {},

            jobs(turn) {
                if (turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        if (toolDisplayName(tool) !== "research_deep") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.job_id !== "string") continue;
                        found.set(item.job_id, item);
                    }
                }
                return [...found.values()];
            },

            outputs(turn) {
                if (turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        if (toolDisplayName(tool) !== "research_save") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.id !== "string" || typeof item?.link !== "string") continue;
                        found.set(item.id, item);
                    }
                }
                return [...found.values()];
            },

            watchJob(job) {
                const jobId = job?.job_id;
                if (!jobId || this._timers[jobId] || this.jobStates[jobId]?.status === "done") return;
                const poll = async () => {
                    try {
                        const state = await simpleApiFetch(url("job", {id: jobId}));
                        this.jobStates = {...this.jobStates, [jobId]: state};
                        if (state.status === "running") {
                            this._timers[jobId] = setTimeout(poll, 2200);
                        } else {
                            delete this._timers[jobId];
                        }
                    } catch (error) {
                        // no connection, such as a phone that was asleep: the research itself goes on
                        if (error instanceof TypeError) {
                            this._timers[jobId] = setTimeout(poll, 5000);
                            return;
                        }
                        delete this._timers[jobId];
                        this.jobStates = {
                            ...this.jobStates,
                            [jobId]: {job_id: jobId, status: "error", error: message(error)},
                        };
                    }
                };
                poll();
            },

            async cancelJob(jobId) {
                try {
                    await simpleApiPost(prefix + "cancel", {id: jobId});
                    if (this._timers[jobId]) {
                        clearTimeout(this._timers[jobId]);
                        delete this._timers[jobId];
                    }
                    this.jobStates = {
                        ...this.jobStates,
                        [jobId]: {...(this.jobStates[jobId] || {}), status: "cancelled", error: "Cancelled by user."},
                    };
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            jobBadge(jobId) {
                const status = this.jobStates[jobId]?.status || "running";
                if (status === "running") return "RESEARCHING";
                if (status === "cancelled") return "CANCELLED";
                if (status === "error") return "FAILED";
                return "REPORT";
            },

            jobSubtitle(jobId) {
                const state = this.jobStates[jobId];
                if (!state) return "Starting deep research…";
                if (state.status === "error" || state.status === "cancelled") {
                    return state.error || state.status;
                }
                const prog = state.progress || {};
                const parts = [];
                if (prog.message) parts.push(prog.message);
                if (prog.total_sources) parts.push(plural(prog.total_sources, "source"));
                if (state.elapsed_sec) parts.push(duration(state.elapsed_sec));
                return parts.join(" · ") || "Planning research…";
            },

            statsLabel(report) {
                const parts = [];
                const stats = report?.stats || {};
                if (stats.missing) parts.push(stats.missing === "ending" ? "Ending is missing" : "Only the notes");
                if (stats.out_of_time) parts.push(`Time ran out after round ${stats.rounds} of ${stats.max_rounds}`);
                else if (stats.rounds) parts.push(plural(stats.rounds, "round"));
                parts.push(plural(report?.citation_count ?? stats.sources ?? 0, "source"));
                if (stats.duration_sec) parts.push(duration(stats.duration_sec));
                if (stats.model) parts.push(stats.model);
                return parts.join(" · ");
            },

            renderMarkdown(source) {
                return DOMPurify.sanitize(marked.parse(source || ""), {
                    ALLOWED_TAGS: ["p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li",
                        "pre", "code", "strong", "em", "del", "blockquote", "table", "thead", "tbody",
                        "tr", "th", "td", "hr", "br", "a"],
                    ALLOWED_ATTR: ["href"],
                }).replaceAll("<a href=", '<a target="_blank" rel="noopener noreferrer" href=');
            },

            async toggleRead(reportId) {
                const next = !this.expanded[reportId];
                this.expanded = {...this.expanded, [reportId]: next};
                if (next && !this.details[reportId]) {
                    try {
                        const data = await simpleApiFetch(url("open", {id: reportId}));
                        this.details = {...this.details, [reportId]: data};
                    } catch (error) {
                        Alpine.store("ui").toast(message(error));
                        this.expanded = {...this.expanded, [reportId]: false};
                    }
                }
            },

            async openInDocs(reportId) {
                try {
                    const saved = await simpleApiPost(prefix + "save_doc", {id: reportId});
                    if (!Alpine.store("documents")) throw Error("Turn on the Documents module to open this report.");
                    await Alpine.store("documents").open(saved.id);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            async download(report) {
                try {
                    const response = await fetch(url("download", {id: report.id}));
                    if (!response.ok) throw Error("Report unavailable.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = (report.title || "report").replace(/[^A-Za-z0-9._-]+/g, "_") + ".md";
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
        });
    });

    function openHash() {
        const match = location.hash.match(reportLink);
        if (!match || window.ADMIN_SETTINGS_DISABLED || !window.Alpine?.store("research")) return;
        history.replaceState(null, "", location.pathname + location.search);
        Alpine.store("research").openInDocs(match[1]);
    }
    document.addEventListener("alpine:initialized", openHash);
    window.addEventListener("hashchange", openHash);
})();
