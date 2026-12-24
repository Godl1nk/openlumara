// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-22 21:02 +08:00 harness:Antigravity
/* Runtime of the Claude Desktop theme and of Aegis, which is built on it: loads the fonts, sets the greeting
 * and the phone's top bar, and tells claude_working_v2.js which of them is on ("claude-theme"). */
(() => {
    // greetings: night, morning, afternoon, evening
    const THEMES = {
        "custom-claude": {
            effect: "claude",
            fonts: "family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700" +
                "&family=Plus+Jakarta+Sans:wght@400;500;600;700",
            greetings: [["Late night session"], ["Good morning"], ["Good afternoon"], ["Good evening"]],
        },
        "custom-aegis": {
            effect: "aegis",
            fonts: "family=Cinzel:wght@400..700&family=Marcellus&family=Commissioner:wght@400..700",
            greetings: [["The night watch", "Hold the night"], ["Good morning", "Rise, warrior"], ["Good afternoon", "Shields up"],
                ["Good evening", "By the campfire"]],
        },
    };
    const PICKED_FONT_KEY = "claudeThemeFontPicked";

    let active = null;
    let originalTopBar = null;
    let welcomeObserver = null;
    let originalWelcomeTitle = null;

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 20:30 +08:00 harness:Claude
    function currentTheme(detail) {
        if (typeof detail?.family === "string") return detail.family in THEMES ? detail.family : null;
        const effect = document.documentElement.dataset.themeEffect;
        const family = document.getElementById("theme-css")?.dataset.themeFamily ?? window.Alpine?.store?.("theme")?.family;
        return Object.keys(THEMES).find(name => name === family || THEMES[name].effect === effect) ?? null;
    }

    function ensureFontsLoaded() {
        const id = `${active}-google-fonts`;
        if (document.getElementById(id)) return;
        document.head.append(Object.assign(document.createElement("link"), {
            id,
            rel: "stylesheet",
            href: `https://fonts.googleapis.com/css2?${THEMES[active].fonts}&family=JetBrains+Mono:wght@400;500&display=swap`,
        }));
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
        const choices = THEMES[active].greetings[hour < 5 ? 0 : hour < 12 ? 1 : hour < 18 ? 2 : 3];
        return choices[Math.floor(Math.random() * choices.length)];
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
        document.documentElement.classList.toggle("claude-theme-active", Boolean(active));
        window.dispatchEvent(new CustomEvent("claude-theme", { detail: { family: active } }));
    }

    function activate(family) {
        if (active && active !== family) deactivate();
        active = family;
        ensureFontsLoaded();
        paintTopBar();
        startDomSync();
        tellWorkingLine();
    }

    function deactivate() {
        if (!active) return;
        active = null;
        stopDomSync();
        tellWorkingLine();
        restoreWelcomeGreeting();
        paintTopBar();
        rememberPickedFont("default");
    }

    function handleThemeChange(detail) {
        const family = currentTheme(detail);
        if (family) activate(family);
        else deactivate();
    }

    syncCustomFont();
    document.addEventListener("change", event => {
        if (event.target.matches?.('select[name="font-family"]')) rememberPickedFont(event.target.value);
    });

    window.addEventListener("theme-changed", event => handleThemeChange(event.detail));
    window.addEventListener("theme-effect-changed", event => {
        const family = Object.keys(THEMES).find(name => THEMES[name].effect === event.detail?.type);
        if (family) activate(family);
        else if (!currentTheme()) deactivate();
    });

    document.addEventListener("alpine:initialized", () => handleThemeChange(), { once: true });

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", () => handleThemeChange(), { once: true });
    } else {
        handleThemeChange();
    }
})();
