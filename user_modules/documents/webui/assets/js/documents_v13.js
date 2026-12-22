// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-29 19:38 +08:00 harness:Antigravity
(() => {
    const prefix = "/api/ext/documents/";
    const documentLink = /^#documents\/([a-f0-9]{32})(?:\/([1-9][0-9]{0,8}))?$/;
    const attachmentMarker = /^OpenLumara document ([a-f0-9]{32}) \| ([^\n]+)\n/;
    const defaultFileLimit = 32 * 1024 * 1024;
    const windowSize = 24;
    const textWindowSize = 5000;
    const maxConcurrentPageFetches = 3;
    const textExtensions = new Set(["txt", "md", "markdown", "csv", "tsv"]);
    const url = (route, params = {}) => prefix + route + "?" + new URLSearchParams(params);
    const message = error => typeof error === "string" ? error : error?.message || "The document request failed.";
    const typeLabel = extension => ({
        docx: "WORD",
        xlsx: "XLSX",
        pptx: "PPTX",
        png: "CHART",
        markdown: "MD",
    }[extension] || String(extension || "FILE").toUpperCase());
    const sizeLabel = size => {
        if (!Number.isFinite(size)) return "";
        if (size < 1024) return size + " B";
        const units = size < 1024 * 1024 ? ["KB", 1024] : ["MB", 1024 * 1024];
        return (size / units[1]).toFixed(1) + " " + units[0];
    };
    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:30 +08:00 harness:Claude
    const dateLabel = seconds => {
        const date = new Date(seconds * 1000), now = new Date();
        if (date.toDateString() === now.toDateString()) {
            return date.toLocaleTimeString([], {hour: "numeric", minute: "2-digit"});
        }
        return date.toLocaleDateString([], {
            day: "numeric", month: "short", ...(date.getFullYear() !== now.getFullYear() && {year: "numeric"}),
        });
    };
    const prefsKey = "documents-panel";
    const readPrefs = () => {
        try { return JSON.parse(localStorage.getItem(prefsKey)) || {}; } catch { return {}; }
    };
    const savePrefs = changes => {
        try { localStorage.setItem(prefsKey, JSON.stringify({...readPrefs(), ...changes})); } catch { /* storage is off */ }
    };
    const fileExtension = name => {
        const dot = String(name || "").lastIndexOf(".");
        return dot >= 0 ? name.slice(dot + 1).toLowerCase() : "";
    };

    async function fileResponse(route, params, signal) {
        const response = await fetch(url(route, params), {signal});
        if (response.headers.get("content-type")?.includes("application/json")) {
            const result = await response.json();
            const detail = result.data ?? result.detail;
            throw Error(typeof detail === "string" ? detail : "This document is unavailable.");
        }
        if (!response.ok) throw Error("This document is unavailable.");
        return response.blob();
    }

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:45 +08:00 harness:Claude
    // Only letters and digits are compared, so Markdown marks and table borders do not matter.
    function passageRange(root, passage) {
        const characters = text => text.matchAll(/[\p{L}\p{N}]/gu);
        const wanted = Array.from(characters(passage), match => match[0].toLowerCase()).join("");
        const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
        const places = [];
        let shown = "";
        while (walker.nextNode()) {
            for (const match of characters(walker.currentNode.data)) {
                for (const unit of match[0].toLowerCase().split("")) {
                    shown += unit;
                    places.push([walker.currentNode, match.index, match[0].length]);
                }
            }
        }
        const start = wanted ? shown.indexOf(wanted) : -1;
        if (start < 0) return null;
        const [firstNode, firstOffset] = places[start];
        const [lastNode, lastOffset, lastLength] = places[start + wanted.length - 1];
        const range = document.createRange();
        range.setStart(firstNode, firstOffset);
        range.setEnd(lastNode, lastOffset + lastLength);
        return range;
    }

    const requestedImages = new Set();

    async function downloadFile(id, name, publishedRevision = 0, original = false) {
        const blob = await fileResponse("download", {
            id, original: original ? 1 : 0, published_revision: publishedRevision,
        });
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = name;
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 5000);
    }

    function fileBase64(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(String(reader.result).split(",", 2)[1]);
            reader.onerror = () => reject(Error("Could not read " + file.name));
            reader.readAsDataURL(file);
        });
    }

    function openHash() {
        const match = location.hash.match(documentLink);
        if (!match || window.ADMIN_SETTINGS_DISABLED || !window.Alpine?.store("documents")) return;
        window.Alpine.store("documents").open(match[1], Number(match[2] || 0));
    }

    const wordAssets = location.origin + "/ext-assets/documents/vendor/";
    const wordScriptPaths = ["jszip-3.10.1.min.js", "docx-preview-0.4.1.min.js", "word-preview.js"]
        .map(file => wordAssets + file);
    const wordScriptUrls = [
        wordAssets + "jszip-3.10.1.min.js",
        wordAssets + "docx-preview-0.4.1.min.js",
        wordAssets + "word-preview.js?v=6",
    ];
    const wordFrame = '<!doctype html><html lang="en"><meta charset="utf-8">' +
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src ' +
        wordScriptPaths.join(" ") + '; img-src data: blob:; font-src data: blob:; style-src \'unsafe-inline\'; ' +
        'base-uri \'none\'; form-action \'none\'">' +
        '<style>html,body{margin:0;color-scheme:light;overflow-x:auto}#pages{padding:16px 0}.docs-paper-wrapper{background:transparent!important;padding:0!important;align-items:center!important}section.docs-paper{overflow:hidden!important;box-sizing:border-box!important}section.docs-paper table{float:none!important;clear:both!important;max-width:100%!important;margin-left:auto!important;margin-right:auto!important}section.docs-paper p,section.docs-paper h1,section.docs-paper h2,section.docs-paper h3{clear:both}section.docs-paper p,section.docs-paper span{overflow-wrap:break-word}</style>' +
        wordScriptUrls.map(source => '<script defer src="' + source + '"></script>').join("") + '<main id="pages"></main>';

    document.addEventListener("alpine:init", () => {
        Alpine.store("documents", {
            requested: null,
            draft: null,
            async open(id = "", publishedRevision = 0) {
                if (window.ADMIN_SETTINGS_DISABLED) return;
                this.requested = id ? {id, publishedRevision} : null;
                await Alpine.store("ui").openModal("documents");
            },
            metaLabel(file) {
                return [
                    typeLabel(file.extension),
                    sizeLabel(file.size),
                    file.published_revision ? "Rev " + file.published_revision : null,
                ].filter(Boolean).join(" · ");
            },
            imageUrls: {},
            // The API needs a header that <img src> cannot send, so images load through fetch.
            imageUrl(file) {
                const {id, revision, published_revision: publishedRevision = 0} = file;
                const key = `${id}:${revision}:${publishedRevision}`;
                if (!requestedImages.has(key)) {
                    requestedImages.add(key);
                    fileResponse("download", {id, revision, published_revision: publishedRevision}).then(blob => {
                        this.imageUrls = {...this.imageUrls, [key]: URL.createObjectURL(blob)};
                    }).catch(() => requestedImages.delete(key));
                }
                return this.imageUrls[key] || null;
            },
            links(blocks) {
                const linked = new Map();
                for (const block of Array.isArray(blocks) ? blocks : []) {
                    const match = block?.type === "text" && typeof block.text === "string" && block.text.match(attachmentMarker);
                    if (match) {
                        const ext = fileExtension(match[2]);
                        linked.set(match[1], {id: match[1], name: match[2], extension: ext, label: typeLabel(ext)});
                    }
                }
                return [...linked.values()];
            },
            outputs(turn) {
                if (turn.role !== "assistant") return [];
                const files = new Map();
                for (const step of turn.steps ?? []) {
                    for (const tool of step.tool_calls ?? []) {
                        const name = toolDisplayName(tool);
                        if (name !== "documents_create" && name !== "documents_edit" && name !== "documents_chart") continue;
                        const result = toolResponse(tool);
                        const file = result?.content;
                        if (result?.status !== "success" || typeof file?.link !== "string" ||
                            typeof file.name !== "string" || typeof file.extension !== "string") continue;
                        const link = file.link.match(documentLink);
                        if (!link?.[2] || link[1] !== file.id || Number(link[2]) !== file.published_revision) continue;
                        files.set(file.link, {...file, label: typeLabel(file.extension)});
                    }
                }
                return [...files.values()];
            },
            async downloadOutput(file) {
                try {
                    await downloadFile(file.id, file.name, file.published_revision);
                } catch (error) {
                    Alpine.store("ui").toast(message(error));
                }
            },
        });

        Alpine.data("wordLayoutPreview", () => {
            const controller = new AbortController();
            let sent = false;
            let timeout;
            return {
                layoutState: "loading",
                destroy() {
                    controller.abort();
                    clearTimeout(timeout);
                },
                failLayout(reason) {
                    this.destroy();
                    this.$dispatch("docs-word-failed", reason);
                },
                mountPages(frame, file) {
                    const {signal} = controller;
                    timeout = setTimeout(() => {
                        this.failLayout(sent ? "Word pages took too long to render." : "The Word renderer did not start.");
                    }, 30000);
                    window.addEventListener("message", event => {
                        if (event.source !== frame.contentWindow || event.origin !== "null") return;
                        if (event.data?.type === "documents-word-ready" && !sent) {
                            if (event.data.ok !== true) {
                                this.failLayout("The Word renderer could not load its libraries.");
                                return;
                            }
                            sent = true;
                            this.sendWordBytes(frame, file);
                        } else if (event.data?.type === "documents-word-rendered" && sent) {
                            if (event.data.ok !== true) {
                                this.failLayout("This Word file could not be rendered as pages.");
                                return;
                            }
                            this.layoutState = "ready";
                            this.destroy();
                        }
                    }, {signal});
                    frame.srcdoc = wordFrame;
                },
                async sendWordBytes(frame, file) {
                    const {signal} = controller;
                    try {
                        const blob = await fileResponse("download", {
                            id: file.id, revision: file.revision,
                            published_revision: file.published_revision || 0,
                        }, signal);
                        const bytes = await blob.arrayBuffer();
                        if (!signal.aborted && frame.contentWindow) {
                            frame.contentWindow.postMessage({type: "documents-word-open", bytes}, "*", [bytes]);
                        }
                    } catch (error) {
                        if (!signal.aborted) this.failLayout(message(error));
                    }
                },
            };
        });

        Alpine.data("documentsWorkspace", () => {
            let pageObserver = null;
            let resizeObserver = null;
            let scrollRaf = 0;
            let noticeTimer = 0;
            let activePageFetches = 0;
            let pageFetchController = new AbortController();
            let pageCacheKey = "";
            const cachedPageUrls = new Map();
            const pendingPages = new Set();
            const loadingPages = new Set();

            return {
                documents: [],
                view: null,
                selectMode: false,
                selectedIds: [],
                lastSelectedIndex: -1,
                kind: "",
                sort: readPrefs().sort || "newest",
                listHidden: Boolean(readPrefs().listHidden),
                menu: null,
                renaming: false,
                renameDraft: "",
                position: 1,
                currentPdfPage: 1,
                filter: "",
                searched: "",
                nextList: null,
                needle: "",
                matches: null,
                searchTerm: "",
                searching: false,
                sourceEdit: null,
                sourceOriginal: "",
                editRevision: 0,
                versionHistory: null,
                creating: false,
                draftName: "",
                draftText: "",
                pageUrls: {},
                previewWidth: 780,
                extractOpen: false,
                loadingPageDetail: false,
                pdfPageDetail: null,
                notice: "",
                failed: false,
                working: false,
                loadingList: false,
                loadingView: false,
                wordLayout: true,
                xlsxPages: false,
                rawView: false,
                pdfZoom: 100,
                dragging: false,
                dragDepth: 0,
                disposed: false,
                maxBytes: defaultFileLimit,
                listRequest: 0,
                viewRequest: 0,
                detailRequest: 0,

                init() {
                    const configuredMb = Number(this.$el.dataset.maxMb);
                    if (Number.isFinite(configuredMb) && configuredMb >= 1) {
                        this.maxBytes = Math.min(256, Math.trunc(configuredMb)) * 1024 * 1024;
                    }
                    this.$watch("$store.documents.requested", requested => {
                        if (requested) this.openDocument(requested.id, 1, requested.publishedRevision);
                    });
                    this.start();
                    this.$nextTick(() => this.$el.focus());
                },

                async start() {
                    const {requested, draft} = Alpine.store("documents");
                    const listed = this.loadLibrary();
                    if (requested) {
                        await this.openDocument(requested.id, 1, requested.publishedRevision);
                    } else if (draft?.id) {
                        await this.openDocument(draft.id);
                    } else if (draft) {
                        this.draftName = draft.name;
                        this.draftText = draft.text;
                        this.creating = true;
                        Alpine.store("documents").draft = null;
                    } else if (window.innerWidth > 720) {
                        await listed;
                        const last = readPrefs().last;
                        const idle = !this.view && !this.creating && !this.loadingView && !this.selectMode;
                        if (idle && this.documents.some(file => file.id === last)) await this.openDocument(last);
                    }
                    if (draft?.id && this.view?.id === draft.id && !this.archived) {
                        this.sourceEdit = draft.text;
                        this.sourceOriginal = draft.original;
                        this.editRevision = draft.revision;
                        Alpine.store("documents").draft = null;
                        this.status("Your unsaved changes are back.");
                    }
                },

                keepDraft() {
                    let draft = null;
                    if (this.editDirty) {
                        draft = {id: this.view.id, revision: this.editRevision, text: this.sourceEdit, original: this.sourceOriginal};
                    } else if (this.creating && this.draftText.trim()) {
                        draft = {name: this.draftName, text: this.draftText};
                    }
                    if (!draft) return;
                    Alpine.store("documents").draft = draft;
                    Alpine.store("ui").toast("Unsaved text kept. Open Documents to continue.");
                },

                destroy() {
                    this.keepDraft();
                    clearTimeout(noticeTimer);
                    this.disposed = true;
                    this.listRequest++;
                    this.viewRequest++;
                    this.detailRequest++;
                    this.disconnectObservers();
                    this.clearPageCache();
                    if (window.Alpine?.store("documents")) Alpine.store("documents").requested = null;
                    if (documentLink.test(location.hash)) history.replaceState(null, "", location.pathname + location.search);
                },

                disconnectObservers() {
                    if (pageObserver) {
                        pageObserver.disconnect();
                        pageObserver = null;
                    }
                    if (resizeObserver) {
                        resizeObserver.disconnect();
                        resizeObserver = null;
                    }
                    if (scrollRaf) {
                        cancelAnimationFrame(scrollRaf);
                        scrollRaf = 0;
                    }
                },

                clearPageCache() {
                    pageFetchController.abort();
                    pageFetchController = new AbortController();
                    pendingPages.clear();
                    loadingPages.clear();
                    activePageFetches = 0;
                    pageCacheKey = "";
                    for (const blobUrl of cachedPageUrls.values()) {
                        URL.revokeObjectURL(blobUrl);
                    }
                    cachedPageUrls.clear();
                    this.pageUrls = {};
                },

                get pageSize() {
                    if (this.view?.extension === "pdf" || this.view?.extension === "xlsx") return 1;
                    return this.view?.extension === "docx" || this.view?.extension === "pptx" ? windowSize : textWindowSize;
                },

                get showingArtifacts() {
                    return this.kind === "artifacts";
                },

                get editDirty() {
                    return this.sourceEdit !== null && this.sourceEdit !== this.sourceOriginal;
                },

                discardEdit() {
                    return !this.editDirty || confirm("Discard your unsaved changes?");
                },

                get allVisibleSelected() {
                    return this.documents.length > 0 && this.documents.every(doc => this.selectedIds.includes(doc.id));
                },

                isSelected(id) {
                    return this.selectedIds.includes(id);
                },

                changeSort() {
                    savePrefs({sort: this.sort});
                    this.loadLibrary();
                },

                changeKind() {
                    this.selectMode = false;
                    this.selectedIds = [];
                    this.documents = [];
                    this.loadLibrary();
                },

                toggleList() {
                    this.listHidden = !this.listHidden;
                    savePrefs({listHidden: this.listHidden});
                },

                fileMeta(file) {
                    return [
                        sizeLabel(file.size), dateLabel(file.modified), file.revision > 1 ? "Rev " + file.revision : "",
                    ].filter(Boolean).join(" · ");
                },

                openMenu(event, file) {
                    const box = this.$root.getBoundingClientRect();
                    const at = event.type === "contextmenu"
                        ? {x: event.clientX, y: event.clientY}
                        : {x: event.currentTarget.getBoundingClientRect().left, y: event.currentTarget.getBoundingClientRect().bottom};
                    const left = Math.max(8, Math.min(at.x - box.left, box.width - 188));
                    const top = Math.max(8, Math.min(at.y - box.top, box.height - 250));
                    this.menu = {file, style: `left:${left}px;top:${top}px`};
                },

                onListKeydown(event) {
                    const row = event.target.closest("[data-doc-index]");
                    const file = row && this.documents[Number(row.dataset.docIndex)];
                    if (!file) return;
                    const step = {ArrowDown: 1, ArrowUp: -1}[event.key];
                    if (step) {
                        const next = this.$root.querySelector(`[data-doc-index="${Number(row.dataset.docIndex) + step}"] .docs-file`);
                        next?.focus();
                    } else if (event.key === "F2") {
                        this.renameFile(file);
                    } else if (event.key === "Delete") {
                        if (this.selectedIds.length) this.removeSelected();
                        else this.removeFile(file);
                    } else {
                        return;
                    }
                    event.preventDefault();
                },

                toggleSelectMode() {
                    this.selectMode = !this.selectMode;
                    if (!this.selectMode) {
                        this.selectedIds = [];
                        this.lastSelectedIndex = -1;
                    }
                },

                toggleSelectAll() {
                    if (this.allVisibleSelected) {
                        this.selectedIds = [];
                    } else {
                        this.selectedIds = this.documents.map(doc => doc.id);
                    }
                },

                onFileClick(doc, index, event) {
                    if (doc.artifact) {
                        Alpine.store("ui").closeModal();
                        Alpine.store("artifacts").open(doc.id);
                        return;
                    }
                    const modifier = Boolean(event?.ctrlKey || event?.metaKey || event?.shiftKey);
                    if (!this.selectMode && !modifier) {
                        if (this.discardEdit()) this.openDocument(doc.id, 1, 0);
                        return;
                    }
                    if (!this.selectMode) this.selectMode = true;
                    const list = this.documents;
                    if (event?.shiftKey && this.lastSelectedIndex >= 0 && this.lastSelectedIndex < list.length) {
                        const start = Math.min(this.lastSelectedIndex, index);
                        const end = Math.max(this.lastSelectedIndex, index);
                        const next = new Set(this.selectedIds);
                        for (let i = start; i <= end; i++) next.add(list[i].id);
                        this.selectedIds = [...next];
                    } else {
                        this.selectedIds = this.selectedIds.includes(doc.id)
                            ? this.selectedIds.filter(id => id !== doc.id)
                            : [...this.selectedIds, doc.id];
                    }
                    this.lastSelectedIndex = index;
                },

                get isTextFormat() {
                    return Boolean(this.view && textExtensions.has(this.view.extension));
                },

                get archived() {
                    return Boolean(this.view?.published_revision && this.view.latest_revision !== this.view.revision);
                },

                get showingOfficePdf() {
                    if (!this.view || !(this.view.pdf_pages > 0)) return false;
                    if (this.view.extension === "docx" || this.view.extension === "pptx") return this.wordLayout;
                    if (this.view.extension === "xlsx") return this.xlsxPages;
                    return false;
                },

                get showingPdfPages() {
                    return Boolean(this.view && (this.view.extension === "pdf" || this.showingOfficePdf));
                },

                get totalPdfPages() {
                    if (!this.view) return 0;
                    if (this.view.extension === "pdf") return this.view.total || 0;
                    return this.view.pdf_pages || 0;
                },

                get showingWordPages() {
                    return this.view?.extension === "docx" && this.wordLayout && !(this.view.pdf_pages > 0);
                },

                get imageZoomStyle() {
                    const baseWidth = Math.min(860, Math.max(260, (this.previewWidth || 780) - 48));
                    const widthPx = Math.max(180, Math.round(baseWidth * (this.pdfZoom / 100)));
                    return `width:${widthPx}px`;
                },

                get plainText() {
                    return (this.view?.units || []).map(unit => unit.text).join("\n");
                },

                get activePdfText() {
                    if (this.pdfPageDetail?.page === this.currentPdfPage) return this.pdfPageDetail.text;
                    if (this.position === this.currentPdfPage) return this.plainText;
                    return "";
                },

                get activePdfNotes() {
                    if (this.pdfPageDetail?.page === this.currentPdfPage) return this.pdfPageDetail.notes || [];
                    if (this.position === this.currentPdfPage) return this.view?.notes || [];
                    return [];
                },

                markdownText() {
                    const article = document.createElement("div");
                    article.append(DOMPurify.sanitize(marked.parse(this.plainText), {
                        ALLOWED_TAGS: ["p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li",
                            "pre", "code", "strong", "em", "del", "blockquote", "table", "thead", "tbody",
                            "tr", "th", "td", "hr", "br", "a"],
                        ALLOWED_ATTR: ["href"],
                        ALLOWED_URI_REGEXP: /^(?:https?|mailto):/i,
                        RETURN_DOM_FRAGMENT: true,
                    }));
                    for (const link of article.querySelectorAll("a[href]")) {
                        link.target = "_blank";
                        link.rel = "noopener noreferrer";
                    }
                    return article.innerHTML;
                },

                typeLabel,
                sizeLabel,

                status(text = "", failed = false) {
                    clearTimeout(noticeTimer);
                    this.notice = text;
                    this.failed = failed;
                    if (text && !failed && !text.endsWith("…")) noticeTimer = setTimeout(() => { this.notice = ""; }, 5000);
                },

                pageSheetStyle(pageNumber) {
                    const ratios = this.view?.pdf_page_ratios;
                    const ratio = Array.isArray(ratios) && ratios[pageNumber - 1] > 0 ? ratios[pageNumber - 1] : 1.4142;
                    const isLandscape = ratio < 0.95;
                    const maxFit = isLandscape ? 980 : 820;
                    const available = Math.max(260, (this.previewWidth || 780) - 48);
                    const baseWidth = Math.min(maxFit, available);
                    const widthPx = Math.max(160, Math.round(baseWidth * (this.pdfZoom / 100)));
                    const heightPx = Math.max(120, Math.round(widthPx * ratio));
                    return `width:${widthPx}px;height:${heightPx}px`;
                },

                setZoom(nextZoom) {
                    const clamped = Math.max(50, Math.min(200, Math.round(nextZoom)));
                    if (clamped === this.pdfZoom) return;
                    const preview = this.$refs.preview;
                    const scrollRatio = preview && preview.scrollHeight > 0 ? preview.scrollTop / preview.scrollHeight : 0;
                    this.pdfZoom = clamped;
                    this.$nextTick(() => {
                        if (preview && scrollRatio > 0) {
                            preview.scrollTop = Math.round(scrollRatio * preview.scrollHeight);
                        }
                    });
                },

                setWordLayout(showPages) {
                    this.status();
                    this.wordLayout = showPages;
                    if (showPages) {
                        this.$nextTick(() => this.setupPdfPages(this.currentPdfPage));
                    } else if (pageObserver) {
                        pageObserver.disconnect();
                        pageObserver = null;
                    }
                },

                setXlsxPages(showPages) {
                    this.status();
                    this.xlsxPages = showPages;
                    if (showPages) {
                        this.$nextTick(() => this.setupPdfPages(this.currentPdfPage));
                    } else if (pageObserver) {
                        pageObserver.disconnect();
                        pageObserver = null;
                    }
                },

                setupPdfPages(targetPage = 1) {
                    if (!this.showingPdfPages || this.disposed) return;
                    const preview = this.$refs.preview;
                    if (!preview) return;
                    const cacheKey = `${this.view.id}:${this.view.revision}:${this.view.published_revision || 0}`;
                    if (cacheKey !== pageCacheKey) {
                        this.clearPageCache();
                        pageCacheKey = cacheKey;
                    }
                    this.previewWidth = preview.clientWidth || 780;
                    if (!resizeObserver && typeof ResizeObserver === "function") {
                        resizeObserver = new ResizeObserver(entries => {
                            const width = entries[0]?.contentRect?.width;
                            if (width > 120 && Math.abs(Math.round(width) - this.previewWidth) > 2) {
                                this.previewWidth = Math.round(width);
                            }
                        });
                        resizeObserver.observe(preview);
                    }
                    if (pageObserver) pageObserver.disconnect();
                    const pageNodes = preview.querySelectorAll("[data-pdf-page]");
                    if (!pageNodes.length && this.totalPdfPages > 0) {
                        requestAnimationFrame(() => this.setupPdfPages(targetPage));
                        return;
                    }
                    pageObserver = new IntersectionObserver(entries => {
                        for (const entry of entries) {
                            if (entry.isIntersecting) {
                                const page = Number(entry.target.dataset.pdfPage);
                                if (page >= 1) this.queuePageLoad(page);
                            }
                        }
                    }, {root: preview, rootMargin: "900px 0px"});
                    for (const node of pageNodes) {
                        pageObserver.observe(node);
                    }
                    const clamped = Math.max(1, Math.min(this.totalPdfPages || 1, targetPage || 1));
                    this.currentPdfPage = clamped;
                    // The page slots take the width set above on the next tick, which moves every page.
                    this.$nextTick(() => {
                        if (cacheKey !== pageCacheKey) return;
                        if (clamped > 1) this.scrollToPage(clamped, "instant");
                        else preview.scrollTop = 0;
                    });
                    this.queuePageLoad(clamped);
                    if (clamped < this.totalPdfPages) this.queuePageLoad(clamped + 1);
                },

                queuePageLoad(pageNumber) {
                    if (!this.showingPdfPages || this.disposed) return;
                    if (pageNumber < 1 || pageNumber > this.totalPdfPages) return;
                    if (cachedPageUrls.has(pageNumber) || loadingPages.has(pageNumber)) return;
                    pendingPages.add(pageNumber);
                    this.drainPageQueue();
                },

                drainPageQueue() {
                    if (this.disposed || !this.showingPdfPages) return;
                    const {signal} = pageFetchController;
                    const snapshotKey = pageCacheKey;
                    const {id, revision, published_revision: publishedRevision = 0} = this.view;

                    while (activePageFetches < maxConcurrentPageFetches && pendingPages.size > 0) {
                        let nextPage = null;
                        let bestDistance = Infinity;
                        for (const candidate of pendingPages) {
                            const distance = Math.abs(candidate - this.currentPdfPage);
                            if (distance < bestDistance) {
                                bestDistance = distance;
                                nextPage = candidate;
                            }
                        }
                        if (nextPage === null) break;
                        pendingPages.delete(nextPage);
                        loadingPages.add(nextPage);
                        activePageFetches += 1;

                        fileResponse("preview", {
                            id,
                            page: nextPage,
                            revision,
                            published_revision: publishedRevision,
                        }, signal).then(blob => {
                            if (signal.aborted || snapshotKey !== pageCacheKey || this.disposed) return;
                            const blobUrl = URL.createObjectURL(blob);
                            cachedPageUrls.set(nextPage, blobUrl);
                            this.pageUrls = {...this.pageUrls, [nextPage]: blobUrl};
                        }).catch(error => {
                            if (!signal.aborted && snapshotKey === pageCacheKey && !this.disposed && nextPage === this.currentPdfPage) {
                                this.status(message(error), true);
                            }
                        }).finally(() => {
                            loadingPages.delete(nextPage);
                            activePageFetches = Math.max(0, activePageFetches - 1);
                            if (!signal.aborted && snapshotKey === pageCacheKey && !this.disposed) {
                                this.drainPageQueue();
                            }
                        });
                    }
                },

                scrollToPage(pageNumber, behavior = "smooth") {
                    if (!this.showingPdfPages) return;
                    const total = this.totalPdfPages;
                    if (!total) return;
                    const target = Math.max(1, Math.min(total, Math.trunc(pageNumber) || 1));
                    this.currentPdfPage = target;
                    if (this.view.extension === "pdf") {
                        this.position = target;
                        if (this.extractOpen) this.loadPdfPageDetail(target);
                    }
                    this.queuePageLoad(target);
                    if (target < total) this.queuePageLoad(target + 1);
                    if (target > 1) this.queuePageLoad(target - 1);
                    const preview = this.$refs.preview;
                    const targetEl = preview?.querySelector(`[data-pdf-page="${target}"]`);
                    if (targetEl) {
                        targetEl.scrollIntoView({block: "start", behavior});
                    }
                },

                onPreviewScroll() {
                    if (!this.showingPdfPages || scrollRaf) return;
                    scrollRaf = requestAnimationFrame(() => {
                        scrollRaf = 0;
                        const preview = this.$refs.preview;
                        if (!preview || !this.showingPdfPages) return;
                        const pages = preview.querySelectorAll("[data-pdf-page]");
                        if (!pages.length) return;
                        let nextPage = 1;
                        if (preview.scrollTop + preview.clientHeight >= preview.scrollHeight - 4) {
                            nextPage = pages.length;
                        } else {
                            const threshold = preview.getBoundingClientRect().top + Math.min(180, preview.clientHeight * 0.35);
                            let low = 0;
                            let high = pages.length - 1;
                            let activeIndex = 0;
                            while (low <= high) {
                                const mid = (low + high) >> 1;
                                if (pages[mid].getBoundingClientRect().top <= threshold) {
                                    activeIndex = mid;
                                    low = mid + 1;
                                } else {
                                    high = mid - 1;
                                }
                            }
                            nextPage = activeIndex + 1;
                        }
                        if (nextPage !== this.currentPdfPage) {
                            this.currentPdfPage = nextPage;
                            if (this.view.extension === "pdf") {
                                this.position = nextPage;
                                if (this.extractOpen) this.loadPdfPageDetail(nextPage);
                            }
                            this.queuePageLoad(nextPage);
                        }
                    });
                },

                async loadPdfPageDetail(pageNumber) {
                    if (!this.view || this.view.extension !== "pdf" || this.disposed) return;
                    if (this.pdfPageDetail?.page === pageNumber) return;
                    const request = ++this.detailRequest;
                    const {id, published_revision: publishedRevision = 0} = this.view;
                    this.loadingPageDetail = true;
                    try {
                        const result = await simpleApiFetch(url("open", {
                            id, start: pageNumber, limit: 1, published_revision: publishedRevision,
                        }));
                        if (request !== this.detailRequest || this.view?.id !== id) return;
                        this.pdfPageDetail = {
                            page: pageNumber,
                            text: (result.units || []).map(unit => unit.text).join("\n"),
                            notes: result.notes || [],
                        };
                    } catch (error) {
                        if (request === this.detailRequest) this.status(message(error), true);
                    } finally {
                        if (request === this.detailRequest) this.loadingPageDetail = false;
                    }
                },

                showLibrary() {
                    this.viewRequest++;
                    this.detailRequest++;
                    this.disconnectObservers();
                    this.clearPageCache();
                    this.view = this.matches = this.versionHistory = this.pdfPageDetail = null;
                    this.sourceEdit = null;
                    this.extractOpen = false;
                    Alpine.store("documents").requested = null;
                    this.creating = this.loadingView = false;
                },

                handleKeydown(event) {
                    const tag = event.target?.tagName;
                    const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
                    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s" && (this.creating || this.sourceEdit !== null)) {
                        event.preventDefault();
                        event.target.closest("form")?.requestSubmit();
                        return;
                    }
                    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "f" && this.view && this.sourceEdit === null) {
                        event.preventDefault();
                        this.$refs.findInput?.focus();
                        this.$refs.findInput?.select();
                        return;
                    }
                    if (typing || !this.view || this.loadingView) return;
                    if (this.showingPdfPages) {
                        if (event.key === "ArrowLeft" && this.currentPdfPage > 1) {
                            event.preventDefault();
                            this.scrollToPage(this.currentPdfPage - 1);
                        } else if (event.key === "ArrowRight" && this.currentPdfPage < this.totalPdfPages) {
                            event.preventDefault();
                            this.scrollToPage(this.currentPdfPage + 1);
                        }
                    }
                },

                onDragEnter(event) {
                    if (!event.dataTransfer?.types?.includes("Files")) return;
                    this.dragDepth += 1;
                    this.dragging = true;
                },

                onDragOver(event) {
                    if (!event.dataTransfer?.types?.includes("Files")) return;
                    event.dataTransfer.dropEffect = "copy";
                },

                onDragLeave() {
                    this.dragDepth = Math.max(0, this.dragDepth - 1);
                    if (this.dragDepth === 0) this.dragging = false;
                },

                onDrop(event) {
                    this.dragDepth = 0;
                    this.dragging = false;
                    const files = Array.from(event.dataTransfer?.files || []);
                    if (files.length) this.uploadFiles(files);
                },

                async loadLibrary(offset = 0) {
                    if (this.disposed) return;
                    const request = ++this.listRequest;
                    this.loadingList = true;
                    try {
                        const result = this.showingArtifacts
                            ? await this.fetchArtifacts(offset)
                            : await simpleApiFetch(url("list", {query: this.filter, offset, kind: this.kind, sort: this.sort}));
                        if (request !== this.listRequest) return;
                        this.documents = offset ? [...this.documents, ...result.documents] : result.documents;
                        this.nextList = result.next;
                        this.searched = this.filter.trim();
                        if (result.unindexed) {
                            this.status(`Reading new files, ${result.unindexed} left…`);
                            this.loadLibrary();
                        } else if (this.notice.startsWith("Reading new files")) {
                            this.status();
                        }
                        if (Number.isFinite(result.max_bytes) && result.max_bytes > 0) {
                            this.maxBytes = result.max_bytes;
                        }
                    } catch (error) {
                        if (request === this.listRequest) this.status(message(error), true);
                    } finally {
                        if (request === this.listRequest) this.loadingList = false;
                    }
                },

                hitPieces(text) {
                    const terms = this.searched.split(/\s+/).filter(Boolean).map(term => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
                    return terms.length ? text.split(new RegExp(`(${terms.join("|")})`, "gi")) : [text];
                },

                async openHit(file, hit) {
                    if (!this.discardEdit()) return;
                    this.sourceEdit = null;
                    const paged = file.extension === "docx" || file.extension === "pptx";
                    const fromTop = paged || (textExtensions.has(file.extension) && hit.location <= textWindowSize);
                    await this.openDocument(file.id, fromTop ? 1 : hit.location, 0);
                    if (this.view?.id !== file.id || this.failed) return;
                    this.needle = this.searched;
                    if (paged) await this.openMatch(hit.location);
                    else if (file.extension === "xlsx") this.setXlsxPages(false);
                    else if (this.view.rows && hit.location > this.view.rows.length) this.rawView = true;
                    this.$nextTick(() => this.showPassage(hit.text));
                },

                showPassage(passage) {
                    const preview = this.$refs.preview;
                    if (this.showingPdfPages || !preview) return;
                    const withoutLinks = passage.replace(/\]\([^)]*\)?/g, "]");
                    const terms = this.searched.toLowerCase().split(/\s+/);
                    const pieces = withoutLinks.split(/[^\p{L}\p{N}\s]+/u).filter(piece => terms.some(term => piece.toLowerCase().includes(term)));
                    let range = null;
                    for (const wanted of [passage, withoutLinks, ...pieces]) range ??= passageRange(preview, wanted);
                    if (!range) return;
                    if (window.Highlight) CSS.highlights.set("docs-hit", new Highlight(range));
                    for (const scroller of [preview, this.$refs.reader]) {
                        const offset = range.getBoundingClientRect().top - scroller.getBoundingClientRect().top;
                        scroller.scrollTop += offset - scroller.clientHeight / 3;
                    }
                },

                async fetchArtifacts(offset) {
                    const result = await simpleApiFetch("/api/ext/artifacts/list?" + new URLSearchParams({query: this.filter, offset}));
                    return {
                        next: result.next,
                        documents: result.artifacts.map(item => ({...item, name: item.title, extension: item.kind, artifact: true})),
                    };
                },

                async openDocument(id, start = 1, savedRevision = this.view?.id === id ? this.view.published_revision || 0 : 0) {
                    if (this.disposed) return;
                    const request = ++this.viewRequest;
                    const newSelection = this.view?.id !== id || (this.view?.published_revision || 0) !== savedRevision;
                    const previousOutline = !newSelection ? this.view?.outline : null;
                    if (!Number.isInteger(start) || start < 1) start = 1;
                    if (!newSelection && this.view.total > 0) start = Math.min(start, this.view.total);
                    this.loadingView = true;
                    this.status();
                    CSS.highlights?.delete("docs-hit");
                    try {
                        const result = await simpleApiFetch(url("open", {id, start, limit: textWindowSize, published_revision: savedRevision}));
                        if (request !== this.viewRequest) return;
                        if (!result.outline && previousOutline) {
                            result.outline = previousOutline;
                        }
                        if (newSelection) {
                            this.renaming = false;
                            this.renameDraft = "";
                            this.needle = "";
                            this.matches = this.versionHistory = this.pdfPageDetail = null;
                            this.sourceEdit = null;
                            this.extractOpen = false;
                            this.rawView = /^\s*<(?:!doctype html|html)/i.test(result.units?.[0]?.text || "");
                            this.xlsxPages = false;
                            this.pdfZoom = 100;
                            this.currentPdfPage = 1;
                            this.clearPageCache();
                        }
                        if (this.view?.id !== id) this.wordLayout = true;
                        this.position = start;
                        this.view = {...result, openRequest: request};
                        this.creating = false;
                        if (!savedRevision) savePrefs({last: id});
                        if (result.extension === "pdf") {
                            this.currentPdfPage = start;
                            this.pdfPageDetail = {
                                page: start,
                                text: (result.units || []).map(unit => unit.text).join("\n"),
                                notes: result.notes || [],
                            };
                        } else if (result.pdf_pages > 0) {
                            this.currentPdfPage = newSelection ? 1 : Math.min(this.currentPdfPage, result.pdf_pages);
                        }
                        this.$nextTick(() => {
                            if (this.$refs.preview && this.view.extension === "png") {
                                this.previewWidth = this.$refs.preview.clientWidth || 780;
                            }
                            if (this.showingPdfPages) {
                                this.setupPdfPages(this.currentPdfPage);
                            } else {
                                if (this.$refs.reader) this.$refs.reader.scrollTop = 0;
                                if (this.$refs.preview) this.$refs.preview.scrollTop = 0;
                            }
                        });
                    } catch (error) {
                        if (request === this.viewRequest) this.status(message(error), true);
                    } finally {
                        if (request === this.viewRequest) this.loadingView = false;
                    }
                },

                upload(input) {
                    const files = Array.from(input.files || []);
                    input.value = "";
                    if (files.length) this.uploadFiles(files);
                },

                async uploadFiles(files) {
                    if (!files.length || this.working) return;
                    this.working = true;
                    let saved;
                    const errors = [];
                    try {
                        for (const file of files) {
                            this.status("Uploading " + file.name + "…");
                            try {
                                const limit = this.maxBytes || defaultFileLimit;
                                if (file.size > limit) {
                                    throw Error("The maximum size is " + Math.max(1, Math.round(limit / (1024 * 1024))) + " MiB.");
                                }
                                const content = await fileBase64(file);
                                saved = await simpleApiPost(prefix + "upload", {name: file.name, content});
                            } catch (error) {
                                const reason = error instanceof SyntaxError
                                    ? "Upload rejected by server or reverse proxy (file may exceed proxy body limit)."
                                    : message(error);
                                errors.push(file.name + " · " + reason);
                            }
                        }
                        if (saved) {
                            this.filter = this.kind = "";
                            await this.loadLibrary();
                            await this.openDocument(saved.id);
                        }
                        if (errors.length) this.status(errors.join(" · "), true);
                    } finally {
                        this.working = false;
                    }
                },

                startCreate() {
                    if (!this.discardEdit()) return;
                    this.showLibrary();
                    this.draftName = "";
                    this.draftText = "";
                    this.status();
                    this.creating = true;
                },

                async createDocument() {
                    this.working = true;
                    try {
                        const created = await simpleApiPost(prefix + "create", {name: this.draftName, text: this.draftText});
                        this.filter = this.kind = "";
                        await this.loadLibrary();
                        await this.openDocument(created.id);
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                askAi(file = this.view) {
                    const chat = Alpine.store("chat");
                    if (!chat || !file) return;
                    const reference = `Document "${file.name}" (id: ${file.id}, rev: ${file.revision}): `;
                    chat.user_input = chat.user_input ? chat.user_input + "\n" + reference : reference;
                    Alpine.store("ui").closeModal();
                    setTimeout(() => {
                        const input = document.getElementById("user-input");
                        if (input) {
                            input.focus();
                            input.setSelectionRange(input.value.length, input.value.length);
                        }
                    }, 60);
                },

                async search(start = 1) {
                    const id = this.view.id;
                    const savedRevision = this.view.published_revision || 0;
                    const term = this.needle.trim();
                    if (!term || this.searching || this.working) return;
                    this.searching = true;
                    try {
                        if (term !== this.searchTerm) start = 1;
                        const result = await simpleApiFetch(url("open", {
                            id, start, query: term, limit: 12, published_revision: savedRevision,
                        }));
                        if (this.view?.id !== id || (this.view.published_revision || 0) !== savedRevision ||
                            this.needle.trim() !== term) return;
                        const previous = start > 1 ? this.matches?.units || [] : [];
                        this.matches = {next: result.next, units: [...previous, ...result.units]};
                        this.searchTerm = term;
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.searching = false;
                    }
                },

                async startSourceEdit() {
                    if (!this.view || this.working) return;
                    this.versionHistory = null;
                    this.working = true;
                    try {
                        const data = await simpleApiFetch(url("source", {id: this.view.id}));
                        if (this.view?.id === data.id) {
                            this.sourceEdit = this.sourceOriginal = data.text;
                            this.editRevision = data.revision;
                            this.status();
                        }
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async saveSourceEdit() {
                    if (!this.view || this.sourceEdit === null || this.working) return;
                    const {id} = this.view;
                    this.working = true;
                    try {
                        await simpleApiPost(prefix + "edit", {
                            id, revision: this.editRevision, action: "rewrite", location: 1, find: "", text: this.sourceEdit,
                        });
                        if (this.view?.id === id) {
                            this.sourceEdit = null;
                            this.matches = null;
                            await this.openDocument(id, 1, 0);
                            if (!this.failed) this.status("Changes saved.");
                        }
                        await this.loadLibrary();
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async openOutline(index) {
                    const item = this.view?.outline?.[index];
                    if (!item) return;
                    if (this.view.extension === "pdf") {
                        this.scrollToPage(item.location);
                        return;
                    }
                    if (this.view.extension === "xlsx") {
                        this.setXlsxPages(false);
                        await this.openDocument(this.view.id, item.location);
                        return;
                    }
                    if (this.showingOfficePdf && (item.pdf_page || this.view.extension === "pptx")) {
                        this.scrollToPage(item.pdf_page || item.location);
                        return;
                    }
                    const plainTitle = title => title.replace(/[*_`~\[\]]|\(https?:[^)]*\)/g, "").trim();
                    const heading = !this.rawView && [...this.$refs.preview.querySelectorAll("article :is(h1, h2, h3, h4, h5, h6)")]
                        .find(node => plainTitle(node.textContent).startsWith(plainTitle(item.title)));
                    if (heading && textExtensions.has(this.view.extension)) heading.scrollIntoView({block: "start", behavior: "smooth"});
                    else await this.openMatch(item.location);
                },

                async openMatch(location) {
                    if (this.view.extension === "pdf") {
                        this.scrollToPage(location);
                        return;
                    }
                    if (this.view.extension === "pptx" && this.showingOfficePdf) {
                        this.scrollToPage(location);
                        return;
                    }
                    if (this.view.extension === "xlsx") {
                        this.setXlsxPages(false);
                        await this.openDocument(this.view.id, location);
                        return;
                    }
                    if (this.view.extension === "docx" || this.view.extension === "pptx") this.setWordLayout(false);
                    await this.openDocument(this.view.id, location);
                },

                startRename() {
                    if (!this.view || this.archived || this.working) return;
                    this.renaming = true;
                    this.renameDraft = this.view.name || "";
                    this.$nextTick(() => {
                        const input = this.$refs.renameInput;
                        if (input) {
                            input.focus();
                            const dot = input.value.lastIndexOf(".");
                            input.setSelectionRange(0, dot > 0 ? dot : input.value.length);
                        }
                    });
                },

                cancelRename() {
                    this.renaming = false;
                    this.renameDraft = "";
                },

                async submitRename() {
                    if (!this.view || this.working) return;
                    const {id, name, revision} = this.view;
                    const nextName = (this.renameDraft || "").trim();
                    if (!nextName || nextName === name) {
                        this.cancelRename();
                        return;
                    }
                    this.working = true;
                    try {
                        await simpleApiPost(prefix + "rename", {id, revision, name: nextName});
                        this.renaming = false;
                        await this.openDocument(id, this.position, 0);
                        await this.loadLibrary();
                        if (!this.failed) this.status("Document renamed.");
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async renameFile(file) {
                    const nextName = prompt("Rename", file.name)?.trim();
                    if (!nextName || nextName === file.name || this.working) return;
                    this.working = true;
                    try {
                        if (file.artifact) {
                            await simpleApiPost("/api/ext/artifacts/rename", {id: file.id, revision: file.revision, title: nextName});
                        } else {
                            const renamed = await simpleApiPost(prefix + "rename", {id: file.id, revision: file.revision, name: nextName});
                            if (this.view?.id === file.id) this.view.name = renamed.name;
                        }
                        await this.loadLibrary();
                        this.status("Renamed.");
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async downloadEntry(file) {
                    if (file.artifact) {
                        await Alpine.store("artifacts").downloadOutput(file);
                        return;
                    }
                    try {
                        await downloadFile(file.id, file.name);
                    } catch (error) {
                        this.status(message(error), true);
                    }
                },

                async copyText() {
                    try {
                        await navigator.clipboard.writeText(this.plainText);
                        this.status("Text copied.");
                    } catch {
                        this.status("The browser blocked copying.", true);
                    }
                },

                async downloadSelected() {
                    if (!this.selectedIds.length || this.working) return;
                    if (this.selectedIds.length === 1) {
                        const doc = this.documents.find(item => item.id === this.selectedIds[0]);
                        if (doc) {
                            try {
                                await downloadFile(doc.id, doc.name, 0, false);
                            } catch (error) {
                                this.status(message(error), true);
                            }
                        }
                        return;
                    }
                    this.working = true;
                    this.status("Preparing ZIP archive…");
                    try {
                        const response = await fetch(prefix + "download_batch", {
                            method: "POST",
                            headers: {"Content-Type": "application/json"},
                            body: JSON.stringify({ids: this.selectedIds}),
                        });
                        if (response.headers.get("content-type")?.includes("application/json")) {
                            const payload = await response.json();
                            throw Error(payload.data ?? payload.detail ?? "Batch download failed.");
                        }
                        if (!response.ok) throw Error("Batch download failed.");
                        const blob = await response.blob();
                        const link = document.createElement("a");
                        link.href = URL.createObjectURL(blob);
                        link.download = "documents-bundle.zip";
                        link.click();
                        setTimeout(() => URL.revokeObjectURL(link.href), 5000);
                        this.status(`Downloaded ${this.selectedIds.length} documents as ZIP.`);
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async removeSelected() {
                    const count = this.selectedIds.length;
                    if (!count || this.working) return;
                    if (!confirm(`Delete ${count} selected document${count === 1 ? "" : "s"} permanently?`)) return;
                    this.working = true;
                    try {
                        const ids = [...this.selectedIds];
                        const result = await simpleApiPost(prefix + "remove_batch", {ids});
                        if (this.view && ids.includes(this.view.id)) this.showLibrary();
                        this.selectedIds = [];
                        this.selectMode = false;
                        this.lastSelectedIndex = -1;
                        await this.loadLibrary();
                        if (!this.failed) this.status(`Deleted ${result.count} document${result.count === 1 ? "" : "s"}.`);
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async toggleHistory() {
                    if (this.versionHistory) {
                        this.versionHistory = null;
                        return;
                    }
                    if (!this.view || this.working) return;
                    this.working = true;
                    try {
                        this.versionHistory = await simpleApiFetch(url("revisions", {id: this.view.id}));
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async restoreRevision(targetRevision) {
                    if (!this.view || this.working) return;
                    const {id, revision} = this.view;
                    const label = targetRevision ? "Revision " + targetRevision : "the original file";
                    if (!confirm("Restore " + label + "? The current version will be kept in version history.")) return;
                    this.working = true;
                    try {
                        await simpleApiPost(prefix + "restore", {id, revision, target_revision: targetRevision});
                        this.versionHistory = this.matches = this.pdfPageDetail = null;
                        this.sourceEdit = null;
                        this.clearPageCache();
                        await this.openDocument(id, 1, 0);
                        await this.loadLibrary();
                        if (!this.failed) this.status("Restored " + label + ".");
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },

                async download(original = false) {
                    const {id, name} = this.view;
                    try {
                        await downloadFile(id, name, original ? 0 : this.view.published_revision || 0, original);
                    } catch (error) {
                        this.status(message(error), true);
                    }
                },

                async removeFile(file) {
                    const {id, name, revision, artifact} = file;
                    const warning = artifact ? `Delete the artifact "${name}" and its saved versions?`
                        : "Remove " + name + ", its original, and its saved chat versions from Documents?";
                    if (this.working || !confirm(warning)) return;
                    this.working = true;
                    try {
                        await simpleApiPost((artifact ? "/api/ext/artifacts/" : prefix) + "remove", {id, revision});
                        if (this.view?.id === id) this.showLibrary();
                        await this.loadLibrary();
                    } catch (error) {
                        this.status(message(error), true);
                    } finally {
                        this.working = false;
                    }
                },
            };
        });
    });
    document.addEventListener("alpine:initialized", openHash);
    window.addEventListener("hashchange", openHash);
})();
