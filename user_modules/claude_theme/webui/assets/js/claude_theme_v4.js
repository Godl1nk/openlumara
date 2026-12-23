// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-22 21:02 +08:00 harness:Antigravity
/* Claude Desktop theme runtime: loads editorial fonts, syncs active streaming state,
 * mounts the interactive pixel Clawd mascot on the composer, and keeps everything dormant
 * unless the custom-claude theme is active. */
(() => {
    const THEME_FAMILY = "custom-claude";
    const THEME_EFFECT = "claude";
    const PICKED_FONT_KEY = "claudeThemeFontPicked";
    const FONT_LINK_ID = "claude-theme-google-fonts";
    const FONT_HREF =
        "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700" +
        "&family=Plus+Jakarta+Sans:wght@400;500;600;700" +
        "&family=JetBrains+Mono:wght@400;500&display=swap";

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 08:10 +08:00 harness:Claude
    // Clawd is made of plain blocks (drawn in custom-claude.css), so each part moves cheaply
    const CLAWD_PARTS =
        '<div class="clawd-figure">' +
        '<i class="clawd-leg"></i>'.repeat(4) +
        '<div class="clawd-top"><i class="clawd-arm"></i><i class="clawd-arm"></i>' +
        '<div class="clawd-body"><i class="clawd-eye"></i><i class="clawd-eye"></i></div>' +
        "</div></div>";
    const CLAWD_NAP_MS = 3 * 60 * 1000;
    const CLAWD_ACT_MS = { blink: 130, glance: 1300, wave: 1300, cheer: 1200 };
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    let active = false;
    let clawdEl = null;
    let clawdListeners = null;
    let clawdIdleTimer = 0;
    let clawdActTimer = 0;
    let lastLookAt = 0;
    let lastUserSign = 0;
    let workingChat = null;
    let originalTopBar = null;
    let welcomeObserver = null;
    let originalWelcomeTitle = null;

    function isClaudeThemeActive(detail) {
        if (detail && typeof detail.family === "string") {
            return detail.family === THEME_FAMILY;
        }
        const root = document.documentElement;
        if (root.dataset.themeEffect === THEME_EFFECT) return true;
        const themeCss = document.getElementById("theme-css");
        if (themeCss?.dataset.themeFamily === THEME_FAMILY) return true;
        return window.Alpine?.store?.("theme")?.family === THEME_FAMILY;
    }

    function ensureFontsLoaded() {
        if (document.getElementById(FONT_LINK_ID)) return;
        const link = document.createElement("link");
        link.id = FONT_LINK_ID;
        link.rel = "stylesheet";
        link.href = FONT_HREF;
        document.head.appendChild(link);
    }

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 23:20 +08:00 harness:Claude
    // The theme always starts with its own fonts (custom-claude.css). A font picked in
    // Settings while it is on replaces them until another theme is chosen.
    function syncCustomFont() {
        document.documentElement.classList.toggle("claude-custom-font", localStorage.getItem(PICKED_FONT_KEY) === "1");
    }

    function rememberPickedFont(font) {
        if (active && font !== "default") localStorage.setItem(PICKED_FONT_KEY, "1");
        else localStorage.removeItem(PICKED_FONT_KEY);
        syncCustomFont();
    }

    // colours the phone's status bar like the page
    function paintTopBar() {
        const topBar = document.querySelector('meta[name="theme-color"]');
        if (!topBar) return;
        originalTopBar ??= topBar.content;
        topBar.content = active
            ? getComputedStyle(document.documentElement).getPropertyValue("--bg-primary").trim()
            : originalTopBar;
    }

    function timeGreeting() {
        const hour = new Date().getHours();
        if (hour < 5) return "Late night session";
        if (hour < 12) return "Good morning";
        if (hour < 18) return "Good afternoon";
        return "Good evening";
    }

    function updateWelcomeGreeting() {
        if (!active) return;
        const titleEl = document.querySelector(".welcome-panel .welcome-title");
        if (!titleEl) return;
        if (titleEl.dataset.claudeGreeting === "1") return;
        const current = (titleEl.textContent || "").trim();
        if (current === "Hello there!" || current === "") {
            originalWelcomeTitle = current || "Hello there!";
            titleEl.textContent = timeGreeting();
            titleEl.dataset.claudeGreeting = "1";
        }
    }

    function restoreWelcomeGreeting() {
        const titleEl = document.querySelector(".welcome-panel .welcome-title[data-claude-greeting='1']");
        if (titleEl && originalWelcomeTitle !== null) {
            titleEl.textContent = originalWelcomeTitle;
            delete titleEl.dataset.claudeGreeting;
        }
    }

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 08:10 +08:00 harness:Claude
    function clawdAct(name) {
        if (!clawdEl || reducedMotion.matches) return;
        clearTimeout(clawdActTimer);
        clawdEl.dataset.act = name;
        clawdActTimer = setTimeout(() => clawdEl?.removeAttribute("data-act"), CLAWD_ACT_MS[name]);
    }

    function clawdLook(x, y) {
        clawdEl.style.setProperty("--look-x", Math.max(-2, Math.min(2, Math.round(x))));
        clawdEl.style.setProperty("--look-y", Math.max(-1, Math.min(2, Math.round(y))));
    }

    function isWorking() {
        return document.documentElement.classList.contains("claude-is-streaming");
    }

    function clawdIdle() {
        clawdIdleTimer = setTimeout(clawdIdle, 2500 + Math.random() * 4000);
        if (!clawdEl || document.hidden) return;
        const napping = !isWorking() && Date.now() - lastUserSign > CLAWD_NAP_MS;
        clawdEl.classList.toggle("is-napping", napping);
        if (napping || clawdEl.dataset.act) return;
        const roll = isWorking() ? 1 : Math.random();
        clawdAct(roll < 0.08 ? "wave" : roll < 0.25 ? "glance" : "blink");
    }

    // his eyes follow the mouse, and drop to the text while you type
    function clawdNotice(event) {
        lastUserSign = Date.now();
        if (!clawdEl) return;
        if (clawdEl.classList.contains("is-napping")) clawdEl.classList.remove("is-napping");
        if (isWorking()) return;
        if (event.type === "input") {
            if (event.target.id === "user-input") clawdLook(-2, 2);
        } else if (event.pointerType === "mouse" && event.timeStamp - lastLookAt > 90) {
            lastLookAt = event.timeStamp;
            const box = clawdEl.getBoundingClientRect();
            clawdLook((event.clientX - box.x - box.width / 2) / 90, (event.clientY - box.y) / 90);
        }
    }

    // whole screen pixels keep his edges sharp at 125% or 150% display scale too
    function fitClawd() {
        const scale = window.devicePixelRatio || 1;
        const block = Math.round((window.innerWidth > 768 ? 3 : 2) * scale);
        clawdEl.style.setProperty("--px", `${block / scale}px`);
        clawdEl.style.setProperty("--dot", `${Math.max(1, Math.round(block / 3)) / scale}px`);
        clawdEl.style.marginRight = "";
        const right = clawdEl.getBoundingClientRect().right * scale;
        clawdEl.style.marginRight = `${(right - Math.floor(right)) / scale}px`;
    }

    function mountClawd() {
        const wrapper = document.querySelector("#chat-window #input .input-wrapper");
        if (!wrapper || document.documentElement.classList.contains("claude-no-mascot")) return;
        if (clawdEl?.parentElement === wrapper) return;
        unmountClawd();

        clawdEl = document.createElement("div");
        clawdEl.className = "claude-clawd";
        clawdEl.setAttribute("aria-hidden", "true");
        clawdEl.innerHTML = CLAWD_PARTS;
        // a click must not take the cursor out of the message box
        clawdEl.addEventListener("mousedown", event => event.preventDefault());
        clawdEl.addEventListener("click", () => clawdAct("cheer"));
        wrapper.appendChild(clawdEl);

        lastUserSign = Date.now();
        clawdListeners = new AbortController();
        for (const type of ["pointermove", "pointerdown", "input"]) {
            document.addEventListener(type, clawdNotice, { passive: true, signal: clawdListeners.signal });
        }
        window.addEventListener("resize", fitClawd, { signal: clawdListeners.signal });
        fitClawd();
        clawdIdle();
    }

    function unmountClawd() {
        clearTimeout(clawdIdleTimer);
        clearTimeout(clawdActTimer);
        clawdListeners?.abort();
        clawdEl?.remove();
        clawdEl = null;
    }

    function startDomSync() {
        updateWelcomeGreeting();
        mountClawd();
        if (welcomeObserver) return;
        const target = document.getElementById("messages");
        if (!target) return;
        welcomeObserver = new MutationObserver(() => {
            if (!active) return;
            updateWelcomeGreeting();
            if (!clawdEl || !clawdEl.isConnected) mountClawd();
        });
        welcomeObserver.observe(target, { childList: true, subtree: true });
    }

    function stopDomSync() {
        if (welcomeObserver) {
            welcomeObserver.disconnect();
            welcomeObserver = null;
        }
    }

    function syncStreamingState() {
        if (!active) {
            document.documentElement.classList.remove("claude-is-streaming");
            return;
        }
        try {
            const stream = window.Alpine?.store?.("stream");
            const chat = window.Alpine?.store?.("chat");
            const selected = chat?.selectedChat;
            const streaming = Boolean(
                (selected && stream?.isStreamingChat?.(selected)) ||
                (stream?.state && stream.state !== "idle")
            );
            document.documentElement.classList.toggle("claude-is-streaming", streaming);
            if (!streaming && workingChat && workingChat === selected) {
                lastUserSign = Date.now();
                clawdAct("cheer");
            }
            workingChat = streaming ? selected : null;
        } catch (_) {
            document.documentElement.classList.remove("claude-is-streaming");
        }
    }

    function activate() {
        active = true;
        document.documentElement.classList.add("claude-theme-active");
        ensureFontsLoaded();
        paintTopBar();
        startDomSync();
        syncStreamingState();
    }

    function deactivate() {
        if (!active) return;
        active = false;
        document.documentElement.classList.remove("claude-theme-active", "claude-is-streaming");
        stopDomSync();
        unmountClawd();
        restoreWelcomeGreeting();
        paintTopBar();
        rememberPickedFont("default");
    }

    function handleThemeChange(detail) {
        if (isClaudeThemeActive(detail)) activate();
        else deactivate();
    }

    syncCustomFont();
    document.addEventListener("change", event => {
        if (event.target.matches?.('select[name="font-family"]')) rememberPickedFont(event.target.value);
    });

    window.addEventListener("theme-changed", event => handleThemeChange(event.detail));
    window.addEventListener("theme-effect-changed", event => {
        if (event.detail?.type === THEME_EFFECT) activate();
        else if (!isClaudeThemeActive()) deactivate();
    });

    document.addEventListener("alpine:initialized", () => {
        handleThemeChange();
        if (typeof window.Alpine?.effect === "function") {
            window.Alpine.effect(() => {
                const stream = window.Alpine.store("stream");
                const chat = window.Alpine.store("chat");
                // Read reactive properties so Alpine tracks streaming changes.
                void stream?.state;
                void stream?.streamingChatIds?.length;
                void chat?.selectedChat;
                syncStreamingState();
            });
        }
    }, { once: true });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => handleThemeChange(), { once: true });
    } else {
        handleThemeChange();
    }
})();
