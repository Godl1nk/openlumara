// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 13:45 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/artifacts/";
    const artifactLink = /^#artifacts\/([a-f0-9]{32})(?:\/([1-9][0-9]{0,8}))?$/;
    const mermaidVendorUrl = location.origin + "/ext-assets/artifacts/vendor/mermaid-11.4.1.min.js";
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "Artifact request failed.";
    const sizeLabel = size => {
        if (!Number.isFinite(size)) return "";
        if (size < 1024) return size + " B";
        const units = size < 1024 * 1024 ? ["KB", 1024] : ["MB", 1024 * 1024];
        return (size / units[1]).toFixed(1) + " " + units[0];
    };
    const escapeHtml = text => String(text || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    const safeJsonScript = value => JSON.stringify(value).replace(/<\//g, "<\\/");

    const HTML_GUARD = "<script>" +
        "document.addEventListener('click',function(e){var a=e.target&&e.target.closest?e.target.closest('a'):null;if(!a)return;var h=a.getAttribute('href');if(h===null||h.charAt(0)==='#'||/^javascript:/i.test(h))return;e.preventDefault();},true);" +
        "document.addEventListener('submit',function(e){e.preventDefault();},true);" +
        "window.open=function(){return null;};" +
        "</scr" + "ipt>";

    function buildHtmlSrcdoc(source) {
        if (!source) return "";
        const doctype = /^\s*<!DOCTYPE[^>]*>/i.exec(source);
        if (doctype) {
            const end = doctype.index + doctype[0].length;
            return source.slice(0, end) + HTML_GUARD + source.slice(end);
        }
        return HTML_GUARD + source;
    }

    function buildSvgSrcdoc(source) {
        if (!source) return "";
        return `<!doctype html><html lang="en"><meta charset="utf-8"><style>` +
            `html,body{margin:0;min-height:100%;background:#ffffff;color:#0f172a}` +
            `body{display:grid;place-items:center;padding:20px;box-sizing:border-box;overflow:auto}` +
            `#wrap svg{display:block;max-width:100%;height:auto}` +
            `</style><div id="wrap">${source}</div>`;
    }

    function buildMermaidSrcdoc(source, token) {
        if (!source) return "";
        return `<!doctype html><html lang="en"><meta charset="utf-8">` +
            `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${mermaidVendorUrl} 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; font-src data: blob:;">` +
            `<style>html,body{margin:0;min-height:100%;font-family:system-ui,-apple-system,sans-serif;background:#ffffff;color:#0f172a}` +
            `body{display:grid;place-items:center;padding:20px;box-sizing:border-box;overflow:auto}` +
            `#out svg{display:block;max-width:100%;height:auto}` +
            `#err{max-width:640px;padding:12px 16px;border-radius:8px;border:1px solid #ef4444;background:rgba(239,68,68,.12);color:#ef4444;white-space:pre-wrap;font-family:monospace;font-size:13px;display:none}</style>` +
            `<div id="out">Rendering diagram…</div><pre id="err"></pre>` +
            `<script type="application/json" id="mmd-src">${safeJsonScript(source)}</scr` + `ipt>` +
            `<script src="${mermaidVendorUrl}"></scr` + `ipt>` +
            `<script>(async()=>{const out=document.getElementById("out"),err=document.getElementById("err");` +
            `try{if(!window.mermaid)throw new Error("Mermaid renderer failed to load.");` +
            `const src=JSON.parse(document.getElementById("mmd-src").textContent);` +
            `mermaid.initialize({startOnLoad:false,securityLevel:"strict",htmlLabels:false,flowchart:{htmlLabels:false},theme:"default"});` +
            `const res=await mermaid.render("mmd_svg_"+Date.now(),src);out.innerHTML=res.svg;` +
            `}catch(e){out.textContent="";err.style.display="block";err.textContent=e&&e.message?e.message:String(e);}})();</scr` + `ipt>`;
    }

    async function downloadArtifact(id, title, publishedRevision = 0) {
        const response = await fetch(url("download", {id, published_revision: publishedRevision}));
        if (response.headers.get("content-type")?.includes("application/json")) {
            const payload = await response.json();
            throw Error(payload.data ?? payload.detail ?? "Artifact unavailable.");
        }
        if (!response.ok) throw Error("Artifact unavailable.");
        const blob = await response.blob();
        const disposition = response.headers.get("content-disposition") || "";
        const match = disposition.match(/filename\*=utf-8''([^;]+)/i);
        const filename = match ? decodeURIComponent(match[1]) : (title || "artifact.txt");
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = filename;
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    }

    function openHash() {
        const match = location.hash.match(artifactLink);
        if (!match || window.ADMIN_SETTINGS_DISABLED || !window.Alpine?.store("artifacts")) return;
        window.Alpine.store("artifacts").open(match[1], Number(match[2] || 0));
    }

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:45 +08:00 harness:Claude
    // the light mode colours in our styles follow this; first in line, so nothing reads the old one
    window.addEventListener("theme-changed", ({ detail }) => {
        document.documentElement.dataset.themeMode = detail.mode;
    }, true);

    document.addEventListener("alpine:init", () => {
        Alpine.store("artifacts", {
            docked: false,
            dockRequest: null,
            open(id = "", publishedRevision = 0) {
                this.dock(id, publishedRevision);
            },
            dock(id, publishedRevision = 0) {
                if (window.ADMIN_SETTINGS_DISABLED || !id) return;
                if (window.innerWidth < 1280 && Alpine.store("ui").showSidebar) {
                    Alpine.store("ui").showSidebar = false;
                }
                this.docked = true;
                this.dockRequest = {id, publishedRevision, nonce: Date.now()};
                document.body.classList.add("art-dock-open");
            },
            closeDock() {
                this.docked = false;
                this.dockRequest = null;
                document.body.classList.remove("art-dock-open");
            },
            metaLabel(item) {
                return [
                    item.label || String(item.kind || "").toUpperCase(),
                    item.language || null,
                    sizeLabel(item.size),
                    item.published_revision ? "Rev " + item.published_revision : null,
                ].filter(Boolean).join(" · ");
            },
            outputs(turn) {
                if (turn.role !== "assistant") return [];
                const found = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        const name = toolDisplayName(tool);
                        if (name !== "artifacts_create" && name !== "artifacts_update") continue;
                        const result = toolResponse(tool);
                        const item = result?.content;
                        if (result?.status !== "success" || typeof item?.link !== "string" ||
                            typeof item.title !== "string" || typeof item.kind !== "string") continue;
                        const link = item.link.match(artifactLink);
                        if (!link?.[2] || link[1] !== item.id || Number(link[2]) !== item.published_revision) continue;
                        found.set(item.link, item);
                    }
                }
                return [...found.values()];
            },
            async copyOutput(item) {
                try {
                    const full = await simpleApiFetch(url("open", {
                        id: item.id, published_revision: item.published_revision || 0,
                    }));
                    await navigator.clipboard.writeText(full.content || "");
                    Alpine.store("ui").toast("Copied " + item.title);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
            async downloadOutput(item) {
                try {
                    await downloadArtifact(item.id, item.title, item.published_revision || 0);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
        });

        Alpine.data("artifactsDock", () => ({
            item: null,
            mode: "preview",
            editorText: "",
            selectedSnippet: "",
            saving: false,
            mermaidToken: "",
            loadSeq: 0,

            init() {
                this.$watch("$store.artifacts.dockRequest", req => {
                    if (req?.id) this.load(req.id, req.publishedRevision || 0);
                });
            },

            get isDirty() {
                return Boolean(this.item && this.editorText !== this.item.content);
            },

            get htmlSrcdoc() {
                return this.item?.kind === "html" ? buildHtmlSrcdoc(window.localizeLibraries(this.editorText)) : "";
            },

            get svgSrcdoc() {
                return this.item?.kind === "svg" ? buildSvgSrcdoc(this.editorText) : "";
            },

            get mermaidSrcdoc() {
                return this.item?.kind === "mermaid" ? buildMermaidSrcdoc(this.editorText, this.mermaidToken) : "";
            },

            get markdownHtml() {
                if (this.item?.kind !== "markdown") return "";
                return DOMPurify.sanitize(marked.parse(this.editorText || ""), {
                    ALLOWED_TAGS: ["p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li",
                        "pre", "code", "strong", "em", "del", "blockquote", "table", "thead", "tbody",
                        "tr", "th", "td", "hr", "br"],
                    ALLOWED_ATTR: [],
                });
            },

            get highlightedCode() {
                if (this.item?.kind !== "code") return "";
                const src = this.editorText || "";
                if (window.hljs) {
                    try {
                        if (this.item.language && hljs.getLanguage(this.item.language)) {
                            return hljs.highlight(src, {language: this.item.language}).value;
                        }
                        return hljs.highlightAuto(src).value;
                    } catch {
                        return escapeHtml(src);
                    }
                }
                return escapeHtml(src);
            },

            async load(id, publishedRevision = 0) {
                const seq = ++this.loadSeq;
                try {
                    const data = await simpleApiFetch(url("open", {id, published_revision: publishedRevision}));
                    if (seq !== this.loadSeq) return;
                    this.item = data;
                    this.editorText = data.content || "";
                    this.selectedSnippet = "";
                    this.mode = "preview";
                    this.mermaidToken = `dock:${data.id}:${data.revision}:${Date.now()}`;
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            captureSelection(textarea) {
                if (!textarea) return;
                const start = textarea.selectionStart ?? 0;
                const end = textarea.selectionEnd ?? 0;
                this.selectedSnippet = end > start ? textarea.value.slice(start, end).trim().slice(0, 1200) : "";
            },

            async saveEdit() {
                if (!this.item || !this.isDirty || this.saving) return;
                this.saving = true;
                try {
                    // A chat card opens its own older revision. Saving it adds a new latest revision.
                    await simpleApiPost(prefix + "update", {
                        id: this.item.id, revision: this.item.latest_revision ?? this.item.revision, content: this.editorText,
                    });
                    await this.load(this.item.id, 0);
                    Alpine.store("ui").toast(`Artifact saved as Rev ${this.item.revision}.`);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                } finally {
                    this.saving = false;
                }
            },

            async copy() {
                if (!this.item) return;
                try {
                    await navigator.clipboard.writeText(this.editorText || "");
                    Alpine.store("ui").toast("Copied " + this.item.title);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            async download() {
                if (!this.item) return;
                try {
                    await downloadArtifact(this.item.id, this.item.title, this.item.published_revision || 0);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },

            askAi() {
                const chat = Alpine.store("chat");
                if (!chat || !this.item) return;
                const ref = `Artifact "${this.item.title}" (id: ${this.item.id}, kind: ${this.item.kind}, rev: ${this.item.revision}): `;
                chat.user_input = chat.user_input ? chat.user_input + "\n" + ref : ref;
                document.getElementById("user-input")?.focus();
            },

            askAiSelection() {
                const chat = Alpine.store("chat");
                if (!chat || !this.item || !this.selectedSnippet) return;
                const ref = `Update Artifact "${this.item.title}" (id: ${this.item.id}, rev: ${this.item.revision}) around:\n\`\`\`\n${this.selectedSnippet}\n\`\`\`\nChange: `;
                chat.user_input = chat.user_input ? chat.user_input + "\n" + ref : ref;
                document.getElementById("user-input")?.focus();
            },

            close() {
                this.item = null;
                Alpine.store("artifacts").closeDock();
            },
        }));
    });
    document.addEventListener("alpine:initialized", openHash);
    window.addEventListener("hashchange", openHash);
})();
