// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:10 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/pi_coder/";
    const endpoint = (route, params = {}) => {
        const qs = new URLSearchParams(params).toString();
        return prefix + route + (qs ? "?" + qs : "");
    };
    const errMsg = error => typeof error === "string" ? error : error?.message || "Pi Coder request failed.";

    document.addEventListener("alpine:init", () => {
        Alpine.store("piCoder", {
            open: false,
            piAvailable: null,
            piError: "",
            active: [],
            recent: [],
            workspaces: [],
            selectedId: "",
            selected: null,
            expandedSteps: {},
            filePreview: null,
            _pollTimer: null,
            _watchTimer: null,

            init() {
                // Lightweight idle watcher: only poll status while a chat reply is streaming,
                // a Pi run is active, or the drawer is open.
                this._watchTimer = setInterval(() => {
                    const streamStore = Alpine.store("stream");
                    const generating = Boolean(streamStore?.isStreaming?.());
                    if (this.open || this.active.length > 0 || generating) {
                        this.refresh(false);
                    }
                }, 1500);
                this.refresh(false);
            },

            get activeRun() {
                return this.active.length ? this.active[0] : null;
            },

            allRuns() {
                return [...this.active, ...this.recent];
            },

            headerLabel() {
                const run = this.activeRun;
                if (!run) return "Pi";
                const tool = run.current_tool ? run.current_tool.split(":")[0] : "coding";
                return `Pi · ${tool} ${Math.round(run.elapsed_sec || 0)}s`;
            },

            headerTitle() {
                const run = this.activeRun;
                if (run) return `Pi Coder running in ${run.workspace}: ${run.current_tool || run.task}`;
                return "Open Pi Coder activity drawer";
            },

            statusBadge() {
                const status = this.selected?.status || (this.activeRun ? "running" : "idle");
                if (status === "running") return "CODING";
                if (status === "done") return "DONE";
                if (status === "cancelled") return "CANCELLED";
                if (status === "error") return "FAILED";
                return "IDLE";
            },

            outputs(turn) {
                if (turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        if (toolDisplayName(tool) !== "pi_coder_run") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.run_id !== "string") continue;
                        found.set(item.run_id, item);
                    }
                }
                return [...found.values()];
            },

            cardSubtitle(run) {
                const parts = [];
                if (run.tool_count != null) parts.push(`${run.tool_count} tool${run.tool_count === 1 ? "" : "s"}`);
                const changed = (run.files_changed || []).length;
                if (changed) parts.push(`${changed} file${changed === 1 ? "" : "s"}`);
                if (run.elapsed_sec != null) parts.push(`${Math.round(run.elapsed_sec)}s`);
                return parts.join(" · ") || "Completed";
            },

            toggle() {
                this.open = !this.open;
                if (this.open) this.refresh(true);
            },

            close() {
                this.open = false;
            },

            async openRun(runId) {
                this.open = true;
                await this.selectRun(runId);
                this.refresh(false);
            },

            async selectRun(runId) {
                if (!runId) return;
                this.selectedId = runId;
                this.filePreview = null;
                try {
                    this.selected = await simpleApiFetch(endpoint("run", {id: runId}));
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            toggleStep(stepId) {
                this.expandedSteps = {...this.expandedSteps, [stepId]: !this.expandedSteps[stepId]};
            },

            async viewFile(workspace, path) {
                try {
                    this.filePreview = await simpleApiFetch(endpoint("file", {workspace, path}));
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async cancel(runId) {
                try {
                    await simpleApiPost(prefix + "cancel", {id: runId});
                    Alpine.store("ui").toast("Cancelled Pi Coder run.");
                    await this.refresh(true);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async refresh(forceDetail) {
                try {
                    const snap = await simpleApiFetch(endpoint("status"));
                    this.piAvailable = snap.pi_available;
                    this.piError = snap.pi_error || "";
                    this.active = snap.active || [];
                    this.recent = snap.recent || [];
                    this.workspaces = snap.workspaces || [];

                    // Prefer newest active run automatically if nothing is selected or previous was idle.
                    if (this.active.length > 0 && (!this.selectedId || this.selected?.status !== "running")) {
                        this.selectedId = this.active[0].run_id;
                    } else if (!this.selectedId && this.recent.length > 0) {
                        this.selectedId = this.recent[0].run_id;
                    }

                    if (this.open && this.selectedId && (forceDetail || this.selected?.status === "running" || this.selected?.run_id !== this.selectedId || this.active.some(item => item.run_id === this.selectedId))) {
                        this.selected = await simpleApiFetch(endpoint("run", {id: this.selectedId}));
                    }
                } catch (_) {
                    // Ignore transient polling failures (e.g. while server restarts).
                }
            },
        });
    });
})();
