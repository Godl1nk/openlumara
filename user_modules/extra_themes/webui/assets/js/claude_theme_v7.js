// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:10 +08:00 harness:Claude
/* What the Claude Desktop theme, and Aegis which is built on it, need besides styles: their fonts, the greeting
 * and the colour of the phone's top bar. Tells claude_working_v3.js which of them is on ("claude-theme"). */
(() => {
    // by the effect in the theme's JSON; greetings for night, morning, afternoon and evening
    const THEMES = {
        claude: {
            fonts: "family=Newsreader:ital,opsz,wght@0,6..72,400..700;1,6..72,400..700&family=Plus+Jakarta+Sans:wght@400;500;600;700",
            greetings: [["Late night session"], ["Good morning"], ["Good afternoon"], ["Good evening"]],
        },
        aegis: {
            fonts: "family=Cinzel:wght@400..700&family=Marcellus&family=Commissioner:wght@400..700",
            greetings: [["The night watch", "Hold the night"], ["Good morning", "Rise, warrior"], ["Good afternoon", "Shields up"],
                ["Good evening", "By the campfire"]],
        },
    };
    const CORE_GREETING = "Hello there!";
    const PICKED_FONT_KEY = "claudeThemeFontPicked";
    const root = document.documentElement;

    let active = null;
    let plainTopBar = "";

    function loadFonts() {
        const id = `${active}-google-fonts`;
        if (document.getElementById(id)) return;
        document.head.append(Object.assign(document.createElement("link"), {
            id, rel: "stylesheet",
            href: `https://fonts.googleapis.com/css2?${THEMES[active].fonts}&family=JetBrains+Mono:wght@400;500&display=swap`,
        }));
    }

    // The theme starts with its own fonts (custom-claude.css). A font picked in the settings
    // while it is on replaces them until another theme is chosen.
    function setPickedFont(picked) {
        if (picked) localStorage.setItem(PICKED_FONT_KEY, "1");
        else localStorage.removeItem(PICKED_FONT_KEY);
        root.classList.toggle("claude-custom-font", picked);
    }

    // colours the phone's status bar like the page
    function paintTopBar() {
        const topBar = document.querySelector('meta[name="theme-color"]');
        if (!topBar) return;
        plainTopBar ||= topBar.content;
        topBar.content = active ? getComputedStyle(root).getPropertyValue("--bg-primary").trim() : plainTopBar;
    }

    function greet() {
        const title = document.querySelector(".welcome-title");
        if (!active || title?.textContent !== CORE_GREETING) return;
        const hour = new Date().getHours();
        const greetings = THEMES[active].greetings[hour < 5 ? 0 : hour < 12 ? 1 : hour < 18 ? 2 : 3];
        title.textContent = greetings[Math.floor(Math.random() * greetings.length)];
    }
    // the page puts a new start panel in whenever a chat is empty again
    const newPanel = new MutationObserver(greet);

    function show(effect) {
        const theme = effect in THEMES ? effect : null;
        if (theme !== active) {
            const title = document.querySelector(".welcome-title");
            if (title && active) title.textContent = CORE_GREETING;
            if (active && !theme) setPickedFont(false);
            active = theme;
            root.classList.toggle("claude-theme-active", Boolean(active));
            dispatchEvent(new CustomEvent("claude-theme", { detail: active }));
            newPanel.disconnect();
            const messages = document.getElementById("messages");
            if (active) loadFonts();
            if (active && messages) newPanel.observe(messages, { childList: true });
            greet();
        }
        paintTopBar();  // light and dark differ
    }

    root.classList.toggle("claude-custom-font", localStorage.getItem(PICKED_FONT_KEY) === "1");
    document.addEventListener("change", ({ target }) => {
        if (active && target.matches('select[name="font-family"]')) setPickedFont(target.value !== "default");
    });
    // theme_effects_v2.js sends this for every change of theme, the login page once
    addEventListener("theme-effect-changed", ({ detail }) => show(detail?.type));
    addEventListener("claude-greet", greet);
})();
