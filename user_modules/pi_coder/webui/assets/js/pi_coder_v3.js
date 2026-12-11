// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:20 +08:00 harness:Antigravity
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
            tab: "live",
            showThinking: false,
            piAvailable: null,
            piError: "",
            binding: null,
            active: [],
            recent: [],
            sessions: [],
            workspaces: [],
            selectedId: "",
            selected: null,
            expandedSteps: {},
            filePreview: null,
            filesWorkspace: "",
            filesList: [],
            filesError: "",
            _lastChatId: "",
            _watchTimer: null,

            init() {
                mountSidebarButton();
                this._watchTimer = setInterval(() => {
                    const streamStore = Alpine.store("stream");
                    const chatStore = Alpine.store("chat");
                    const currentChat = String(chatStore?.selectedChat || "");
                    const chatChanged = currentChat !== this._lastChatId;
                    if (chatChanged) this._lastChatId = currentChat;

                    const generating = Boolean(streamStore?.isStreaming?.());
                    if (chatChanged || this.open || this.active.length > 0 || generating) {
                        this.refresh(false);
                    }
                }, 900);
                this.refresh(false);
            },

            get activeRun() {
                return this.active.length ? this.active[0] : null;
            },

            allRuns() {
                return [...this.active, ...this.recent];
            },

            activeWorkspaceLabel() {
                if (this.tab === "live") return this.selected?.workspace || this.binding?.workspace || "";
                if (this.tab === "files") {
                    const match = this.workspaces.find(ws => ws.path === this.filesWorkspace || ws.name === this.filesWorkspace);
                    return match?.name || this.filesWorkspace || "";
                }
                return this.binding?.workspace || "";
            },

            navTitle() {
                const run = this.activeRun;
                if (run) {
                    const tool = run.current_tool ? run.current_tool.split(":")[0] : "coding";
                    return `Pi Coder · ${tool} (${Math.round(run.elapsed_sec || 0)}s)`;
                }
                if (this.binding) return `Pi Coder · ${this.binding.workspace}`;
                return "Pi Coder";
            },

            statusBadge() {
                const status = this.activeRun ? "running" : (this.selected?.status || "idle");
                if (status === "running") return "CODING";
                if (status === "done") return "DONE";
                if (status === "cancelled") return "CANCELLED";
                if (status === "error") return "FAILED";
                return "IDLE";
            },

            usageLabel(usage) {
                if (!usage || !usage.totalTokens) return "";
                const parts = [`${usage.totalTokens.toLocaleString()} tok`];
                if (usage.input) parts.push(`in ${usage.input.toLocaleString()}`);
                if (usage.output) parts.push(`out ${usage.output.toLocaleString()}`);
                if (usage.cacheRead) parts.push(`cache ${usage.cacheRead.toLocaleString()}`);
                return parts.join(" · ");
            },

            formatBytes(size) {
                const n = Number(size || 0);
                if (n < 1024) return `${n} B`;
                if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
                return `${(n / (1024 * 1024)).toFixed(1)} MB`;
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

            stepExpanded(step) {
                if (!step) return false;
                if (step.id in this.expandedSteps) return Boolean(this.expandedSteps[step.id]);
                // Auto-expand running tools and edit/write diffs so live coding stays visible.
                return step.status === "running" || Boolean(step.patch);
            },

            toggleStep(stepId) {
                const current = this.stepExpanded((this.selected?.tool_events || []).find(s => s.id === stepId));
                this.expandedSteps = {...this.expandedSteps, [stepId]: !current};
            },

            setTab(nextTab) {
                this.tab = nextTab;
                if (nextTab === "files") {
                    const target = this.filesWorkspace || this.selected?.workspace_path || this.binding?.workspace_path || this.workspaces[0]?.path || "";
                    if (target) {
                        this.filesWorkspace = target;
                        this.loadFiles(target);
                    }
                }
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
                this.tab = "live";
                syncSidebarButton(this);
                await this.selectRun(runId);
                this.refresh(false);
            },

            async openFiles(workspace) {
                this.open = true;
                this.tab = "files";
                this.filePreview = null;
                syncSidebarButton(this);
                await this.refresh(false);
                const resolved = workspace || this.binding?.workspace_path || this.workspaces[0]?.path || "";
                if (resolved) {
                    this.filesWorkspace = resolved;
                    await this.loadFiles(resolved);
                }
            },

            async openSessions() {
                this.open = true;
                this.tab = "sessions";
                syncSidebarButton(this);
                await this.refresh(false);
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

            async loadFiles(workspace) {
                if (!workspace) return;
                this.filesError = "";
                try {
                    const data = await simpleApiFetch(endpoint("files", {workspace}));
                    this.filesWorkspace = data.workspace_path || workspace;
                    this.filesList = data.files || [];
                } catch (error) {
                    this.filesList = [];
                    this.filesError = errMsg(error);
                }
            },

            async viewFile(workspace, path) {
                try {
                    this.filePreview = await simpleApiFetch(endpoint("file", {workspace, path}));
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async attachSession(sess) {
                try {
                    const res = await simpleApiPost(prefix + "bind", {
                        session_id: sess.session_id,
                        workspace: sess.workspace_path || sess.workspace,
                    });
                    this.binding = res.binding;
                    syncSidebarButton(this);
                    Alpine.store("ui").toast(`Attached Pi session ${sess.workspace} (${sess.session_id.slice(0, 8)}) to this chat.`);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async detachChat() {
                try {
                    await simpleApiPost(prefix + "bind", {detach: true});
                    this.binding = null;
                    syncSidebarButton(this);
                    Alpine.store("ui").toast("Detached Pi session. Next coding task will start fresh.");
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async cancel(runId) {
                try {
                    await simpleApiPost(prefix + "cancel", {id: runId});
                    Alpine.store("ui").toast("Stopped Pi Coder run.");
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
                    this.binding = snap.binding || null;
                    this.active = snap.active || [];
                    this.recent = snap.recent || [];
                    this.sessions = snap.sessions || [];
                    this.workspaces = snap.workspaces || [];
                    syncSidebarButton(this);

                    if (this.active.length > 0 && (!this.selectedId || this.selected?.status !== "running")) {
                        this.selectedId = this.active[0].run_id;
                    } else if (!this.selectedId && this.recent.length > 0) {
                        this.selectedId = this.recent[0].run_id;
                    }

                    if (this.open && this.tab === "live" && this.selectedId && (forceDetail || this.selected?.status === "running" || this.selected?.run_id !== this.selectedId || this.active.some(item => item.run_id === this.selectedId))) {
                        this.selected = await simpleApiFetch(endpoint("run", {id: this.selectedId}));
                    }
                    if (this.open && this.tab === "files" && !this.filesWorkspace && this.workspaces.length > 0) {
                        this.filesWorkspace = this.binding?.workspace_path || this.workspaces[0].path;
                        this.loadFiles(this.filesWorkspace);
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
