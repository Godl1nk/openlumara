// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-26 11:55 +08:00 harness:Antigravity
(function () {
    function normalizeTables(root) {
        for (const table of root.querySelectorAll("table")) {
            if (table.style.float) {
                table.style.float = "none";
                table.style.marginLeft = "auto";
                table.style.marginRight = "auto";
            }
            if (getComputedStyle(table).borderCollapse === "separate") {
                table.style.borderCollapse = "collapse";
                table.style.borderSpacing = "0";
            }
        }
        for (const element of root.querySelectorAll("table, td, th")) {
            const computed = getComputedStyle(element);
            for (const side of ["Top", "Right", "Bottom", "Left"]) {
                const style = computed["border" + side + "Style"];
                if (!style || style === "none" || style === "hidden") continue;
                if (style === "inset" || style === "outset" || style === "groove" || style === "ridge") {
                    element.style["border" + side + "Style"] = "solid";
                }
                const width = parseFloat(computed["border" + side + "Width"]);
                if (width > 0 && width < 1) {
                    element.style["border" + side + "Width"] = "1px";
                }
                if (computed["border" + side + "Color"] === "rgb(217, 217, 217)") {
                    element.style["border" + side + "Color"] = "#94a3b8";
                }
            }
        }
    }

    async function render(event) {
        if (event.source !== parent || event.data?.type !== "documents-word-open" ||
            !(event.data.bytes instanceof ArrayBuffer)) return;
        window.removeEventListener("message", render);
        const pages = document.getElementById("pages");
        let ok = false;
        try {
            await window.docx.renderAsync(event.data.bytes, pages, undefined, {
                className: "docs-paper",
                breakPages: true,
                experimental: true,
                ignoreLastRenderedPageBreak: false,
                renderAltChunks: false,
                useBase64URL: true,
            });
            const wrapper = pages.querySelector(".docs-paper-wrapper");
            if (!wrapper) throw Error("No pages rendered");
            const sections = [...wrapper.querySelectorAll(":scope > section")];
            for (const link of pages.querySelectorAll("a[href]")) link.removeAttribute("href");
            normalizeTables(pages);

            let lastClientWidth = 0;
            const fit = () => {
                lastClientWidth = document.documentElement.clientWidth;
                const available = Math.max(240, lastClientWidth - 28);
                for (const page of sections) {
                    page.style.zoom = "1";
                    const pageWidth = Math.max(1, page.offsetWidth);
                    page.style.zoom = String(Math.min(1, available / pageWidth));
                }
            };

            let pendingFrame = 0;
            const scheduleFit = () => {
                if (pendingFrame) return;
                pendingFrame = requestAnimationFrame(() => {
                    pendingFrame = 0;
                    fit();
                });
            };
            window.addEventListener("resize", scheduleFit);
            if (typeof ResizeObserver === "function") {
                new ResizeObserver(() => {
                    if (document.documentElement.clientWidth !== lastClientWidth) scheduleFit();
                }).observe(document.documentElement);
            }
            fit();
            scheduleFit();
            ok = sections.length > 0;
        } catch {
            pages.replaceChildren();
        }
        parent.postMessage({type: "documents-word-rendered", ok}, event.origin);
    }
    window.addEventListener("message", render);
    parent.postMessage({
        type: "documents-word-ready",
        ok: typeof window.docx?.renderAsync === "function" && typeof window.JSZip?.loadAsync === "function",
    }, "*");
})();
