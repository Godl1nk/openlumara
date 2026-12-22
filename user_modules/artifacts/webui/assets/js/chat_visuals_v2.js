// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:40 +08:00 harness:Claude
/* Draws ```mermaid blocks in chat, and gives HTML previews local copies of the
 * common libraries AI-written pages load from CDNs, which the site's CSP blocks. */
(() => {
    const vendor = location.origin + "/ext-assets/artifacts/vendor/";
    const mermaidFile = "mermaid-11.4.1.min.js";
    const libraries = [
        {global: "THREE", file: "three-0.188.0.min.js", bare: /^three(\/|$)/, remote: /\/three(?:\.js)?(?:[@/?]|$)|threejs\.org/i},
        {global: "Chart", file: "chart-4.6.3.min.js", bare: /^chart\.js(\/|$)/, remote: /\/chart\.js(?:[@/?]|$)/i,
            after: "Chart.registerables=[]"},
        {global: "d3", file: "d3-7.9.2.min.js", bare: /^d3$/, remote: /\/d3(?:[@/?]|$)|d3js\.org/i},
        {global: "tailwind", file: "tailwind-4.3.5.min.js", bare: /^@tailwindcss\/browser$/,
            remote: /cdn\.tailwindcss\.com|@tailwindcss\/browser/i, after: "window.tailwind={}"},
        {global: "mermaid", file: mermaidFile, bare: /^mermaid$/, remote: /\/mermaid(?:[@/?]|$)/i},
    ];
    const findLibrary = source => {
        const isRemote = /^(?:https?:)?\/\//i.test(source);
        return libraries.find(library => (isRemote ? library.remote : library.bare).test(source));
    };

    window.localizeLibraries = html => {
        const needed = new Set();
        const local = (source, original, replacement) => {
            const library = findLibrary(source);
            if (!library) return original;
            needed.add(library);
            return replacement(library);
        };
        // Sandboxed frames cannot import our files as modules, so imports read the script's global instead.
        const localizeImports = code => code
            .replace(/\bimport\s+(?:([\w$]+)\s*(?:,\s*)?)?(?:\*\s*as\s+([\w$]+)\s*|\{([^}]*)\}\s*)?from\s*(["'])([^"']+)\4\s*;?/g,
                (original, defaultName, everything, names, _quote, source) => local(source, original, library => [
                    ...[defaultName, everything].filter(Boolean).map(name => `const ${name} = globalThis.${library.global};`),
                    ...(names ? [`const {${names.replace(/\s+as\s+/g, ": ")}} = globalThis.${library.global};`] : []),
                ].join(" ")))
            .replace(/\bimport\s*(["'])([^"']+)\1\s*;?/g, (original, _quote, source) => local(source, original, () => ""));

        const page = html
            .replace(/<script\b[^>]*?\bsrc\s*=\s*(["'])(.*?)\1[^>]*>\s*<\/script>/gi,
                (original, _quote, source) => local(source, original, () => ""))
            .replace(/(<script\b[^>]*\btype\s*=\s*["']?module\b[^>]*>)([\s\S]*?)(<\/script>)/gi,
                (_original, open, code, close) => open + localizeImports(code) + close);
        if (!needed.size) return html;

        const scripts = [...needed].map(({file, after}) =>
            `<script src="${vendor}${file}"></script>` + (after ? `<script>${after}</script>` : "")).join("");
        const doctype = /^\s*<!DOCTYPE[^>]*>/i.exec(page)?.[0] ?? "";
        return doctype + scripts + page.slice(doctype.length);
    };

    // The diagram source is AI-written, so it is drawn in an isolated frame and shown as an image, which cannot run code.
    const drawingFrame = `<!doctype html><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src ${vendor}${mermaidFile} 'unsafe-inline'; style-src 'unsafe-inline'">
<script src="${vendor}${mermaidFile}"></script>
<script>
let queue = Promise.resolve();
async function draw({id, source, dark}) {
    try {
        mermaid.initialize({startOnLoad: false, securityLevel: "strict", suppressErrorRendering: true, htmlLabels: false,
            flowchart: {htmlLabels: false}, theme: dark ? "dark" : "default"});
        const {svg} = await mermaid.render("diagram" + id, source);
        const holder = document.createElement("div");
        holder.innerHTML = svg;
        document.body.append(holder);
        const drawing = holder.firstElementChild, {width, height} = drawing.viewBox.baseVal;
        drawing.setAttribute("width", width);
        drawing.setAttribute("height", height);
        drawing.style.maxWidth = "none";
        drawing.style.background = dark ? "#17181c" : "#fff";
        parent.postMessage({id, svg: new XMLSerializer().serializeToString(drawing), width, height}, "*");
        holder.remove();
    } catch {
        parent.postMessage({id}, "*");
    }
}
addEventListener("message", event => { queue = queue.then(() => draw(event.data)); });
// An isolated frame starts at 0x0, where text measures as nothing and Mermaid fails.
const announce = () => innerWidth ? parent.postMessage({ready: true}, "*") : setTimeout(announce, 20);
announce();
</script>`;
    const drawLimitMs = 20000;
    const settleMs = 350;
    const maxDrawings = 80;
    const drawings = new Map();
    const waiting = new Map();
    let frame = null;
    let frameReady = null;
    let nextId = 0;
    let settleTimer = 0;
    let unsettled = new Set();

    function closeFrame() {
        frame?.remove();
        frame = frameReady = null;
        for (const finish of waiting.values()) finish(null);
        waiting.clear();
    }

    function openFrame() {
        frameReady ??= new Promise(resolve => {
            frame = document.createElement("iframe");
            frame.setAttribute("sandbox", "allow-scripts");
            frame.className = "art-drawing-frame";
            frame.tabIndex = -1;
            frame.ariaHidden = "true";
            frame.srcdoc = drawingFrame;
            waiting.set("ready", resolve);
            document.body.append(frame);
        });
        return frameReady;
    }

    window.addEventListener("message", event => {
        if (!frame || event.source !== frame.contentWindow) return;
        const key = event.data?.ready ? "ready" : event.data?.id;
        waiting.get(key)?.(event.data);
        waiting.delete(key);
    });

    async function draw(source, dark) {
        const limit = setTimeout(closeFrame, drawLimitMs);
        try {
            if (!await openFrame()) return null;
            const id = ++nextId;
            const result = await new Promise(resolve => {
                waiting.set(id, resolve);
                frame.contentWindow.postMessage({id, source, dark}, "*");
            });
            return result?.svg ? result : null;
        } finally {
            clearTimeout(limit);
        }
    }

    function showDrawing(pre, drawing) {
        const image = document.createElement("img");
        image.className = "art-diagram";
        image.alt = "Diagram";
        image.width = Math.ceil(drawing.width);
        image.height = Math.ceil(drawing.height);
        image.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(drawing.svg);
        const toggle = document.createElement("button");
        toggle.type = "button";
        toggle.className = "art-diagram-toggle";
        toggle.textContent = "Code";
        toggle.addEventListener("click", () => {
            toggle.textContent = pre.classList.toggle("art-diagram-code") ? "Diagram" : "Code";
        });
        pre.classList.add("art-diagram-block");
        pre.querySelector(".code-actions")?.prepend(toggle);
        pre.append(image);
    }

    const isDark = () => Alpine.store("theme")?.mode !== "light";
    const drawingKey = (code, dark) => (dark ? "dark " : "light ") + code.textContent;

    function decorate() {
        const blocks = document.getElementsByClassName("language-mermaid");
        if (!blocks.length || !window.Alpine?.store) return;
        const dark = isDark();
        for (const code of blocks) {
            const pre = code.parentElement;
            if (pre?.tagName !== "PRE" || pre.classList.contains("art-diagram-block")) continue;
            const key = drawingKey(code, dark);
            if (!drawings.has(key)) settleTimer ||= setTimeout(drawSettled, settleMs);
            else if (drawings.get(key)) showDrawing(pre, drawings.get(key));
        }
    }

    // A block still being written changes between two looks, so only unchanged ones are drawn.
    function drawSettled() {
        settleTimer = 0;
        if (document.hidden) return;
        const dark = isDark();
        const seen = new Set();
        for (const code of document.getElementsByClassName("language-mermaid")) {
            const key = drawingKey(code, dark);
            if (drawings.has(key) || !code.textContent.trim()) continue;
            if (!unsettled.has(key)) {
                seen.add(key);
                continue;
            }
            drawings.set(key, null);
            if (drawings.size > maxDrawings) drawings.delete(drawings.keys().next().value);
            draw(code.textContent, dark).then(drawing => {
                drawings.set(key, drawing);
                decorate();
            });
        }
        unsettled = seen;
        if (seen.size) settleTimer = setTimeout(drawSettled, settleMs);
    }

    window.addEventListener("theme-changed", () => {
        for (const pre of document.querySelectorAll(".art-diagram-block")) {
            pre.classList.remove("art-diagram-block", "art-diagram-code");
            pre.querySelectorAll(".art-diagram, .art-diagram-toggle").forEach(node => node.remove());
        }
        decorate();
    });

    document.addEventListener("alpine:initialized", () => {
        const preview = Alpine.store("htmlPreview");
        if (preview) {
            const show = preview.show;
            preview.show = function (code) { show.call(this, window.localizeLibraries(code)); };
        }
        document.addEventListener("visibilitychange", decorate);
        new MutationObserver(decorate).observe(document.body, {childList: true, subtree: true});
        decorate();
    });
})();
