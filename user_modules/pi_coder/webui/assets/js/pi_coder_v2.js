// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:05 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/pi_coder/";
    const endpoint = (route, params = {}) => {
        const qs = new URLSearchParams(params).toString();
        return prefix + route + (qs ? "?" + qs : "");
    };
    const errMsg = error => typeof error === "string" ? error : error?.message || "Pi Coder request failed.";

    const PI_ICON_SVG =
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="20" height="20" fill="none" ' +
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
        '<path d="M5 7h14"/>' +
        '<path d="M9 7v11"/>' +
        '<path d="M15 7v8a3 3 0 0 0 3 3"/>' +
        '</svg>';

    function findPhotoTab(root = document) {
        const direct = root.querySelector(
            '.sidebar-tab[data-tab^="stable_diffusion/"], .sidebar-tab[data-tab*="gallery" i], .sidebar-tab[data-tab*="image" i]'
        );
        if (direct) return direct;
        return Array.from(root.querySelectorAll(".sidebar-tab-list .sidebar-tab")).find(item => {
            const label = (item.getAttribute("title") || item.getAttribute("aria-label") || "").trim().toLowerCase();
            return label.includes("gallery") || label.includes("image") || label.includes("photo");
        }) || null;
    }

    function syncSidebarButton(store) {
        const btn = document.querySelector(".pi-sidebar-nav");
        if (!btn || !store) return;
        const running = store.activeRun !== null;
        btn.classList.toggle("active", Boolean(store.open));
        btn.classList.toggle("is-running", running);
        btn.title = store.navTitle();
        btn.setAttribute("aria-pressed", store.open ? "true" : "false");
    }

    function mountSidebarButton() {
        function place() {
            const tabList = document.querySelector(".sidebar-tab-list");
            const photoTab = findPhotoTab();
            if (!tabList && !photoTab) return false;

            let btn = document.querySelector(".pi-sidebar-nav");
            if (!btn) {
                btn = document.createElement("button");
                btn.type = "button";
                btn.className = "sidebar-tab ext pi-sidebar-nav";
                btn.title = "Pi Coder";
                btn.setAttribute("aria-label", "Pi Coder");
                btn.innerHTML = PI_ICON_SVG + '<span class="pi-nav-dot" aria-hidden="true"></span>';
                btn.addEventListener("click", () => {
                    const store = window.Alpine?.store?.("piCoder");
                    if (store) store.toggle();
                });
            }

            if (photoTab) {
                if (photoTab.nextElementSibling !== btn) photoTab.after(btn);
                syncSidebarButton(window.Alpine?.store?.("piCoder"));
                return true;
            }
            if (tabList) {
                if (btn.parentElement !== tabList) tabList.append(btn);
                syncSidebarButton(window.Alpine?.store?.("piCoder"));
                return true;
            }
            return false;
        }

        if (place()) return;
        const target = document.getElementById("sidebar") || document.body;
        const observer = new MutationObserver(() => {
            if (place()) observer.disconnect();
        });
        observer.observe(target, { childList: true, subtree: true });
        document.addEventListener("alpine:initialized", () => {
            place();
        }, { once: true });
    }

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
            _watchTimer: null,

            init() {
                mountSidebarButton();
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

            navTitle() {
                const run = this.activeRun;
                if (run) {
                    const tool = run.current_tool ? run.current_tool.split(":")[0] : "coding";
                    return `Pi Coder · ${tool} (${Math.round(run.elapsed_sec || 0)}s)`;
                }
                return "Pi Coder";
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
                syncSidebarButton(this);
                if (this.open) this.refresh(true);
            },

            close() {
                this.open = false;
                syncSidebarButton(this);
            },

            async openRun(runId) {
                this.open = true;
                syncSidebarButton(this);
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
                    syncSidebarButton(this);

                    if (this.active.length > 0 && (!this.selectedId || this.selected?.status !== "running")) {
                        this.selectedId = this.active[0].run_id;
                    } else if (!this.selectedId && this.recent.length > 0) {
                        this.selectedId = this.recent[0].run_id;
                    }

                    if (this.open && this.selectedId && (forceDetail || this.selected?.status === "running" || this.selected?.run_id !== this.selectedId || this.active.some(item => item.run_id === this.selectedId))) {
                        this.selected = await simpleApiFetch(endpoint("run", {id: this.selectedId}));
                    }
                } catch (_) {
                    // Ignore transient polling failures.
                }
            },
        });
    });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", mountSidebarButton, { once: true });
    } else {
        mountSidebarButton();
    }
})();
