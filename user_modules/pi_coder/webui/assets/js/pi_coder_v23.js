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
    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
    const readBase64 = file => new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result).split(",", 2)[1] || "");
        reader.onerror = () => reject(Error(`Could not read ${file.name}.`));
        reader.readAsDataURL(file);
    });
    const plural = (count, noun) => `${count} ${noun}${count === 1 ? "" : "s"}`;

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

    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 19:10 +08:00 harness:Claude
    // A bundled/minified line of 60k chars full of highlight spans takes the browser ~0.7s to lay
    // out (and again on every later relayout); the same text cut into short pieces takes ~15ms.
    const CODE_PIECE_CHARS = 200;
    const MINIFIED_LINE_CHARS = 1000;

    // Splits highlighted HTML into visual lines of at most maxChars visible chars, closing and
    // reopening spans across each break. `continued` marks the later pieces of a cut line.
    function splitHighlightedLines(html, maxChars = Infinity) {
        const lines = [];
        const openTags = [];
        let current = "";
        let visible = 0;
        let continued = false;
        const push = nextContinued => {
            lines.push({html: current + "</span>".repeat(openTags.length), continued});
            current = openTags.join("");
            visible = 0;
            continued = nextContinued;
        };
        for (const [token] of html.matchAll(/<span\b[^>]*>|<\/span>|\n|&#?\w+;|[^<&\n]+|[\s\S]/g)) {
            if (token === "\n") {
                push(false);
            } else if (token === "</span>") {
                openTags.pop();
                current += token;
            } else if (token.startsWith("<span")) {
                openTags.push(token);
                current += token;
            } else if (token.length > 1 && token.startsWith("&")) {
                if (visible >= maxChars) push(true);
                current += token;
                visible++;
            } else {
                let rest = token;
                while (visible + rest.length > maxChars) {
                    const room = maxChars - visible;
                    current += rest.slice(0, room);
                    rest = rest.slice(room);
                    push(true);
                }
                current += rest;
                visible += rest.length;
            }
        }
        push(false);
        return lines;
    }

    // gutter and code are two plain <pre>s: one row element per line made big files slow to lay out
    function renderCodeBlockHtml(code, path, maxLines = 0) {
        const rawLines = String(code ?? "").split("\n");
        const truncatedCount = maxLines > 0 && rawLines.length > maxLines ? rawLines.length - maxLines : 0;
        const shownLines = truncatedCount > 0 ? rawLines.slice(0, maxLines) : rawLines;
        const source = shownLines.join("\n");
        // colouring a bundle costs more than it helps reading it
        const minified = shownLines.some(line => line.length > MINIFIED_LINE_CHARS);
        const lines = splitHighlightedLines(minified ? esc(source) : highlightHtml(source, path), CODE_PIECE_CHARS);
        let lineNumber = 0;
        const gutter = lines.map(line => line.continued ? "↪" : ++lineNumber).join("\n");
        const more = truncatedCount > 0 ? `<div class="pi-code-more">… (+${truncatedCount} more lines)</div>` : "";
        return `<div class="pi-code-lines"><pre class="pi-ln" aria-hidden="true">${gutter}</pre>` +
            `<pre class="pi-code-cell">${lines.map(line => line.html).join("\n")}</pre></div>${more}`;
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
                const body = allowHighlight && code.length <= MINIFIED_LINE_CHARS ? highlightHtml(code, lang) : esc(code);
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
            const body = allowHighlight && content.length <= MINIFIED_LINE_CHARS
                && !line.startsWith("@@") && !line.startsWith("+++") && !line.startsWith("---")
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

    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:40 +08:00 harness:Claude
    // the Pi page lives at #pi or #pi/<project>, mounted inside #main-wrapper like Monitoring
    const PAGE_ROUTE = "#pi";
    // project names never start with ~
    const EXTENSIONS_ROUTE = PAGE_ROUTE + "/~extensions";
    const isPageRoute = () => location.hash === PAGE_ROUTE || location.hash.startsWith(PAGE_ROUTE + "/");
    const routeProject = () => location.hash.startsWith(PAGE_ROUTE + "/")
        ? decodeURIComponent(location.hash.slice(PAGE_ROUTE.length + 1))
        : "";
    const trimSlash = path => String(path).replace(/[\\/]+$/, "");
    const samePath = (a, b) => Boolean(a) && Boolean(b) && trimSlash(a) === trimSlash(b);

    const FILE_KINDS = {
        code: /\.(m?[jt]sx?|cjs|py|rs|go|c|h|cc|cpp|hpp|java|kt|rb|php|sh|bash|ps1|css|scss|less|html?|vue|svelte|sql)$/i,
        image: /\.(png|jpe?g|gif|webp|svg|ico|bmp)$/i,
        doc: /\.(md|txt|rst|pdf|docx?)$/i,
        config: /(\.(json|ya?ml|toml|ini|cfg|conf|lock|env)|^dockerfile|^makefile)$/i,
    };

    function fileKind(name) {
        return Object.keys(FILE_KINDS).find(kind => FILE_KINDS[kind].test(name)) || "";
    }

    // folder tree from the flat listing; rebuilt only when a new listing arrives
    let treeCache = { files: null, dirs: null, skipped: null, root: null };

    function buildFileTree(files, dirs, skipped) {
        if (treeCache.files === files && treeCache.dirs === dirs && treeCache.skipped === skipped) return treeCache.root;
        const makeDir = (name, path) => ({ name, path, children: new Map(), files: [], count: 0, size: 0, skipped: false });
        const root = makeDir("", "");
        const ensureDir = dirPath => {
            let node = root;
            for (const part of String(dirPath || "").split("/").filter(Boolean)) {
                if (!node.children.has(part)) node.children.set(part, makeDir(part, node.path ? node.path + "/" + part : part));
                node = node.children.get(part);
            }
            return node;
        };
        for (const dirPath of dirs || []) ensureDir(dirPath);
        for (const dirPath of skipped || []) ensureDir(dirPath).skipped = true;
        for (const entry of files || []) {
            const cut = entry.path.lastIndexOf("/");
            const size = Number(entry.size || 0);
            const parent = ensureDir(cut === -1 ? "" : entry.path.slice(0, cut));
            parent.files.push({ name: entry.path.slice(cut + 1), path: entry.path, size });
            let node = root;
            node.count++;
            node.size += size;
            for (const part of entry.path.split("/").slice(0, -1)) {
                node = node.children.get(part);
                node.count++;
                node.size += size;
            }
        }
        const byName = (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: "base" });
        const finish = node => {
            node.dirs = [...node.children.values()].sort((a, b) => (a.skipped - b.skipped) || byName(a, b));
            node.files.sort(byName);
            node.dirs.forEach(finish);
        };
        finish(root);
        treeCache = { files, dirs, skipped, root };
        return root;
    }

    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 09:10 +08:00 harness:Claude
    // model / thinking / shell choices for direct runs survive reloads
    const RUN_PREFS_KEY = "piCoder.runPrefs";
    function loadRunPrefs() {
        try {
            const saved = JSON.parse(localStorage.getItem(RUN_PREFS_KEY) || "{}");
            const prefs = {};
            if (typeof saved.model === "string") prefs.model = saved.model;
            if (typeof saved.thinking === "string") prefs.thinking = saved.thinking;
            if (typeof saved.shell === "boolean") prefs.shell = saved.shell;
            return prefs;
        } catch (_) {
            return {};
        }
    }

    function timeAgo(seconds) {
        const stamp = Number(seconds || 0);
        if (!stamp) return "";
        const diff = Math.max(0, Date.now() / 1000 - stamp);
        if (diff < 60) return "just now";
        if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
        if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
        if (diff < 86400 * 30) return `${Math.floor(diff / 86400)}d ago`;
        return new Date(stamp * 1000).toLocaleDateString();
    }

    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 10:30 +08:00 harness:Claude
    // polls hand back fresh objects every time; these keep unchanged data from re-rendering
    const RENDER_CACHE_LIMIT = 200;
    const RENDER_CACHE_MAX_KEY = 200000;
    const RUN_CACHE_LIMIT = 40;
    const renderCache = new Map();

    // highlighting dominates a poll's cost, and most blocks repeat between polls
    function cachedRender(kind, render, ...args) {
        const key = kind + "\u0000" + args.map(arg => String(arg ?? "")).join("\u0000");
        if (key.length > RENDER_CACHE_MAX_KEY) return render(...args);
        let html = renderCache.get(key);
        if (html === undefined) {
            html = render(...args);
            if (renderCache.size >= RENDER_CACHE_LIMIT) renderCache.delete(renderCache.keys().next().value);
        } else {
            renderCache.delete(key);
        }
        renderCache.set(key, html);
        return html;
    }

    const lastAssigned = new Map();
    function assignIfChanged(store, key, value) {
        const json = JSON.stringify(value ?? null);
        const seen = lastAssigned.get(key);
        if (seen && seen.json === json && Alpine.raw(store[key]) === seen.value) return;
        lastAssigned.set(key, {json, value});
        store[key] = value;
    }

    // an unchanged step keeps its object across polls, so x-for leaves its bindings idle
    const stepMemory = new Map();
    function shareSteps(detail) {
        if (!detail?.run_id || !Array.isArray(detail.tool_events)) return detail;
        const previous = stepMemory.get(detail.run_id) || new Map();
        const next = new Map();
        detail.tool_events = detail.tool_events.map(step => {
            const json = JSON.stringify(step);
            const seen = previous.get(step.id);
            const kept = seen && seen.json === json ? seen.step : step;
            next.set(step.id, {json, step: kept});
            return kept;
        });
        stepMemory.delete(detail.run_id);
        stepMemory.set(detail.run_id, next);
        if (stepMemory.size > RUN_CACHE_LIMIT) stepMemory.delete(stepMemory.keys().next().value);
        return detail;
    }

    // reading every dep keeps Alpine tracking them on a cache hit
    const memoSlots = new Map();
    function memo(slot, deps, compute) {
        const hit = memoSlots.get(slot);
        if (hit && hit.deps.every((dep, index) => dep === deps[index])) return hit.value;
        const value = compute();
        memoSlots.set(slot, {deps, value});
        return value;
    }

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
        btn.classList.toggle("active", Boolean(store.pageOpen));
        btn.classList.toggle("is-running", running);
        btn.title = store.navTitle();
        if (store.pageOpen) btn.setAttribute("aria-current", "page");
        else btn.removeAttribute("aria-current");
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
                    if (store.pageOpen) store.closePage();
                    else store.openPage(store.project || store.activeWorkspacePath());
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
            renderedRuns.delete(container);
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

    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 10:30 +08:00 harness:Claude
    // terminal -> {run, images} it last showed; chat streaming syncs every frame, mostly with nothing new
    const renderedRuns = new WeakMap();

    function renderInlineTerminal(container, run, store) {
        const { headEl, scrollEl, jumpBtn } = ensureTerminalChrome(container);
        const last = renderedRuns.get(container);
        if (run && last && last.run === run && last.images === store?.imageUrls) return;
        renderedRuns.set(container, {run, images: store?.imageUrls});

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
        const slots = new Map();
        for (const child of scrollEl.children) {
            if (child.classList.contains("pi-term-slot")) slots.set(child.dataset.entryId, child);
        }

        for (let idx = 0; idx < entries.length; idx++) {
            const item = entries[idx];
            const entryKey = String(item.id || `idx-${idx}`);
            const sig = entrySignature(item, store);
            let slot = slots.get(entryKey);
            if (!slot) {
                const html = buildEntryHtml(item, wsRef, store);
                if (!html) continue;
                slot = document.createElement("div");
                slot.className = "pi-term-slot";
                slot.dataset.entryId = entryKey;
                slot.dataset.entrySig = sig;
                slot.innerHTML = html;
                slots.set(entryKey, slot);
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
        if (!root || !store || store.pageOpen) return;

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

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:45 +08:00 harness:Claude
    // the light mode colours in our styles follow this; first in line, so nothing reads the old one
    window.addEventListener("theme-changed", ({ detail }) => {
        document.documentElement.dataset.themeMode = detail.mode;
    }, true);

    document.addEventListener("alpine:init", () => {
        // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 10:30 +08:00 harness:Claude
        // x-html rewrites its element on every re-evaluation; this one only when the markup changed
        Alpine.directive("pi-html", (el, { expression }, { effect, evaluateLater }) => {
            const evaluate = evaluateLater(expression);
            effect(() => evaluate(value => {
                const html = String(value ?? "");
                if (el._piHtml === html) return;
                el._piHtml = html;
                el.innerHTML = html;
            }));
        });

        // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 19:40 +08:00 harness:Claude
        // follows new activity at the bottom while the expression is true, until the user scrolls up
        Alpine.directive("pi-follow", (el, { expression }, { effect, evaluateLater, cleanup }) => {
            const isLive = evaluateLater(expression);
            let live = false;
            let pinned = true;
            let frame = 0;
            const onScroll = () => { pinned = el.scrollHeight - el.scrollTop - el.clientHeight < 40; };
            // scroll once per frame, after the browser's own layout, instead of forcing one per poll
            const observer = new MutationObserver(() => {
                if (!live || !pinned || frame) return;
                frame = requestAnimationFrame(() => {
                    frame = 0;
                    el.scrollTop = el.scrollHeight;
                });
            });
            el.addEventListener("scroll", onScroll, { passive: true });
            observer.observe(el, { childList: true, subtree: true, characterData: true });
            effect(() => isLive(value => {
                const wasLive = live;
                live = Boolean(value);
                if (live && !wasLive) {
                    pinned = true;
                    requestAnimationFrame(() => { el.scrollTop = el.scrollHeight; });
                }
            }));
            cleanup(() => {
                cancelAnimationFrame(frame);
                observer.disconnect();
                el.removeEventListener("scroll", onScroll);
            });
        });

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
            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:40 +08:00 harness:Claude
            filesDirs: [],
            filesSkipped: [],
            filesTruncated: false,
            filesLoading: false,
            _filesLoadedAt: 0,
            treeOpen: {},
            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
            fileSelect: false,
            fileSelected: {},
            groupOpen: {},
            pageOpen: false,
            extensionsOpen: false,
            project: "",
            projectTab: "activity",
            projectFilter: "",
            projectsMenu: false,
            newProjectOpen: false,
            newProjectName: "",
            composer: { task: "", session: "latest", thinking: "auto", readOnly: false, model: "", shell: true, ...loadRunPrefs() },
            modelInfo: { models: [], active: "", model_override: "", provider_override: "", allow_bash: true },
            starting: false,
            queue: {},
            _pinnedRun: false,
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
                                : this.pageOpen ? 2500 : 1500;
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
                        if (chatChanged || sidebarJustClosed || this.open || this.pageOpen || this.active.length > 0 || generating) {
                            await this.refresh(false);
                        }
                    }
                    scheduleNext();
                };

                document.addEventListener("visibilitychange", () => {
                    if (!document.hidden && (this.open || this.pageOpen || this.active.length > 0)) {
                        clearTimeout(this._watchTimer);
                        tick();
                    }
                });

                if (typeof Alpine.effect === "function") {
                    let prevMobileOpen = false;
                    Alpine.effect(() => {
                        const ui = Alpine.store("ui");
                        const mobileOpen = Boolean(ui?.isMobile && ui?.showSidebar);
                        // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-22 10:20 +08:00 harness:Claude
                        // the drawer fills a phone screen, so it would hide the sidebar opening under it
                        if (mobileOpen && !prevMobileOpen && this.open) this.close();
                        if (prevMobileOpen && !mobileOpen) {
                            queueMicrotask(() => {
                                if (this.active.length > 0) this.refresh(false);
                                else scheduleTerminalSync(this);
                            });
                        }
                        prevMobileOpen = mobileOpen;
                    });
                }

                window.addEventListener("hashchange", () => {
                    this._syncPageRoute();
                    // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-22 10:20 +08:00 harness:Claude
                    // Monitoring's own hashchange handler may run after ours, so check once both have
                    requestAnimationFrame(() => {
                        if (this.open && document.getElementById("main-wrapper")?.classList.contains("monitor-open")) this.close();
                    });
                });
                // leaving the page through another sidebar tab or a chat, like Monitoring does
                document.addEventListener("click", event => {
                    if (!this.pageOpen) return;
                    if (event.target.closest?.(".sidebar-tab[data-tab]:not(.pi-sidebar-nav), #sidebar .chats .item")) {
                        this.closePage();
                    }
                }, true);
                this.refresh(false).finally(() => {
                    scheduleNext();
                    this._syncPageRoute();
                });
            },

            get activeRun() {
                return this.active.length ? this.active[0] : null;
            },

            allRuns() {
                return [...this.active, ...this.recent];
            },

            // Exposed rich renderers for drawer templates
            renderMarkdown(source) {
                return cachedRender("md", renderMarkdownHtml, source);
            },

            renderCode(code, path, maxLines = 0) {
                return cachedRender("code", renderCodeBlockHtml, code, path, maxLines);
            },

            renderAnsi(text) {
                return cachedRender("ansi", renderAnsiHtml, text);
            },

            renderDiff(diffText, path = "") {
                return cachedRender("diff", renderDiffHtml, diffText, path);
            },

            renderEditPatch(patch, path = "") {
                if (!patch) return "";
                let out = "";
                if (patch.old) out += this.renderDiff("- " + String(patch.old).replace(/\n/g, "\n- "), path);
                if (patch.new) out += this.renderDiff("+ " + String(patch.new).replace(/\n/g, "\n+ "), path);
                return out;
            },

            renderGitDiff(diffText) {
                return cachedRender("git", renderGitDiffHtml, diffText);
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

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 10:30 +08:00 harness:Claude
            // newest last; the oldest fall out so a long session doesn't hoard every transcript
            _cacheRun(runId, detail) {
                const next = {...this.runCache};
                delete next[runId];
                next[runId] = detail;
                const ids = Object.keys(next);
                for (const oldId of ids.slice(0, Math.max(0, ids.length - RUN_CACHE_LIMIT))) delete next[oldId];
                this.runCache = next;
            },

            async _fetchRun(runId) {
                return shareSteps(await simpleApiFetch(endpoint("run", {id: runId})));
            },

            async fetchRunCached(runId) {
                if (!runId || this._fetchingRuns[runId]) return;
                this._fetchingRuns[runId] = true;
                try {
                    this._cacheRun(runId, await this._fetchRun(runId));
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
                    const detail = await this._fetchRun(runId);
                    this.selected = detail;
                    this._cacheRun(runId, detail);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async loadFiles(workspace, reset = false) {
                if (!workspace) return;
                this.filesError = "";
                if (reset) {
                    this.filePreview = null;
                    this.filesFilter = "";
                }
                this.filesLoading = true;
                this._filesLoadedAt = Date.now();
                try {
                    const data = await simpleApiFetch(endpoint("files", {workspace}));
                    if ((data.workspace_path || workspace) !== this.filesWorkspace) this.clearFileSelection();
                    this.filesWorkspace = data.workspace_path || workspace;
                    assignIfChanged(this, "filesList", data.files || []);
                    assignIfChanged(this, "filesDirs", data.dirs || []);
                    assignIfChanged(this, "filesSkipped", data.skipped_dirs || []);
                    this.filesTruncated = Boolean(data.truncated);
                } catch (error) {
                    this.filesList = [];
                    this.filesDirs = [];
                    this.filesSkipped = [];
                    this.filesError = errMsg(error);
                } finally {
                    this.filesLoading = false;
                }
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:40 +08:00 harness:Claude
            // ---- folder tree
            _treeKey(dirPath) {
                return this.filesWorkspace + "::" + dirPath;
            },

            // small projects start fully expanded, big ones collapsed
            _treeAutoOpen() {
                return buildFileTree(this.filesList, this.filesDirs, this.filesSkipped).count <= 40;
            },

            isDirOpen(dirPath) {
                const key = this._treeKey(dirPath);
                return key in this.treeOpen ? this.treeOpen[key] : this._treeAutoOpen();
            },

            toggleDir(dirPath) {
                this.treeOpen = {...this.treeOpen, [this._treeKey(dirPath)]: !this.isDirOpen(dirPath)};
            },

            setAllDirs(open) {
                const next = {...this.treeOpen};
                for (const dirPath of this.filesDirs) next[this._treeKey(dirPath)] = open;
                this.treeOpen = next;
            },

            treeRows() {
                return memo("treeRows",
                    [this.filesList, this.filesDirs, this.filesSkipped, this.filesFilter, this.treeOpen, this.filesWorkspace],
                    () => this._buildTreeRows());
            },

            _buildTreeRows() {
                const root = buildFileTree(this.filesList, this.filesDirs, this.filesSkipped);
                const query = (this.filesFilter || "").trim().toLowerCase();
                const matchByDir = new Map();
                const hasMatch = node => {
                    if (!matchByDir.has(node)) {
                        matchByDir.set(node, node.files.some(file => file.path.toLowerCase().includes(query)) || node.dirs.some(hasMatch));
                    }
                    return matchByDir.get(node);
                };
                const rows = [];
                const walk = (node, depth) => {
                    for (const dir of node.dirs) {
                        if (query && !hasMatch(dir) && !dir.path.toLowerCase().includes(query)) continue;
                        const open = !dir.skipped && (query ? true : this.isDirOpen(dir.path));
                        rows.push({key: "d:" + dir.path, type: "dir", name: dir.name, path: dir.path, depth, open,
                                   skipped: dir.skipped, count: dir.count, size: dir.size});
                        if (open) walk(dir, depth + 1);
                    }
                    for (const file of node.files) {
                        if (query && !file.path.toLowerCase().includes(query)) continue;
                        rows.push({key: "f:" + file.path, type: "file", name: file.name, path: file.path, depth,
                                   size: file.size, kind: fileKind(file.name)});
                    }
                };
                walk(root, 0);
                return rows;
            },

            treeSummary() {
                const root = buildFileTree(this.filesList, this.filesDirs, this.filesSkipped);
                const folders = this.filesDirs.length;
                return `${root.count} file${root.count === 1 ? "" : "s"} · ${folders} folder${folders === 1 ? "" : "s"} · ${this.formatBytes(root.size)}`;
            },

            pathParts(path) {
                return String(path || "").split("/").filter(Boolean);
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 19:10 +08:00 harness:Claude
            previewShownIn(place) {
                const tab = this.pageOpen ? this.projectTab : this.tab;
                return place === "files" ? tab === "files" : tab === (this.pageOpen ? "activity" : "live");
            },

            canPreviewHtml() {
                const file = this.filePreview;
                return Boolean(file && !file.is_image && /\.html?$/i.test(file.path || "") && Alpine.store("htmlPreview"));
            },

            async previewHtmlFile() {
                const file = this.filePreview;
                if (!this.canPreviewHtml()) return;
                try {
                    const response = await fetch(endpoint("download", {
                        workspace: file.workspace || this.filesWorkspace || "",
                        path: file.path || "",
                    }), { headers: { "X-OpenLumara": "1" } });
                    if (!response.ok) throw Error("Could not load the page.");
                    Alpine.store("htmlPreview").show(await response.text());
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            async copyText(text, message = "Copied") {
                try {
                    await navigator.clipboard.writeText(String(text || ""));
                    Alpine.store("ui").toast(message);
                } catch (_) {
                    Alpine.store("ui").toast("Clipboard access unavailable.");
                }
            },

            ago(seconds) {
                return timeAgo(seconds);
            },

            // ---- drawer sessions, grouped by project folder
            sessionGroups() {
                const groups = new Map();
                for (const sess of this.sessions) {
                    const key = sess.workspace_path || sess.workspace || "default";
                    if (!groups.has(key)) groups.set(key, {key, name: sess.workspace || "default", sessions: []});
                    groups.get(key).sessions.push(sess);
                }
                return [...groups.values()];
            },

            isGroupOpen(key) {
                if (key in this.groupOpen) return this.groupOpen[key];
                const first = this.sessionGroups()[0];
                return Boolean(first && first.key === key) || samePath(key, this.binding?.workspace_path);
            },

            toggleGroup(key) {
                this.groupOpen = {...this.groupOpen, [key]: !this.isGroupOpen(key)};
            },

            activeWorkspacePath() {
                return this.selected?.workspace_path || this.binding?.workspace_path || this.filesWorkspace || "";
            },

            // ---- Pi page
            openPage(workspace = "") {
                const match = workspace && this.workspaces.find(ws => samePath(ws.path, workspace) || ws.name === workspace);
                const key = match ? this.projectRouteKey(match) : "";
                location.hash = PAGE_ROUTE + (key ? "/" + encodeURIComponent(key) : "");
            },

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 14:40 +08:00 harness:Claude
            // its own address, so the phone's back gesture returns to the project
            openExtensions() {
                this.projectsMenu = false;
                this._extensionsInHistory = this.pageOpen;
                location.hash = EXTENSIONS_ROUTE;
            },

            closeExtensions() {
                if (this._extensionsInHistory) return history.back();
                history.replaceState(null, "", PAGE_ROUTE);
                this._syncPageRoute();
            },

            closePage() {
                if (isPageRoute()) location.hash = "#";
            },

            projectRouteKey(ws) {
                return ws.scope === "allowed" ? ws.path : ws.name;
            },

            _syncPageRoute() {
                const open = isPageRoute();
                const wasOpen = this.pageOpen;
                this.pageOpen = open;
                document.getElementById("main-wrapper")?.classList.toggle("pi-page-open", open);
                syncSidebarButton(this);
                if (!open) {
                    this.projectsMenu = false;
                    if (wasOpen) scheduleTerminalSync(this);
                    return;
                }
                const ui = Alpine.store("ui");
                if (ui?.isMobile) ui.showSidebar = false;
                if (this.open) this.close();
                this.extensionsOpen = location.hash === EXTENSIONS_ROUTE;
                const wanted = this.extensionsOpen ? "" : routeProject();
                if (!wasOpen) this.loadModels();
                if (!wasOpen || this.extensionsOpen) Alpine.store("piExtensions").load();
                this.refresh(!wasOpen).then(() => this._pickProject(wanted));
            },

            _pickProject(wanted = "") {
                const list = this.workspaces;
                const target = (wanted && list.find(ws => ws.name === wanted || samePath(ws.path, wanted)))
                    || list.find(ws => samePath(ws.path, this.project))
                    || list.find(ws => samePath(ws.path, this.binding?.workspace_path))
                    || list[0];
                if (!target) {
                    this.project = "";
                    return;
                }
                if (!samePath(target.path, this.project)) this.selectProject(target.path);
                else if (!samePath(this.filesWorkspace, target.path) || !this.filesList.length) this.loadFiles(target.path);
            },

            selectProject(path) {
                const ws = this.workspaces.find(item => samePath(item.path, path));
                if (!ws) return;
                this.project = ws.path;
                this.projectsMenu = false;
                this.filesWorkspace = ws.path;
                this.filesList = [];
                this.filesDirs = [];
                this.filesSkipped = [];
                this.filesFilter = "";
                this.filePreview = null;
                this.composer.session = "latest";
                this._pinnedRun = false;
                if (isPageRoute() && !this.extensionsOpen) history.replaceState(null, "", PAGE_ROUTE + "/" + encodeURIComponent(this.projectRouteKey(ws)));
                const latest = this.projectRuns()[0];
                this.selected = null;
                this.selectedId = latest?.run_id || "";
                if (latest) this.selectRun(latest.run_id);
                this.loadFiles(ws.path);
            },

            setProjectTab(nextTab) {
                this.projectTab = nextTab;
                if (nextTab !== "files" || !this.project) return;
                if (!samePath(this.filesWorkspace, this.project)) this.loadFiles(this.project, true);
                else if (Date.now() - this._filesLoadedAt > 5000) this.loadFiles(this.project);
            },

            currentProject() {
                return memo("currentProject", [this.workspaces, this.project],
                    () => this.workspaces.find(ws => samePath(ws.path, this.project)) || null);
            },

            isCurrentProject(ws) {
                return samePath(ws.path, this.project);
            },

            filteredProjects() {
                const query = (this.projectFilter || "").trim().toLowerCase();
                if (!query) return this.workspaces;
                return this.workspaces.filter(ws => ws.name.toLowerCase().includes(query) || ws.path.toLowerCase().includes(query));
            },

            projectSubtitle(ws) {
                if (ws.running) return "Pi is working…";
                const parts = [];
                if (ws.runs) parts.push(`${ws.runs} run${ws.runs === 1 ? "" : "s"}`);
                const when = timeAgo(ws.last_activity);
                if (when) parts.push(when);
                return parts.join(" · ") || "empty";
            },

            _inProject(item) {
                const project = this.currentProject();
                if (!project || !item) return false;
                return samePath(item.workspace_path, project.path)
                    || (!item.workspace_path && item.workspace === project.name);
            },

            projectRuns() {
                return memo("projectRuns", [this.active, this.recent, this.workspaces, this.project],
                    () => this.allRuns().filter(item => this._inProject(item)));
            },

            projectLiveRun() {
                return memo("projectLiveRun", [this.active, this.workspaces, this.project],
                    () => this.active.find(item => this._inProject(item)) || null);
            },

            // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:50 +08:00 harness:Claude
            projectQueue() {
                return memo("projectQueue", [this.queue, this.workspaces, this.project], () => {
                    const project = Object.keys(this.queue).find(path => samePath(path, this.currentProject()?.path));
                    return project ? {project, ...this.queue[project]} : {held: "", tasks: []};
                });
            },

            startLabel() {
                if (this.starting) return "Starting";
                const {held, tasks} = this.projectQueue();
                return this.projectLiveRun() || (tasks.length && !held) ? "Queue" : "Start";
            },

            async changeQueue(change) {
                try {
                    this.queue = await simpleApiPost(prefix + "queue", {project: this.projectQueue().project, ...change});
                    await this.refresh(true);
                    return true;
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                    this.refresh(true);
                    return false;
                }
            },

            async editQueued(item) {
                if (!await this.changeQueue({remove: item.id})) return;
                this.composer.task = [item.task, this.composer.task.trim()].filter(Boolean).join("\n\n");
                document.querySelector(".pi-composer-input")?.focus();
            },

            // "undo", "redo", "undone" or nothing
            undoState(runId) {
                return this.recent.find(run => run.run_id === runId)?.undo || "";
            },

            async undoRun(runId) {
                const run = this.recent.find(item => item.run_id === runId);
                const redo = run?.undo === "redo";
                const word = redo ? "Redo" : "Undo";
                try {
                    const {restored, removed, runs} = await simpleApiPost(prefix + "undo", {id: runId, redo, preview: true});
                    if (!restored.length && !removed.length) {
                        Alpine.store("ui").toast(`Nothing to ${word.toLowerCase()}: the files are already like that.`);
                        return;
                    }
                    const files = (title, paths) => paths.length
                        && `${title}:\n` + paths.slice(0, 8).join("\n") + (paths.length > 8 ? `\n+ ${paths.length - 8} more` : "");
                    const question = [
                        `${word} this run in ${run.workspace}?`,
                        files(`${plural(restored.length, "file")} put back`, restored),
                        files(`${plural(removed.length, "file")} deleted`, removed),
                        !redo && runs > 1 && `${plural(runs - 1, "later run")} in this project will be undone too.`,
                        !redo && "You can redo this until Pi changes the project again.",
                    ];
                    if (!window.confirm(question.filter(Boolean).join("\n\n"))) return;
                    await simpleApiPost(prefix + "undo", {id: runId, redo});
                    this.filePreview = null;
                    await this.refresh(true);
                    if (this.filesWorkspace) this.loadFiles(this.filesWorkspace);
                    Alpine.store("ui").toast(redo ? "The changes are back." : "Undone: the files are as they were before that run.");
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            projectSessions() {
                return memo("projectSessions", [this.sessions, this.workspaces, this.project],
                    () => this.sessions.filter(sess => this._inProject(sess)));
            },

            runSubtitle(run) {
                const parts = [];
                if (run.status === "running") parts.push(run.current_tool ? run.current_tool.split(":")[0] + "…" : "working…");
                else if (run.status && run.status !== "done") parts.push(run.status);
                if (!run.chat_id) parts.push("direct");
                const when = timeAgo(run.started_at);
                if (when) parts.push(when);
                if (run.elapsed_sec != null) parts.push(`${Math.round(run.elapsed_sec)}s`);
                if (run.tool_count) parts.push(plural(run.tool_count, "tool"));
                if (run.undo === "redo" || run.undo === "undone") parts.push("undone");
                return parts.join(" · ");
            },

            // a run the user clicked stays selected even when another one starts
            pickRun(runId) {
                this._pinnedRun = true;
                this.selectRun(runId);
            },

            continueSession(sessionId) {
                this.composer.session = sessionId;
                this.projectTab = "activity";
                document.querySelector(".pi-composer-input")?.focus();
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 19:40 +08:00 harness:Claude
            // after an error, timeout or stop, the usual next step is "continue" in the same session
            continueRun(run) {
                if (!run) return;
                const known = this.projectSessions().some(sess => sess.session_id === run.session_id);
                if (!this.composer.task.trim()) this.composer.task = "Continue where you left off and finish the task.";
                this.continueSession(known ? run.session_id : "latest");
            },

            reuseTask(run) {
                if (!run?.task) return;
                this.composer.task = run.task;
                const known = this.projectSessions().some(sess => sess.session_id === run.session_id);
                this.continueSession(known ? run.session_id : "latest");
            },

            _announceFinished(finishedRuns) {
                for (const item of finishedRuns) {
                    const outcome = this.recent.find(run => run.run_id === item.run_id)?.status || "done";
                    // Stop already says so
                    if (outcome === "cancelled") continue;
                    const verb = outcome === "done" ? "finished" : "failed";
                    const task = String(item.task || "").slice(0, 48);
                    Alpine.store("ui").toast(`Pi ${verb} in ${item.workspace || "default"}: ${task}`, 5000);
                }
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 09:10 +08:00 harness:Claude
            async loadModels() {
                try {
                    this.modelInfo = await simpleApiFetch(endpoint("models"));
                    if (this.composer.model && !this.modelInfo.models.includes(this.composer.model)) this.composer.model = "";
                } catch (_) {
                    // the composer still works with the default model
                }
            },

            defaultModel() {
                return this.modelInfo.model_override || this.modelInfo.active || "";
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:10 +08:00 harness:Claude
            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:40 +08:00 harness:Claude
            // thinking choices are the selected model's own options from the API settings
            _modelThinking() {
                return this.modelInfo.thinking?.[this.composer.model || this.defaultModel()];
            },

            autoThinkingLabel() {
                const current = this._modelThinking()?.current;
                return current ? `auto · ${current}` : "auto";
            },

            thinkingChoices() {
                return this._modelThinking()?.options || [];
            },

            // a saved pick the selected model doesn't offer falls back to auto
            composerThinking() {
                return this.thinkingChoices().includes(this.composer.thinking) ? this.composer.thinking : "auto";
            },

            saveRunPrefs() {
                try {
                    localStorage.setItem(RUN_PREFS_KEY, JSON.stringify({
                        model: this.composer.model,
                        thinking: this.composer.thinking,
                        shell: this.composer.shell,
                    }));
                } catch (_) {
                    // private mode: preferences just don't persist
                }
            },

            liveLabel() {
                const run = this.projectLiveRun();
                if (!run) return "";
                const tool = run.current_tool ? run.current_tool.split(":")[0] : "";
                const step = tool === "thinking" ? "thinking" : (tool ? `running ${tool}` : "planning");
                return [step, run.model, run.tool_count ? `${run.tool_count} tools` : ""].filter(Boolean).join(" · ");
            },

            canStart() {
                return Boolean(this.currentProject() && this.composer.task.trim() && !this.starting && this.piAvailable !== false);
            },

            async startRun() {
                const project = this.currentProject();
                if (!project || !this.canStart()) return;
                this.starting = true;
                try {
                    const res = await simpleApiPost(prefix + "start", {
                        chat_id: "",
                        workspace: project.scope === "allowed" ? project.path : project.name,
                        task: this.composer.task.trim(),
                        session_id: this.composer.session === "new" ? "" : this.composer.session,
                        read_only: Boolean(this.composer.readOnly),
                        thinking: this.composerThinking(),
                        model: this.modelInfo.provider_override ? "" : this.composer.model,
                        allow_bash: Boolean(this.composer.shell),
                    });
                    this.composer.task = "";
                    this.composer.session = "latest";
                    if (res.queued) {
                        await this.refresh(true);
                        return;
                    }
                    this.projectTab = "activity";
                    this._pinnedRun = false;
                    this.selectedId = res.run_id;
                    await this.refresh(true);
                    await this.selectRun(res.run_id);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                } finally {
                    this.starting = false;
                }
            },

            async createProject() {
                const name = (this.newProjectName || "").trim();
                if (!name) return;
                try {
                    const res = await simpleApiPost(prefix + "create_workspace", {chat_id: "", name});
                    this.newProjectName = "";
                    this.newProjectOpen = false;
                    await this.refresh(false);
                    this.selectProject(res.path);
                    if (res.existed) Alpine.store("ui").toast(`Opened existing project "${res.name}".`);
                    document.querySelector(".pi-composer-input")?.focus();
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            // follow the project's live run, keep a valid selection, reload files when Pi touched them
            _syncPageSelection(finishedRun) {
                const runs = this.projectRuns();
                const live = runs.find(item => item.status === "running");
                if (live && !this._pinnedRun && this.selectedId !== live.run_id) {
                    this.selectedId = live.run_id;
                } else if (!runs.some(item => item.run_id === this.selectedId)) {
                    this.selectedId = runs[0]?.run_id || "";
                    if (!this.selectedId) this.selected = null;
                }
                const project = this.currentProject();
                if (!project) return;
                const stale = Date.now() - this._filesLoadedAt > 4000;
                if ((finishedRun && this._inProject(finishedRun)) || (live && this.projectTab === "files" && stale)) {
                    this.loadFiles(project.path);
                }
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
                if (this.filePreview) await this.downloadFile(this.filePreview.workspace || this.filesWorkspace || "", this.filePreview.path || "");
            },

            async downloadFile(workspace, path) {
                try {
                    const response = await fetch(endpoint("download", {workspace, path}), { headers: { "X-OpenLumara": "1" } });
                    if (!response.ok) throw Error("Download failed.");
                    const blob = await response.blob();
                    const link = document.createElement("a");
                    link.href = URL.createObjectURL(blob);
                    link.download = (path || "file").split("/").pop();
                    link.click();
                    setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                }
            },

            // -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
            // ---- file management in the explorer
            async _fileOp(route, body) {
                try {
                    return await simpleApiPost(prefix + route, {workspace: this.filesWorkspace, ...body});
                } catch (error) {
                    Alpine.store("ui").toast(errMsg(error));
                    return null;
                } finally {
                    await this.loadFiles(this.filesWorkspace);
                }
            },

            _openDir(dirPath) {
                if (dirPath) this.treeOpen = {...this.treeOpen, [this._treeKey(dirPath)]: true};
            },

            async deleteFiles(paths) {
                if (!paths.length) return;
                const label = paths.length === 1 ? `"${paths[0]}"` : plural(paths.length, "item");
                if (!window.confirm(`Delete ${label}? This cannot be undone.`)) return;
                const result = await this._fileOp("delete_files", {paths});
                if (!result) return;
                const shown = this.filePreview?.path;
                if (shown && paths.some(path => shown === path || shown.startsWith(path + "/"))) this.filePreview = null;
                this.clearFileSelection();
                Alpine.store("ui").toast(`Deleted ${plural(result.deleted.length, "item")}.`);
            },

            async renameFile(path) {
                const next = window.prompt("Rename or move to (path inside the project):", path)?.trim();
                if (!next || next === path) return;
                const result = await this._fileOp("move_file", {path, new_path: next});
                if (!result) return;
                this._openDir(result.path.split("/").slice(0, -1).join("/"));
                const shown = this.filePreview?.path;
                if (shown && (shown === path || shown.startsWith(path + "/"))) {
                    await this.viewFile(this.filesWorkspace, result.path + shown.slice(path.length));
                }
            },

            async createFileEntry(dirPath, folder) {
                const name = window.prompt(folder ? "New folder name:" : "New file name:", "")?.trim();
                if (!name) return;
                const result = await this._fileOp("create_file", {path: (dirPath ? dirPath + "/" : "") + name, folder});
                if (!result) return;
                this._openDir(dirPath);
                if (!folder) await this.viewFile(this.filesWorkspace, result.path);
            },

            pickUpload(dirPath) {
                const input = document.createElement("input");
                input.type = "file";
                input.multiple = true;
                input.onchange = () => this.uploadFiles(dirPath, [...input.files]);
                input.click();
            },

            async uploadFiles(dirPath, files) {
                if (!files.length || !this.filesWorkspace) return;
                const workspace = this.filesWorkspace;
                const targetOf = file => (dirPath ? dirPath + "/" : "") + file.name;
                const existing = new Set(this.filesList.map(file => file.path));
                const clashes = files.filter(file => existing.has(targetOf(file))).length;
                if (clashes && !window.confirm(`Replace ${plural(clashes, "existing file")}?`)) return;
                let uploaded = 0;
                for (const file of files) {
                    try {
                        await simpleApiPost(prefix + "upload_file", {
                            workspace, path: targetOf(file), content: await readBase64(file), overwrite: clashes > 0,
                        });
                        uploaded++;
                    } catch (error) {
                        Alpine.store("ui").toast(`${file.name}: ${errMsg(error)}`);
                    }
                }
                this._openDir(dirPath);
                await this.loadFiles(workspace);
                if (uploaded) Alpine.store("ui").toast(`Uploaded ${plural(uploaded, "file")}.`);
            },

            async copyFilePath(path) {
                try {
                    await navigator.clipboard.writeText(path);
                    Alpine.store("ui").toast(`Copied ${path}`);
                } catch (_) {
                    Alpine.store("ui").toast("Clipboard access unavailable.");
                }
            },

            mentionInTask(path) {
                const task = this.composer.task.trimEnd();
                this.composer.task = (task ? task + " " : "") + path + " ";
                document.querySelector(".pi-composer-input")?.focus();
            },

            isFileSelected(path) {
                return Boolean(this.fileSelected[path]);
            },

            toggleFileSelected(path) {
                const next = {...this.fileSelected};
                if (next[path]) delete next[path];
                else next[path] = true;
                this.fileSelected = next;
                this.fileSelect = true;
            },

            selectedFilePaths() {
                return Object.keys(this.fileSelected);
            },

            // toggles between every visible row and none
            selectAllFiles() {
                const paths = this.treeRows().map(row => row.path);
                const allSelected = paths.every(path => this.fileSelected[path]);
                this.fileSelected = allSelected ? {} : Object.fromEntries(paths.map(path => [path, true]));
            },

            clearFileSelection() {
                this.fileSelect = false;
                this.fileSelected = {};
            },

            // the row menu sits inside the explorer, so it moves with the drawer or page around it
            fileMenuAt(explorer, trigger, row) {
                const box = explorer.getBoundingClientRect(), at = trigger.getBoundingClientRect();
                const below = at.bottom - box.top;
                return {row, right: Math.max(4, box.right - at.right),
                        ...(below + 250 > box.height ? {bottom: box.bottom - at.top} : {top: below})};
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
                    if (this.pageOpen) {
                        this.project = "";
                        this._pickProject("");
                        Alpine.store("ui").toast(`Deleted project "${label}".`);
                        return;
                    }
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
                    const sidebarCoversChat = Boolean(ui?.isMobile && ui?.showSidebar) && !this.open && !this.pageOpen;
                    const viewing = this.open || this.pageOpen;
                    const wantDetail = Boolean(forceDetail || viewing || (!sidebarCoversChat && this.active.length > 0));
                    const prevActiveId = this.activeRun?.run_id || "";
                    const prevActive = [...this.active];
                    const snap = await simpleApiFetch(endpoint("status", wantDetail ? {} : {detail: "0"}));
                    this.piAvailable = snap.pi_available;
                    this.piError = snap.pi_error || "";
                    assignIfChanged(this, "binding", snap.binding || null);
                    assignIfChanged(this, "active", snap.active || []);
                    assignIfChanged(this, "recent", snap.recent || []);
                    assignIfChanged(this, "sessions", snap.sessions || []);
                    assignIfChanged(this, "workspaces", snap.workspaces || []);
                    assignIfChanged(this, "queue", snap.queue || {});
                    syncSidebarButton(this);

                    const currentActiveId = this.activeRun?.run_id || "";
                    if (snap.active_detail && snap.active_detail.run_id) {
                        this.activeDetail = shareSteps(snap.active_detail);
                        this._cacheRun(snap.active_detail.run_id, snap.active_detail);
                    } else if (currentActiveId && (viewing || !sidebarCoversChat)) {
                        const detail = await this._fetchRun(currentActiveId);
                        this.activeDetail = detail;
                        this._cacheRun(currentActiveId, detail);
                    } else if (!currentActiveId) {
                        this.activeDetail = null;
                        if (prevActiveId) {
                            await this.fetchRunCached(prevActiveId);
                        }
                    }

                    const finishedRuns = prevActive.filter(item => !this.active.some(now => now.run_id === item.run_id));
                    this._announceFinished(finishedRuns);
                    if (this.pageOpen) {
                        if (this.project && !this.currentProject()) this._pickProject("");
                        this._syncPageSelection(finishedRuns[0]);
                    } else if (this.active.length > 0 && (!this.selectedId || this.selected?.status !== "running")) {
                        this.selectedId = this.active[0].run_id;
                    } else if (!this.selectedId && this.recent.length > 0) {
                        this.selectedId = this.recent[0].run_id;
                    }

                    const detailVisible = this.pageOpen ? this.projectTab === "activity" : (this.open && this.tab === "live");
                    if (detailVisible && this.selectedId) {
                        if (this.activeDetail && this.activeDetail.run_id === this.selectedId) {
                            this.selected = this.activeDetail;
                        } else if (forceDetail || this.selected?.status === "running" || this.selected?.run_id !== this.selectedId) {
                            const detail = await this._fetchRun(this.selectedId);
                            this.selected = detail;
                            this._cacheRun(this.selectedId, detail);
                        }
                    }
                    if (this.open && this.tab === "files" && !this.filesWorkspace && this.workspaces.length > 0) {
                        this.filesWorkspace = this.binding?.workspace_path || this.workspaces[0].path;
                        this.loadFiles(this.filesWorkspace);
                    }

                    if (!sidebarCoversChat && !this.pageOpen) {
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
