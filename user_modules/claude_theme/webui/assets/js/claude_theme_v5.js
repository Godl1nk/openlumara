// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-22 21:02 +08:00 harness:Antigravity
/* Claude Desktop theme runtime: loads its fonts, sets the greeting and the phone's top bar, and tells
 * claude_working_v1.js when the theme is on ("claude-theme"). */
(() => {
    const THEME_FAMILY = "custom-claude";
    const THEME_EFFECT = "claude";
    const PICKED_FONT_KEY = "claudeThemeFontPicked";
    const FONT_LINK_ID = "claude-theme-google-fonts";
    const FONT_HREF =
        "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700" +
        "&family=Plus+Jakarta+Sans:wght@400;500;600;700" +
        "&family=JetBrains+Mono:wght@400;500&display=swap";

    let active = false;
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

    function startDomSync() {
        updateWelcomeGreeting();
        if (welcomeObserver) return;
        const target = document.getElementById("messages");
        if (!target) return;
        welcomeObserver = new MutationObserver(updateWelcomeGreeting);
        welcomeObserver.observe(target, { childList: true, subtree: true });
    }

    function stopDomSync() {
        if (welcomeObserver) {
            welcomeObserver.disconnect();
            welcomeObserver = null;
        }
    }

    function tellWorkingLine() {
        document.documentElement.classList.toggle("claude-theme-active", active);
        window.dispatchEvent(new CustomEvent("claude-theme", { detail: { active } }));
    }

    function activate() {
        active = true;
        ensureFontsLoaded();
        paintTopBar();
        startDomSync();
        tellWorkingLine();
    }

    function deactivate() {
        if (!active) return;
        active = false;
        stopDomSync();
        tellWorkingLine();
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

    document.addEventListener("alpine:initialized", () => handleThemeChange(), { once: true });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => handleThemeChange(), { once: true });
    } else {
        handleThemeChange();
    }
})();
