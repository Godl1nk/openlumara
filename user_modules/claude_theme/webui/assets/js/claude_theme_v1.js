// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-22 21:02 +08:00 harness:Antigravity
/* Claude Desktop theme runtime: loads editorial fonts, syncs active streaming state,
 * mounts the interactive pixel Clawd mascot on the composer, and keeps everything dormant
 * unless the custom-claude theme is active. */
(() => {
    const THEME_FAMILY = "custom-claude";
    const THEME_EFFECT = "claude";
    const FONT_LINK_ID = "claude-theme-google-fonts";
    const FONT_HREF =
        "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..500;1,6..72,400" +
        "&family=Plus+Jakarta+Sans:wght@400;500;600;700" +
        "&family=JetBrains+Mono:wght@400;500&display=swap";
    const CLAUDE_SANS = "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
    const CLAUDE_SERIF = "'Newsreader', 'Iowan Old Style', Georgia, 'Times New Roman', serif";

    // Pixel Clawd mascot SVG (terracotta silhouette perched on the composer card)
    const CLAWD_SVG =
        '<svg viewBox="0 0 13 9" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
        '<rect x="2" y="1" width="9" height="6" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="0" y="3" width="2" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="11" y="3" width="2" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="2" y="7" width="1" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="4" y="7" width="1" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="8" y="7" width="1" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<rect x="10" y="7" width="1" height="2" fill="var(--claude-clay, #d97757)"/>' +
        '<g class="clawd-eyes">' +
        '<rect x="4" y="3" width="1" height="1.4" fill="var(--bg-primary, #262624)"/>' +
        '<rect x="8" y="3" width="1" height="1.4" fill="var(--bg-primary, #262624)"/>' +
        '</g>' +
        '</svg>';

    let active = false;
    let clawdEl = null;
    let savedFontPrimary = null;
    let savedFontDisplay = null;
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

    function applyDefaultTypography() {
        const root = document.documentElement;
        const userFont = localStorage.getItem("fontFamily");
        if (!userFont || userFont === "default") {
            if (savedFontPrimary === null) {
                savedFontPrimary = root.style.getPropertyValue("--font-primary");
            }
            if (savedFontDisplay === null) {
                savedFontDisplay = root.style.getPropertyValue("--font-display");
            }
            root.style.setProperty("--font-primary", CLAUDE_SANS);
            root.style.setProperty("--font-display", CLAUDE_SERIF);
        }
    }

    function restoreDefaultTypography() {
        const root = document.documentElement;
        if (savedFontPrimary !== null) {
            if (savedFontPrimary) root.style.setProperty("--font-primary", savedFontPrimary);
            else root.style.removeProperty("--font-primary");
            savedFontPrimary = null;
        }
        if (savedFontDisplay !== null) {
            if (savedFontDisplay) root.style.setProperty("--font-display", savedFontDisplay);
            else root.style.removeProperty("--font-display");
            savedFontDisplay = null;
        }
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

    function mountClawd() {
        const wrapper = document.querySelector("#chat-window #input .input-wrapper");
        if (!wrapper) return false;
        if (clawdEl && clawdEl.parentElement === wrapper) return true;
        if (clawdEl) clawdEl.remove();

        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "claude-clawd";
        btn.title = "Clawd";
        btn.setAttribute("aria-label", "Clawd mascot");
        btn.innerHTML = CLAWD_SVG;
        btn.addEventListener("click", () => {
            btn.classList.remove("is-tickled");
            void btn.offsetWidth;
            btn.classList.add("is-tickled");
        });
        btn.addEventListener("animationend", event => {
            if (event.animationName === "claude-clawd-hop") {
                btn.classList.remove("is-tickled");
            }
        });
        wrapper.appendChild(btn);
        clawdEl = btn;
        return true;
    }

    function unmountClawd() {
        if (clawdEl) {
            clawdEl.remove();
            clawdEl = null;
        }
    }

    function startDomSync() {
        updateWelcomeGreeting();
        mountClawd();
        if (welcomeObserver) return;
        const messagesEl = document.getElementById("messages");
        const target = messagesEl || document.body;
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
        } catch (_) {
            document.documentElement.classList.remove("claude-is-streaming");
        }
    }

    function activate() {
        active = true;
        document.documentElement.classList.add("claude-theme-active");
        ensureFontsLoaded();
        applyDefaultTypography();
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
        restoreDefaultTypography();
    }

    function handleThemeChange(detail) {
        if (isClaudeThemeActive(detail)) activate();
        else deactivate();
    }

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
