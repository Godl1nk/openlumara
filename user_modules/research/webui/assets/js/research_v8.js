// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 14:08 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/research/";
    const reportLink = /^#research\/([a-f0-9]{32})$/;
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "Research request failed.";
    const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;
    const duration = seconds => seconds < 90 ? `${Math.round(seconds)}s` : `${Math.round(seconds / 60)} min`;

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:20 +08:00 harness:Claude
    const readResults = new WeakMap();
    function toolResults(turn, names) {
        if (turn.role !== "assistant") return [];
        const found = [];
        for (const tool of (turn.steps ?? []).flatMap(step => step.tool_calls ?? [])) {
            const name = toolDisplayName(tool);
            if (!names.includes(name)) continue;
            if (!readResults.has(tool)) {
                const result = toolResponse(tool);
                if (!result) continue;
                readResults.set(tool, result);
            }
            const {status, content} = readResults.get(tool);
            if (status === "success" && content) found.push({name, content, args: tool._metadata?.args_parsed ?? {}});
        }
        return found;
    }

    // ours and the author's web tools: pages the AI opened, and pages a search only listed
    const openedPages = {
        research_fetch: ({content}) => [content],
        web_reader_read: ({content, args}) => [{url: args.path, title: content.web_content?.title}],
        web_reader_read_multiple: ({content, args}) => [].concat(content).map((page, index) => page?.status === "success"
            && {url: args.paths?.[index]?.path ?? args.paths?.[index], title: page.content?.web_content?.title}),
    };
    const listedPages = {
        research_search: ({content}) => content.results ?? [],
        web_search_text: ({content}) => [].concat(content).flatMap(part => part?.web_content ?? []),
    };
    listedPages.web_search_news = listedPages.web_search_text;

    const pageKey = address => address.replace(/^https?:\/\/(www\.)?/i, "").replace(/#.*$/, "").replace(/\/$/, "");
    function siteOf(address) {
        try {
            return /^https?:/i.test(address) ? new URL(address).hostname.replace(/^www\./, "") : "";
        } catch {
            return "";
        }
    }
    function pagesOf(turn, readers) {
        const pages = new Map();
        for (const result of toolResults(turn, Object.keys(readers))) {
            for (const page of readers[result.name](result)) {
                const address = String(page?.url || page?.href || "");
                const site = siteOf(address);
                if (!site || pages.has(pageKey(address))) continue;
                pages.set(pageKey(address), {url: address, site, title: String(page.title || "").trim() || site});
            }
        }
        return pages;
    }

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
            planDrafts: {},  // job id -> the plan being edited, one question per line
            _timers: {},

            jobs(turn) {
                const jobs = toolResults(turn, ["research_deep"]).map(({content}) => content);
                return [...new Map(jobs.filter(job => typeof job.job_id === "string").map(job => [job.job_id, job])).values()];
            },

            outputs(turn) {
                const saved = toolResults(turn, ["research_save"]).map(({content}) => content);
                return [...new Map(saved.filter(item => typeof item.id === "string" && typeof item.link === "string")
                    .map(item => [item.id, item])).values()];
            },

            // pages the answer links to, then the others it opened; with neither, what its searches listed
            sources(turn) {
                const listed = pagesOf(turn, listedPages);
                const opened = pagesOf(turn, openedPages);
                if (!listed.size && !opened.size) return [];
                const answer = (turn.final_messages ?? []).map(part => part.content || "").join("\n");
                if (!answer.trim()) return [];
                const linked = new Set([...answer.matchAll(/https?:\/\/[^\s<>"'\]]+/gi)]
                    .flatMap(([address]) => [pageKey(address), pageKey(address.replace(/[).,;:!?*]+$/, ""))]));
                const used = [...new Map([...listed, ...opened])].filter(([key]) => linked.has(key));
                const pages = [...new Map([...used, ...opened]).values()];
                const shown = pages.length ? pages : [...listed.values()].slice(0, 8);
                const sites = [...new Set(shown.map(page => page.site))];
                return [{
                    label: pages.length ? "Sources" : "Search results",
                    sites: sites.slice(0, 3).join(", ") + (sites.length > 3 ? ` +${sites.length - 3}` : ""),
                    pages: shown,
                }];
            },

            watchJob(job) {
                const jobId = job?.job_id;
                if (!jobId || this._timers[jobId] || this.jobStates[jobId]?.status === "done") return;
                const poll = async () => {
                    try {
                        const state = await simpleApiFetch(url("job", {id: jobId}));
                        this.jobStates = {...this.jobStates, [jobId]: state};
                        if (state.status === "running") {
                            this._timers[jobId] = setTimeout(poll, state.plan ? 1000 : 2200);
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

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 13:30 +08:00 harness:Claude
            planOf(jobId) {
                const state = this.jobStates[jobId];
                return state?.status === "running" ? state.plan : null;
            },

            async editPlan(jobId) {
                this.planDrafts[jobId] = this.planOf(jobId).parts.join("\n");
                await this.answerPlan(jobId, {hold: true});
            },

            startPlan(jobId) {
                const draft = this.planDrafts[jobId];
                return this.answerPlan(jobId, {parts: draft === undefined ? this.planOf(jobId).parts : draft.split("\n")});
            },

            async answerPlan(jobId, answer) {
                try {
                    const {started} = await simpleApiPost(prefix + "plan", {id: jobId, ...answer});
                    if (!started) return;
                    delete this.planDrafts[jobId];
                    delete this.jobStates[jobId].plan;
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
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
                if (this.planOf(jobId)) return "PLAN";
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
                if (state.plan) return state.plan.held ? "Waiting for your plan" : `Starts in ${state.plan.seconds_left}s`;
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
