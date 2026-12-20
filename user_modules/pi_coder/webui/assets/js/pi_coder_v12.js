// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:55 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/pi_coder/";
    const endpoint = (route, params = {}) => {
        const qs = new URLSearchParams(params).toString();
        return prefix + route + (qs ? "?" + qs : "");
    };
    const errMsg = error => typeof error === "string" ? error : error?.message || "Pi Coder request failed.";
    const esc = value => String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");

    const EXT_LANG = {
        py: "python", js: "javascript", mjs: "javascript", cjs: "javascript", jsx: "javascript",
        ts: "typescript", tsx: "typescript", json: "json", html: "xml", htm: "xml", xml: "xml",
        svg: "xml", css: "css", scss: "scss", less: "less", sh: "bash", bash: "bash", zsh: "bash",
        ps1: "powershell", yml: "yaml", yaml: "yaml", md: "markdown", sql: "sql", rs: "rust",
        go: "go", c: "c", h: "c", cpp: "cpp", cc: "cpp", hpp: "cpp", java: "java", kt: "kotlin",
        rb: "ruby", php: "php", toml: "ini", ini: "ini", cfg: "ini", conf: "ini",
        dockerfile: "dockerfile", makefile: "makefile",
    };

    function langFromPath(path) {
        const name = String(path || "").split(/[\\/]/).pop().toLowerCase();
        if (name === "dockerfile") return "dockerfile";
        if (name === "makefile") return "makefile";
        const dot = name.lastIndexOf(".");
        if (dot === -1) return "";
        return EXT_LANG[name.slice(dot + 1)] || "";
    }

    function highlightHtml(code, pathOrLang) {
        const src = String(code ?? "");
        if (!window.hljs || !src) return esc(src);
        const lang = pathOrLang && hljs.getLanguage(pathOrLang) ? pathOrLang : langFromPath(pathOrLang);
        try {
            if (lang && hljs.getLanguage(lang)) {
                return hljs.highlight(src, {language: lang, ignoreIllegals: true}).value;
            }
        } catch (_) {
            // Fall back to escaped plain text.
        }
        return esc(src);
    }

    // Split hljs-highlighted HTML into lines while properly closing/reopening span tags across line breaks.
    function splitHighlightedLines(html) {
        const lines = [];
        const openTags = [];
        let current = "";
        const tokenRe = /(<span\b[^>]*>|<\/span>|\n)/g;
        let lastIdx = 0;
        let match;
        while ((match = tokenRe.exec(html)) !== null) {
            current += html.slice(lastIdx, match.index);
            const tok = match[0];
            if (tok === "\n") {
                current += "</span>".repeat(openTags.length);
                lines.push(current);
                current = openTags.join("");
            } else if (tok === "</span>") {
                if (openTags.length) openTags.pop();
                current += tok;
            } else {
                openTags.push(tok);
                current += tok;
            }
            lastIdx = match.index + tok.length;
        }
        current += html.slice(lastIdx);
        current += "</span>".repeat(openTags.length);
        lines.push(current);
        return lines;
    }

    function renderCodeBlockHtml(code, path, maxLines = 0) {
        const raw = String(code ?? "");
        const rawLines = raw.split("\n");
        const truncatedCount = maxLines > 0 && rawLines.length > maxLines ? rawLines.length - maxLines : 0;
        const slice = truncatedCount > 0 ? rawLines.slice(0, maxLines).join("\n") : raw;
        const highlightedLines = splitHighlightedLines(highlightHtml(slice, path));
        let out = '<div class="pi-code-lines">';
        for (let idx = 0; idx < highlightedLines.length; idx++) {
            out += `<div class="pi-code-row"><span class="pi-ln">${idx + 1}</span><span class="pi-code-cell">${highlightedLines[idx] || " "}</span></div>`;
        }
        if (truncatedCount > 0) {
            out += `<div class="pi-code-more">… (+${truncatedCount} more lines)</div>`;
        }
        out += "</div>";
        return out;
    }

    // Safe ANSI SGR escape sequence renderer (escapes HTML first, then maps SGR color/style codes).
    function renderAnsiHtml(rawText) {
        const escaped = esc(rawText ?? "");
        const strippedOsc = escaped.replace(/\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)/g, "");
        const sgrRe = /\x1b\[([0-9;]*)([A-Za-z])/g;
        let result = "";
        let lastIdx = 0;
        let bold = false;
        let dim = false;
        let fg = "";
        let spanOpen = false;
        let match;

        const openSpan = () => {
            const classes = [];
            if (bold) classes.push("pi-ansi-bold");
            if (dim) classes.push("pi-ansi-dim");
            if (fg) classes.push(`pi-ansi-${fg}`);
            if (!classes.length) return "";
            spanOpen = true;
            return `<span class="${classes.join(" ")}">`;
        };

        while ((match = sgrRe.exec(strippedOsc)) !== null) {
            result += strippedOsc.slice(lastIdx, match.index);
            lastIdx = match.index + match[0].length;
            if (match[2] !== "m") continue;
            const codes = (match[1] || "0").split(";").map(n => parseInt(n || "0", 10));
            for (const code of codes) {
                if (code === 0) {
                    bold = false;
                    dim = false;
                    fg = "";
                } else if (code === 1) {
                    bold = true;
                } else if (code === 2) {
                    dim = true;
                } else if (code === 22) {
                    bold = false;
                    dim = false;
                } else if (code === 39) {
                    fg = "";
                } else if ((code >= 30 && code <= 37) || (code >= 90 && code <= 97)) {
                    fg = String(code);
                }
            }
            if (spanOpen) {
                result += "</span>";
                spanOpen = false;
            }
            result += openSpan();
        }
        result += strippedOsc.slice(lastIdx);
        if (spanOpen) result += "</span>";
        return result;
    }

    function renderMarkdownHtml(source) {
        // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
        const src = String(source || "").trim();
        if (!src) return "";
        if (src.length > 16000 || typeof window.marked?.parse !== "function" || typeof window.DOMPurify?.sanitize !== "function") {
            const preview = src.length > 16000 ? "…\n" + src.slice(-16000) : src;
            return `<pre class="pi-term-text">${esc(preview)}</pre>`;
        }
        const clean = DOMPurify.sanitize(marked.parse(src), {
            ALLOWED_TAGS: [
                "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li",
                "pre", "code", "strong", "em", "del", "blockquote", "table",
                "thead", "tbody", "tr", "th", "td", "hr", "br", "a", "span",
            ],
            ALLOWED_ATTR: ["href", "target", "rel", "class"],
        });
        if (!window.hljs) return clean;
        const host = document.createElement("div");
        host.innerHTML = clean;
        for (const block of host.querySelectorAll("pre > code")) {
            const cls = block.className || "";
            const langMatch = cls.match(/language-([a-z0-9_-]+)/i);
            const lang = langMatch ? langMatch[1] : "";
            const text = block.textContent || "";
            if (!lang || text.length > 12000 || !hljs.getLanguage(lang)) continue;
            try {
                block.innerHTML = hljs.highlight(text, {language: lang, ignoreIllegals: true}).value;
                block.classList.add("hljs");
            } catch (_) {
                // Keep sanitized plain text.
            }
        }
        return host.innerHTML;
    }

    function renderDiffHtml(diffText, filePath = "") {
        // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
        const lang = langFromPath(filePath);
        const lines = String(diffText || "").split("\n");
        const allowHighlight = Boolean(lang) && lines.length <= 200;
        return lines.map(line => {
            // Pi line-numbered format: "+5 code", "-4 code", " 2 code", or "1 code"
            const numbered = line.match(/^([+\- ])\s*(\d+)\s?(.*)$/) || line.match(/^()(\d+)\s(.*)$/);
            if (numbered) {
                const sign = numbered[1] === "+" || numbered[1] === "-" ? numbered[1] : " ";
                const num = numbered[2];
                const code = numbered[3] ?? "";
                const cls = sign === "+" ? "is-add" : (sign === "-" ? "is-del" : "");
                const body = allowHighlight ? highlightHtml(code, lang) : esc(code);
                return (
                    `<div class="pi-diff-row ${cls}">` +
                    `<span class="pi-diff-sign">${esc(sign)}</span>` +
                    `<span class="pi-diff-ln">${esc(num)}</span>` +
                    `<span class="pi-diff-code">${body || " "}</span>` +
                    `</div>`
                );
            }
            const sign = line.startsWith("+") ? "+" : (line.startsWith("-") ? "-" : " ");
            const cls = sign === "+" ? "is-add" : (sign === "-" ? "is-del" : (line.startsWith("@@") ? "is-hunk" : ""));
            const content = sign !== " " ? line.slice(1) : line;
            const body = allowHighlight && !line.startsWith("@@") && !line.startsWith("+++") && !line.startsWith("---")
                ? highlightHtml(content, lang)
                : esc(content);
            return (
                `<div class="pi-diff-row ${cls}">` +
                `<span class="pi-diff-sign">${esc(sign)}</span>` +
                `<span class="pi-diff-ln"></span>` +
                `<span class="pi-diff-code">${body || " "}</span>` +
                `</div>`
            );
        }).join("");
    }

    function renderGitDiffHtml(diffText) {
        return String(diffText || "").split("\n").map(line => {
            if (/^\s*\?\?\s+/.test(line) || /^\s*A\s+/.test(line)) {
                return `<div class="pi-git-line is-add">${esc(line)}</div>`;
            }
            if (/^\s*D\s+/.test(line)) {
                return `<div class="pi-git-line is-del">${esc(line)}</div>`;
            }
            if (/^\s*M\s+/.test(line)) {
                return `<div class="pi-git-line is-mod">${esc(line)}</div>`;
            }
            if (line.includes("|") && /[+-]+$/.test(line.trim())) {
                const match = line.match(/^(.*?)([+-]+)(\s*)$/);
                if (match) {
                    const bar = match[2].replace(/\++/g, s => `<span class="pi-git-plus">${s}</span>`)
                        .replace(/-+/g, s => `<span class="pi-git-minus">${s}</span>`);
                    return `<div class="pi-git-line">${esc(match[1])}${bar}</div>`;
                }
            }
            return `<div class="pi-git-line">${esc(line)}</div>`;
        }).join("");
    }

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
                    if (!store) return;
                    store.toggle();
                    const ui = window.Alpine?.store?.("ui");
                    if (store.open && ui?.isMobile) ui.showSidebar = false;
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

    function toolPromptSymbol(toolName) {
        if (toolName === "bash" || toolName === "powershell") return "$";
        if (toolName === "edit" || toolName === "write") return "✎";
        if (toolName === "read") return "◉";
        if (toolName === "grep" || toolName === "find") return "⌕";
        if (toolName === "ls") return "⊞";
        return "▸";
    }

    function imageKey(img) {
        if (!img) return "";
        if (img.kind === "capture" && img.capture) return `cap:${img.capture}`;
        return `ws:${img.workspace || ""}::${img.path || ""}`;
    }

    function buildEntryHtml(item, wsRef, store) {
        if (item.kind === "thinking") {
            const text = String(item.text || "").trim();
            if (!text) return "";
            return (
                `<div class="pi-term-think">` +
                `<div class="pi-term-think-label">thinking</div>` +
                `<pre class="pi-term-think-text">${esc(text)}</pre>` +
                `</div>`
            );
        }
        if (item.kind === "text") {
            const text = String(item.text || "").trim();
            if (!text) return "";
            return `<div class="pi-term-md">${renderMarkdownHtml(text)}</div>`;
        }
        const toolName = item.tool || "tool";
        const sym = toolPromptSymbol(toolName);
        const dur = item.status === "running"
            ? "live…"
            : (item.duration_ms != null ? `${item.duration_ms}ms` : "");
        const statusCls = item.status === "running" ? "is-running" : (item.is_error ? "is-error" : "is-done");
        const isFileTool = (toolName === "read" || toolName === "edit" || toolName === "write") && item.summary;

        let bodyHtml = "";
        if (item.patch?.kind === "diff" && item.patch.diff) {
            bodyHtml += `<div class="pi-diff-lines">${renderDiffHtml(item.patch.diff, item.summary)}</div>`;
        } else if (item.patch?.kind === "edit") {
            let editLines = "";
            if (item.patch.old) {
                editLines += renderDiffHtml("- " + String(item.patch.old).replace(/\n/g, "\n- "), item.summary);
            }
            if (item.patch.new) {
                editLines += renderDiffHtml("+ " + String(item.patch.new).replace(/\n/g, "\n+ "), item.summary);
            }
            if (editLines) bodyHtml += `<div class="pi-diff-lines">${editLines}</div>`;
        } else if (item.patch?.kind === "write" && item.patch.content) {
            bodyHtml += renderCodeBlockHtml(item.patch.content, item.summary, 28);
        }

        if (item.output_preview && !(item.patch?.kind === "diff") && (toolName === "bash" || toolName === "powershell" || item.is_error || item.status === "running")) {
            bodyHtml += `<pre class="pi-term-out">${renderAnsiHtml(item.output_preview)}</pre>`;
        }

        if (Array.isArray(item.images) && item.images.length) {
            const thumbs = item.images.map(img => {
                const key = imageKey(img);
                const blobUrl = store?.imageUrls?.[key] || "";
                if (!blobUrl && store) store.loadImage(img);
                const label = img.label || img.path || img.capture || "image";
                const dataAttrs = img.kind === "capture"
                    ? `data-img-kind="capture" data-img-capture="${esc(img.capture)}" data-img-label="${esc(label)}"`
                    : `data-img-kind="workspace" data-img-ws="${esc(img.workspace || wsRef)}" data-img-path="${esc(img.path)}" data-img-label="${esc(label)}"`;
                const inner = blobUrl
                    ? `<img src="${esc(blobUrl)}" alt="${esc(label)}" loading="lazy">`
                    : `<span class="pi-img-loading">Loading ${esc(label)}…</span>`;
                return `<button type="button" class="pi-img-thumb" data-pi-action="lightbox" ${dataAttrs} title="Click to inspect ${esc(label)}">${inner}<span class="pi-img-cap">${esc(label)}</span></button>`;
            }).join("");
            bodyHtml += `<div class="pi-term-images">${thumbs}</div>`;
        }

        const cmdHtml = isFileTool
            ? `<span class="pi-term-cmd"><span class="pi-term-verb">${esc(toolName)}</span> <button type="button" class="pi-file-link" data-pi-action="file" data-ws="${esc(wsRef)}" data-path="${esc(item.summary)}">${esc(item.summary)}</button></span>`
            : `<span class="pi-term-cmd">${esc(toolName === "bash" || toolName === "powershell" ? (item.summary || toolName) : `${toolName} ${item.summary || ""}`.trim())}</span>`;

        return (
            `<div class="pi-term-tool ${statusCls}">` +
            `<div class="pi-term-tool-line">` +
            `<span class="pi-term-sym">${esc(sym)}</span>` +
            cmdHtml +
            `<span class="pi-term-dur">${esc(dur)}</span>` +
            `</div>` +
            (bodyHtml ? `<div class="pi-term-tool-body">${bodyHtml}</div>` : "") +
            `</div>`
        );
    }

    function entrySignature(item, store) {
        if (!item) return "";
        if (item.kind === "thinking" || item.kind === "text") {
            const text = String(item.text || "");
            return `${item.kind}:${text.length}:${text.slice(-24)}`;
        }
        let imgLoaded = 0;
        for (const img of item.images || []) {
            if (store?.imageUrls?.[imageKey(img)]) imgLoaded++;
        }
        const out = String(item.output_preview || "");
        return `tool:${item.tool || ""}:${item.summary || ""}:${item.status || ""}:${item.duration_ms ?? ""}:${item.patch?.kind || ""}:${out.length}:${(item.images || []).length}:${imgLoaded}`;
    }

    function ensureTerminalChrome(container) {
        let headEl = container.querySelector(":scope > .pi-term-head");
        let wrapEl = container.querySelector(":scope > .pi-term-body-wrap");
        let scrollEl = wrapEl ? wrapEl.querySelector(":scope > .pi-term-scroll") : null;
        let jumpBtn = wrapEl ? wrapEl.querySelector(":scope > .pi-term-jump") : null;

        if (!headEl || !wrapEl || !scrollEl || !jumpBtn) {
            container.dataset.piHeadSig = "";
            container.dataset.piBodySig = "";
            container.innerHTML =
                `<div class="pi-term-head"></div>` +
                `<div class="pi-term-body-wrap">` +
                `<div class="pi-term-scroll" data-pi-stick="1"></div>` +
                `<button type="button" class="pi-term-jump" hidden>↓ Follow live</button>` +
                `</div>`;
            headEl = container.querySelector(":scope > .pi-term-head");
            wrapEl = container.querySelector(":scope > .pi-term-body-wrap");
            scrollEl = wrapEl.querySelector(":scope > .pi-term-scroll");
            jumpBtn = wrapEl.querySelector(":scope > .pi-term-jump");

            // Track whether user has scrolled away from the bottom; auto-scroll only while sticky.
            scrollEl.addEventListener("scroll", () => {
                if (scrollEl.dataset.piAutoScrolling === "1") return;
                const distFromBottom = scrollEl.scrollHeight - scrollEl.scrollTop - scrollEl.clientHeight;
                const atBottom = distFromBottom <= 24;
                scrollEl.dataset.piStick = atBottom ? "1" : "0";
                jumpBtn.hidden = atBottom || scrollEl.dataset.piRunning !== "1";
            }, { passive: true });

            jumpBtn.addEventListener("click", event => {
                event.stopPropagation();
                scrollEl.dataset.piStick = "1";
                jumpBtn.hidden = true;
                scrollEl.dataset.piAutoScrolling = "1";
                scrollEl.scrollTop = scrollEl.scrollHeight;
                requestAnimationFrame(() => { scrollEl.dataset.piAutoScrolling = "0"; });
            });
        }
        return { headEl, scrollEl, jumpBtn };
    }

    function renderInlineTerminal(container, run, store) {
        const { headEl, scrollEl, jumpBtn } = ensureTerminalChrome(container);

        if (!run) {
            if (container.dataset.piHeadSig !== "connecting") {
                container.dataset.piHeadSig = "connecting";
                headEl.innerHTML =
                    `<div class="pi-term-title"><span class="pi-term-dot is-running"></span><strong>pi</strong><span class="pi-term-sub">connecting…</span></div>`;
            }
            if (container.dataset.piBodySig !== "connecting") {
                container.dataset.piBodySig = "connecting";
                scrollEl.dataset.piRunning = "1";
                scrollEl.innerHTML = `<div class="pi-term-waiting">Starting Pi coding session… <span class="pi-term-cursor">▋</span></div>`;
            }
            return;
        }

        const isRunning = run.status === "running";
        scrollEl.dataset.piRunning = isRunning ? "1" : "0";
        if (run.run_id) container.dataset.piRunId = run.run_id;

        // 1. Update header independently so ticking elapsed_sec NEVER touches .pi-term-scroll.
        const headSig = `${run.run_id}|${run.status}|${run.workspace}|${run.model}|${run.continued_session}|${run.elapsed_sec}|${run.usage?.totalTokens || 0}`;
        if (container.dataset.piHeadSig !== headSig) {
            container.dataset.piHeadSig = headSig;
            const dotCls = isRunning ? "is-running" : (run.status === "done" ? "is-done" : "is-error");
            const tok = run.usage?.totalTokens ? `${Number(run.usage.totalTokens).toLocaleString()} tok` : "";
            const contBadge = run.continued_session ? `<span class="pi-tag">continued</span>` : "";
            const stopBtn = isRunning
                ? `<button type="button" class="pi-btn pi-btn-xs pi-btn-danger" data-pi-action="stop" data-run-id="${esc(run.run_id)}">Stop</button>`
                : "";
            const drawerBtn = run.run_id
                ? `<button type="button" class="pi-btn pi-btn-xs" data-pi-action="drawer" data-run-id="${esc(run.run_id)}">Drawer</button>`
                : "";

            headEl.innerHTML =
                `<div class="pi-term-title">` +
                `<span class="pi-term-dot ${dotCls}"></span>` +
                `<strong>pi</strong>` +
                `<span class="pi-term-ws">${esc(run.workspace || "default")}</span>` +
                `<span class="pi-term-sub">${esc(run.model || "")}</span>` +
                contBadge +
                `</div>` +
                `<div class="pi-term-actions">` +
                (tok ? `<span class="pi-term-stat">${esc(tok)}</span>` : "") +
                `<span class="pi-term-stat">${esc((run.elapsed_sec ?? 0) + "s")}</span>` +
                drawerBtn +
                stopBtn +
                `</div>`;
        }

        // 2. Incrementally reconcile stream entries inside the persistent .pi-term-scroll node.
        const entries = Array.isArray(run.stream_log) && run.stream_log.length
            ? run.stream_log
            : (run.tool_events || []).map(ev => ({...ev, kind: "tool"}));
        const wsRef = run.workspace_path || run.workspace || "";

        // If switching to a completely different run_id, clear scrollback cleanly once.
        if (scrollEl.dataset.piBoundRun !== run.run_id) {
            scrollEl.dataset.piBoundRun = run.run_id;
            scrollEl.dataset.piStick = "1";
            scrollEl.innerHTML = "";
        }

        const stickToBottom = scrollEl.dataset.piStick !== "0";
        let changed = false;

        // Clear initial waiting placeholder once real entries arrive.
        const waitEl = scrollEl.querySelector(":scope > .pi-term-waiting");
        if (entries.length > 0 && waitEl) {
            waitEl.remove();
            changed = true;
        }

        // Remove trailing cursor/error nodes temporarily so new entries append before them cleanly.
        let cursorEl = scrollEl.querySelector(":scope > .pi-term-cursor-line");
        let errEl = scrollEl.querySelector(":scope > .pi-term-error");

        for (let idx = 0; idx < entries.length; idx++) {
            const item = entries[idx];
            const entryKey = String(item.id || `idx-${idx}`);
            const sig = entrySignature(item, store);
            let slot = scrollEl.querySelector(`:scope > .pi-term-slot[data-entry-id="${CSS.escape(entryKey)}"]`);
            if (!slot) {
                const html = buildEntryHtml(item, wsRef, store);
                if (!html) continue;
                slot = document.createElement("div");
                slot.className = "pi-term-slot";
                slot.dataset.entryId = entryKey;
                slot.dataset.entrySig = sig;
                slot.innerHTML = html;
                if (errEl) scrollEl.insertBefore(slot, errEl);
                else if (cursorEl) scrollEl.insertBefore(slot, cursorEl);
                else scrollEl.appendChild(slot);
                changed = true;
            } else if (slot.dataset.entrySig !== sig) {
                // Preserve inner scroll of thinking/output pre if user scrolled it.
                const prevInner = slot.querySelector(".pi-term-think-text, .pi-term-out");
                const innerWasBottom = !prevInner || (prevInner.scrollHeight - prevInner.scrollTop - prevInner.clientHeight) < 20;
                const innerSavedTop = prevInner ? prevInner.scrollTop : 0;

                const html = buildEntryHtml(item, wsRef, store);
                slot.dataset.entrySig = sig;
                slot.innerHTML = html;

                const nextInner = slot.querySelector(".pi-term-think-text, .pi-term-out");
                if (nextInner) {
                    nextInner.scrollTop = innerWasBottom ? nextInner.scrollHeight : innerSavedTop;
                }
                changed = true;
            }
        }

        if (!entries.length) {
            const waitMsg = isRunning
                ? (run.current_tool === "thinking" ? "Thinking…" : "Starting Pi agent…")
                : (run.assistant_text || "Completed.");
            if (!waitEl) {
                const div = document.createElement("div");
                div.className = "pi-term-waiting";
                div.textContent = waitMsg;
                scrollEl.appendChild(div);
                changed = true;
            } else if (waitEl.textContent !== waitMsg) {
                waitEl.textContent = waitMsg;
                changed = true;
            }
        }

        if (run.error) {
            if (!errEl) {
                errEl = document.createElement("div");
                errEl.className = "pi-term-error";
                if (cursorEl) scrollEl.insertBefore(errEl, cursorEl);
                else scrollEl.appendChild(errEl);
                changed = true;
            }
            if (errEl.textContent !== run.error) {
                errEl.textContent = run.error;
                changed = true;
            }
        } else if (errEl) {
            errEl.remove();
            changed = true;
        }

        if (isRunning) {
            if (!cursorEl) {
                cursorEl = document.createElement("div");
                cursorEl.className = "pi-term-cursor-line";
                cursorEl.innerHTML = `<span class="pi-term-cursor">▋</span>`;
                scrollEl.appendChild(cursorEl);
                changed = true;
            }
        } else if (cursorEl) {
            cursorEl.remove();
            changed = true;
        }

        if (changed && stickToBottom) {
            scrollEl.dataset.piAutoScrolling = "1";
            scrollEl.scrollTop = scrollEl.scrollHeight;
            requestAnimationFrame(() => { scrollEl.dataset.piAutoScrolling = "0"; });
        }

        const distFromBottom = scrollEl.scrollHeight - scrollEl.scrollTop - scrollEl.clientHeight;
        jumpBtn.hidden = !isRunning || stickToBottom || distFromBottom <= 24;
    }

    function extractRunIdFromCard(card) {
        if (card.dataset.piRunId) return card.dataset.piRunId;
        try {
            const data = window.Alpine?.$data?.(card);
            const resp = data?.tool ? toolResponse(data.tool) : null;
            if (typeof resp?.content?.run_id === "string" && resp.content.run_id) {
                return resp.content.run_id;
            }
        } catch (_) {
            // Fall through to text fallback.
        }
        const respEl = card.querySelector(".response-row");
        if (!respEl) return "";
        const text = respEl.textContent || "";
        const match = text.match(/run_id[\s:="']*([a-f0-9]{8,16})/i);
        return match ? match[1] : "";
    }

    function isPiCoderRunCard(card) {
        const nameEl = card.querySelector(":scope > .header .name");
        if (!nameEl) return false;
        const label = (nameEl.textContent || "").replace(/\s+/g, " ").trim().toLowerCase();
        return label === "pi: coder run" || label === "pi_coder_run";
    }

    let _syncingTerminals = false;
    let _syncRaf = 0;

    function syncInlineProcessTerminals(store) {
        if (_syncingTerminals) return;
        const ui = window.Alpine?.store?.("ui");
        if (ui?.isMobile && ui?.showSidebar) return;
        const root = document.getElementById("messages");
        if (!root || !store) return;

        _syncingTerminals = true;
        try {
            const cards = root.querySelectorAll(".tool-call-card");
            for (const card of cards) {
                if (!isPiCoderRunCard(card)) continue;
                const body = card.querySelector(":scope > .body");
                if (!body) continue;

                let term = body.querySelector(":scope > .pi-inline-term");
                if (!term) {
                    term = document.createElement("div");
                    term.className = "pi-inline-term";
                    term.addEventListener("click", event => {
                        const btn = event.target.closest("[data-pi-action]");
                        if (!btn) return;
                        event.stopPropagation();
                        const action = btn.dataset.piAction;
                        const runId = btn.dataset.runId;
                        if (action === "stop" && runId) store.cancel(runId);
                        if (action === "drawer" && runId) store.openRun(runId);
                        if (action === "file" && btn.dataset.ws && btn.dataset.path) {
                            store.openFilePreview(btn.dataset.ws, btn.dataset.path);
                        }
                        if (action === "lightbox") {
                            const spec = btn.dataset.imgKind === "capture"
                                ? {kind: "capture", capture: btn.dataset.imgCapture, label: btn.dataset.imgLabel}
                                : {kind: "workspace", workspace: btn.dataset.imgWs, path: btn.dataset.imgPath, label: btn.dataset.imgLabel};
                            store.openLightbox(spec);
                        }
                    });
                    body.prepend(term);
                }

                const isPending = card.classList.contains("tool-pending");
                if (isPending) {
                    const liveRun = store.activeDetail || store.activeRun;
                    if (liveRun?.run_id) card.dataset.piRunId = liveRun.run_id;
                    renderInlineTerminal(term, liveRun, store);
                    if (!liveRun && !store._refreshInFlight) {
                        store.refresh(false);
                    }
                } else {
                    const runId = extractRunIdFromCard(card);
                    if (runId) {
                        card.dataset.piRunId = runId;
                        const cached = store.runCache[runId];
                        if (cached) {
                            renderInlineTerminal(term, cached, store);
                        } else {
                            const loadSig = "loading:" + runId;
                            if (term.dataset.piSig !== loadSig) {
                                term.dataset.piSig = loadSig;
                                term.innerHTML = `<div class="pi-term-head"><div class="pi-term-title"><span class="pi-term-dot"></span><strong>pi</strong><span class="pi-term-sub">loading transcript…</span></div></div>`;
                            }
                            store.fetchRunCached(runId);
                        }
                    }
                }
            }
        } finally {
            _syncingTerminals = false;
        }
    }

    function scheduleTerminalSync(store) {
        if (_syncRaf || _syncingTerminals) return;
        _syncRaf = requestAnimationFrame(() => {
            _syncRaf = 0;
            const activeStore = store || window.Alpine?.store?.("piCoder");
            if (activeStore) syncInlineProcessTerminals(activeStore);
        });
    }

    function watchProcessCards() {
        const attach = () => {
            const messagesEl = document.getElementById("messages");
            if (!messagesEl) return false;
            const observer = new MutationObserver(mutations => {
                if (_syncingTerminals) return;
                const hasExternalChange = mutations.some(mutation => {
                    const node = mutation.target;
                    if (node instanceof Element && node.closest(".pi-inline-term")) return false;
                    if (mutation.type === "childList" && mutation.addedNodes.length > 0 && mutation.removedNodes.length === 0) {
                        const onlyOwnTerm = Array.from(mutation.addedNodes).every(
                            added => added instanceof Element && added.classList.contains("pi-inline-term")
                        );
                        if (onlyOwnTerm) return false;
                    }
                    return true;
                });
                if (!hasExternalChange) return;
                scheduleTerminalSync();
            });
            observer.observe(messagesEl, { childList: true, subtree: true });
            return true;
        };
        if (attach()) return;
        const bodyObs = new MutationObserver(() => {
            if (attach()) bodyObs.disconnect();
        });
        bodyObs.observe(document.body, { childList: true, subtree: true });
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
            activeDetail: null,
            recent: [],
            sessions: [],
            workspaces: [],
            selectedId: "",
            selected: null,
            runCache: {},
            _fetchingRuns: {},
            imageUrls: {},
            _loadingImages: {},
            lightbox: null,
            expandedSteps: {},
            filePreview: null,
            filesWorkspace: "",
            filesFilter: "",
            filesList: [],
            filesError: "",
            bindWorkspaceInput: "",
            _lastChatId: "",
            _watchTimer: null,
            _refreshInFlight: false,

            init() {
                // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
                mountSidebarButton();
                watchProcessCards();

                let wasMobileSidebarOpen = false;
                const scheduleNext = () => {
                    clearTimeout(this._watchTimer);
                    const ui = Alpine.store("ui");
                    const isMobile = Boolean(ui?.isMobile);
                    const sidebarCoversChat = isMobile && Boolean(ui?.showSidebar) && !this.open;
                    const delay = document.hidden
                        ? 3000
                        : sidebarCoversChat
                            ? 2500
                            : (this.active.length > 0 || this.open)
                                ? (isMobile ? 1200 : 800)
                                : 1500;
                    this._watchTimer = setTimeout(tick, delay);
                };

                const tick = async () => {
                    if (!document.hidden) {
                        const streamStore = Alpine.store("stream");
                        const chatStore = Alpine.store("chat");
                        const ui = Alpine.store("ui");
                        const currentChat = String(chatStore?.selectedChat || "");
                        const chatChanged = currentChat !== this._lastChatId;
                        if (chatChanged) this._lastChatId = currentChat;

                        const mobileSidebarOpen = Boolean(ui?.isMobile && ui?.showSidebar);
                        const sidebarJustClosed = wasMobileSidebarOpen && !mobileSidebarOpen;
                        wasMobileSidebarOpen = mobileSidebarOpen;

                        const generating = Boolean(streamStore?.isStreaming?.());
                        if (chatChanged || sidebarJustClosed || this.open || this.active.length > 0 || generating) {
                            await this.refresh(false);
                        }
                    }
                    scheduleNext();
                };

                document.addEventListener("visibilitychange", () => {
                    if (!document.hidden && (this.open || this.active.length > 0)) {
                        clearTimeout(this._watchTimer);
                        tick();
                    }
                });

                if (typeof Alpine.effect === "function") {
                    let prevMobileOpen = false;
                    Alpine.effect(() => {
                        const ui = Alpine.store("ui");
                        const mobileOpen = Boolean(ui?.isMobile && ui?.showSidebar);
                        if (prevMobileOpen && !mobileOpen) {
                            queueMicrotask(() => {
                                if (this.active.length > 0) this.refresh(false);
                                else scheduleTerminalSync(this);
                            });
                        }
                        prevMobileOpen = mobileOpen;
                    });
                }

                this.refresh(false).finally(scheduleNext);
            },

            get activeRun() {
                return this.active.length ? this.active[0] : null;
            },

            allRuns() {
                return [...this.active, ...this.recent];
            },

            // Exposed rich renderers for drawer templates
            renderMarkdown(source) {
                return renderMarkdownHtml(source);
            },

            renderCode(code, path, maxLines = 0) {
                return renderCodeBlockHtml(code, path, maxLines);
            },

            renderAnsi(text) {
                return renderAnsiHtml(text);
            },

            renderDiff(diffText, path = "") {
                return renderDiffHtml(diffText, path);
            },

            renderEditPatch(patch, path = "") {
                if (!patch) return "";
                let out = "";
                if (patch.old) out += renderDiffHtml("- " + String(patch.old).replace(/\n/g, "\n- "), path);
                if (patch.new) out += renderDiffHtml("+ " + String(patch.new).replace(/\n/g, "\n+ "), path);
                return out;
            },

            renderGitDiff(diffText) {
                return renderGitDiffHtml(diffText);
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
                return step.status === "running" || Boolean(step.patch) || (step.images || []).length > 0;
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

            async openFilePreview(workspace, path) {
                this.open = true;
                this.tab = "files";
                syncSidebarButton(this);
                await this.refresh(false);
                if (workspace) {
                    this.filesWorkspace = workspace;
                    await this.loadFiles(workspace);
                    await this.viewFile(workspace, path);
                }
            },

            async openSessions() {
                this.open = true;
                this.tab = "sessions";
                syncSidebarButton(this);
                await this.refresh(false);
            },

            async fetchRunCached(runId) {
                if (!runId || this._fetchingRuns[runId]) return;
                this._fetchingRuns[runId] = true;
                try {
                    const detail = await simpleApiFetch(endpoint("run", {id: runId}));
                    this.runCache = {...this.runCache, [runId]: detail};
                    scheduleTerminalSync(this);
                } catch (_) {
                    // Ignore missing historical runs.
                } finally {
                    delete this._fetchingRuns[runId];
                }
            },

            async selectRun(runId) {
                if (!runId) return;
                this.selectedId = runId;
                this.filePreview = null;
                try {
                    const detail = await simpleApiFetch(endpoint("run", {id: runId}));
                    this.selected = detail;
                    this.runCache = {...this.runCache, [runId]: detail};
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

            filteredFiles() {
                const query = (this.filesFilter || "").trim().toLowerCase();
                if (!query) return this.filesList;
                return this.filesList.filter(entry => String(entry.path || "").toLowerCase().includes(query));
            },

            imageUrl(img) {
                if (!img) return "";
                const key = imageKey(img);
                if (!key) return "";
                if (this.imageUrls[key]) return this.imageUrls[key];
                this.loadImage(img);
                return "";
            },

            async loadImage(img) {
                const key = imageKey(img);
                if (!key || this.imageUrls[key] || this._loadingImages[key]) return;
                this._loadingImages[key] = true;
                try {
                    const params = img.kind === "capture"
                        ? {capture: img.capture}
                        : {workspace: img.workspace || this.filesWorkspace || "", path: img.path || ""};
                    const response = await fetch(endpoint("image", params), {
                        headers: { "X-OpenLumara": "1" },
                    });
                    if (!response.ok) return;
                    const blob = await response.blob();
                    this.imageUrls = {...this.imageUrls, [key]: URL.createObjectURL(blob)};
                    scheduleTerminalSync(this);
                } catch (_) {
                    // Ignore transient image fetch failures.
                } finally {
                    delete this._loadingImages[key];
                }
            },

            async openLightbox(img) {
                if (!img) return;
                this.lightbox = img;
                await this.loadImage(img);
            },

            closeLightbox() {
                this.lightbox = null;
            },

            async downloadImage(img) {
                if (!img) return;
                try {
                    const params = img.kind === "capture"
                        ? {capture: img.capture}
                        : {workspace: img.workspace || this.filesWorkspace || "", path: img.path || ""};
                    const response = await fetch(endpoint("image", params), {
                        headers: { "X-OpenLumara": "1" },
                    });
                    if (!response.ok) throw Error("Image download failed.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = img.label || (img.path || img.capture || "screenshot.png").split("/").pop();
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async viewFile(workspace, path) {
                try {
                    const data = await simpleApiFetch(endpoint("file", {workspace, path}));
                    this.filePreview = data;
                    if (data?.is_image) {
                        this.loadImage({kind: "workspace", workspace: data.workspace || workspace, path: data.path, label: (data.path || "").split("/").pop()});
                    }
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async copyPreview() {
                if (!this.filePreview) return;
                try {
                    await navigator.clipboard.writeText(this.filePreview.content || "");
                    Alpine.store("ui").toast(`Copied ${this.filePreview.path}`);
                } catch (_) {
                    Alpine.store("ui").toast("Clipboard access unavailable.");
                }
            },

            async downloadPreview() {
                if (!this.filePreview) return;
                try {
                    const response = await fetch(endpoint("download", {
                        workspace: this.filePreview.workspace || this.filesWorkspace || "",
                        path: this.filePreview.path || "",
                    }), { headers: { "X-OpenLumara": "1" } });
                    if (!response.ok) throw Error("Download failed.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = (this.filePreview.path || "file").split("/").pop();
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async downloadWorkspaceZip(workspace) {
                if (!workspace) return;
                try {
                    const response = await fetch(endpoint("download_zip", {workspace}), {
                        headers: { "X-OpenLumara": "1" },
                    });
                    if (!response.ok) throw Error("ZIP download failed.");
                    const blob = await response.blob();
                    const match = this.workspaces.find(ws => ws.path === workspace || ws.name === workspace);
                    const safeName = (match?.name || "workspace").replace(/[^A-Za-z0-9._-]+/g, "_");
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = `${safeName}.zip`;
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async bindWorkspace(workspace) {
                const target = String(workspace || "").trim();
                if (!target) {
                    Alpine.store("ui").toast("Enter a workspace name or allowed path.");
                    return;
                }
                try {
                    const res = await simpleApiPost(prefix + "bind", {workspace: target});
                    this.binding = res.binding;
                    this.bindWorkspaceInput = "";
                    syncSidebarButton(this);
                    await this.refresh(false);
                    Alpine.store("ui").toast(`Bound workspace "${res.binding.workspace}" to this chat.`);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async deleteSession(sessionId) {
                try {
                    await simpleApiPost(prefix + "delete_session", {session_id: sessionId});
                    if (this.binding?.session_id === sessionId) this.binding = null;
                    await this.refresh(false);
                    Alpine.store("ui").toast("Deleted Pi session.");
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async clearSessions() {
                if (!window.confirm("Delete all saved Pi sessions?")) return;
                try {
                    const res = await simpleApiPost(prefix + "delete_session", {clear_all: true});
                    await this.refresh(false);
                    Alpine.store("ui").toast(`Deleted ${res.deleted_count || 0} Pi session(s).`);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async deleteRun(runId) {
                if (!runId) return;
                try {
                    await simpleApiPost(prefix + "delete_run", {id: runId});
                    if (this.selectedId === runId) {
                        this.selectedId = "";
                        this.selected = null;
                    }
                    const nextCache = {...this.runCache};
                    delete nextCache[runId];
                    this.runCache = nextCache;
                    await this.refresh(true);
                    Alpine.store("ui").toast("Deleted Pi run.");
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async clearRuns() {
                if (!window.confirm("Clear all finished Pi run history?")) return;
                try {
                    const res = await simpleApiPost(prefix + "delete_run", {clear_all: true});
                    if (this.selected?.status !== "running") {
                        this.selectedId = "";
                        this.selected = null;
                    }
                    await this.refresh(true);
                    Alpine.store("ui").toast(`Cleared ${res.deleted_count || 0} Pi run(s).`);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            canDeleteSelectedWorkspace() {
                if (!this.filesWorkspace) return false;
                const match = this.workspaces.find(
                    ws => ws.path === this.filesWorkspace || ws.name === this.filesWorkspace
                );
                return Boolean(match && match.scope === "sandbox");
            },

            async deleteWorkspace(workspace) {
                const match = this.workspaces.find(ws => ws.path === workspace || ws.name === workspace);
                const label = match?.name || workspace;
                if (!window.confirm(`Delete sandbox workspace "${label}" and all its files + Pi sessions?`)) return;
                try {
                    await simpleApiPost(prefix + "delete_workspace", {workspace});
                    this.filePreview = null;
                    this.filesList = [];
                    this.filesWorkspace = "";
                    await this.refresh(true);
                    if (this.workspaces.length > 0) {
                        this.filesWorkspace = this.workspaces[0].path;
                        await this.loadFiles(this.filesWorkspace);
                    }
                    Alpine.store("ui").toast(`Deleted workspace "${label}".`);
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
                    const currentChat = String(Alpine.store("chat")?.selectedChat || "");
                    const targetRun = this.active.find(item => item.run_id === runId) || this.selected;
                    await simpleApiPost(prefix + "cancel", {id: runId, chat_id: currentChat});
                    if (
                        typeof stopActiveStream === "function" &&
                        currentChat &&
                        (!targetRun?.chat_id || targetRun.chat_id === currentChat) &&
                        Alpine.store("stream")?.isStreamingChat?.(currentChat)
                    ) {
                        stopActiveStream();
                    }
                    Alpine.store("ui").toast("Stopped Pi Coder run.");
                    await this.refresh(true);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async cancelActiveForChat(chatId) {
                const targetChat = String(chatId || Alpine.store("chat")?.selectedChat || "");
                if (!targetChat) return;
                const hasRunning = this.active.some(item => !item.chat_id || item.chat_id === targetChat);
                if (!hasRunning) return;
                try {
                    await simpleApiPost(prefix + "cancel", {chat_id: targetChat});
                    await this.refresh(true);
                } catch (_) {
                    // Best-effort parallel cancel alongside WS stop.
                }
            },

            async refresh(forceDetail) {
                if (this._refreshInFlight && !forceDetail) return;
                this._refreshInFlight = true;
                try {
                    const ui = Alpine.store("ui");
                    const sidebarCoversChat = Boolean(ui?.isMobile && ui?.showSidebar) && !this.open;
                    const wantDetail = Boolean(forceDetail || this.open || (!sidebarCoversChat && this.active.length > 0));
                    const prevActiveId = this.activeRun?.run_id || "";
                    const snap = await simpleApiFetch(endpoint("status", wantDetail ? {} : {detail: "0"}));
                    this.piAvailable = snap.pi_available;
                    this.piError = snap.pi_error || "";
                    this.binding = snap.binding || null;
                    this.active = snap.active || [];
                    this.recent = snap.recent || [];
                    this.sessions = snap.sessions || [];
                    this.workspaces = snap.workspaces || [];
                    syncSidebarButton(this);

                    const currentActiveId = this.activeRun?.run_id || "";
                    if (snap.active_detail && snap.active_detail.run_id) {
                        this.activeDetail = snap.active_detail;
                        this.runCache = {...this.runCache, [snap.active_detail.run_id]: snap.active_detail};
                    } else if (currentActiveId && (this.open || !sidebarCoversChat)) {
                        const detail = await simpleApiFetch(endpoint("run", {id: currentActiveId}));
                        this.activeDetail = detail;
                        this.runCache = {...this.runCache, [currentActiveId]: detail};
                    } else if (!currentActiveId) {
                        this.activeDetail = null;
                        if (prevActiveId) {
                            await this.fetchRunCached(prevActiveId);
                        }
                    }

                    if (this.active.length > 0 && (!this.selectedId || this.selected?.status !== "running")) {
                        this.selectedId = this.active[0].run_id;
                    } else if (!this.selectedId && this.recent.length > 0) {
                        this.selectedId = this.recent[0].run_id;
                    }

                    if (this.open && this.tab === "live" && this.selectedId) {
                        if (this.activeDetail && this.activeDetail.run_id === this.selectedId) {
                            this.selected = this.activeDetail;
                        } else if (forceDetail || this.selected?.status === "running" || this.selected?.run_id !== this.selectedId) {
                            const detail = await simpleApiFetch(endpoint("run", {id: this.selectedId}));
                            this.selected = detail;
                            this.runCache = {...this.runCache, [this.selectedId]: detail};
                        }
                    }
                    if (this.open && this.tab === "files" && !this.filesWorkspace && this.workspaces.length > 0) {
                        this.filesWorkspace = this.binding?.workspace_path || this.workspaces[0].path;
                        this.loadFiles(this.filesWorkspace);
                    }

                    if (!sidebarCoversChat) {
                        scheduleTerminalSync(this);
                    }
                } catch (_) {
                    // Ignore transient polling failures.
                } finally {
                    this._refreshInFlight = false;
                }
            },
        });
    });

    // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:26 +08:00 harness:Antigravity
    document.addEventListener("click", event => {
        if (!event.target || !event.target.closest("#stop")) return;
        const store = window.Alpine?.store?.("piCoder");
        const chatId = String(window.Alpine?.store?.("chat")?.selectedChat || "");
        if (store && chatId) store.cancelActiveForChat(chatId);
    }, true);

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => {
            mountSidebarButton();
            watchProcessCards();
        }, { once: true });
    } else {
        mountSidebarButton();
        watchProcessCards();
    }
})();
