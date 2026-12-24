// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:40 +08:00 harness:Claude
/* Puts the art of the Aegis theme on the page: stone behind the chat (each chat has its own cracks), the
 * emblem on the start and login pages, a pillar beside the sidebar, and what moves on its own or with the mouse.
 * aegis_shapes_v1.js draws it, custom-aegis.css colours it and has the moves that never stop. */
(() => {
    const THEME = "custom-aegis";
    const STIR_EVERY_MS = 3800;
    // as in custom-aegis.css
    const PILLAR_WIDE = 32;
    const LOGIN_PILLAR_WIDE = 104;
    const { randomFrom, cracks, crackStarts, emblem, emblemCount, pillar, march, embers } = window.AegisShapes;
    const calm = matchMedia("(prefers-reduced-motion: reduce)");

    /* ---------- on the page ---------- */
    let on = false;
    let wanted = "";
    let stone = null;
    let stirTimer = 0;
    let drawnFor = "";

    const mayMove = () => on && !calm.matches && !document.hidden;
    const pick = list => list[Math.floor(Math.random() * list.length)];

    const VEIN_MS = 2400;
    const allVeins = () => [...stone.querySelectorAll(".aegis-veins path")];

    // a soft round window moves along the gold, one vein after the other, and shows a bright copy of it.
    // moving the line itself would redraw the page
    function runVeins(veins, wait = 0) {
        const light = stone.querySelector(".aegis-light");
        const half = light.offsetWidth / 2;
        light.getAnimations({ subtree: true }).forEach(run => run.cancel());
        veins.forEach((vein, turn) => {
            const length = vein.getTotalLength();
            const stops = Array.from({ length: 25 }, (_, i) => vein.getPointAtLength(length * i / 24));
            const run = { duration: VEIN_MS, delay: wait + turn * VEIN_MS };
            light.animate(stops.map(({ x, y }, i) => ({ transform: `translate(${x - half}px, ${y - half}px)`, opacity: i % 24 ? 1 : 0 })), run);
            light.firstElementChild.animate(stops.map(({ x, y }) => ({ transform: `translate(${half - x}px, ${half - y}px)` })), run);
        });
    }

    function shine(art) {
        const glass = art.querySelector(".aegis-shine");
        const slide = { duration: 1700, easing: "ease-in-out" };
        glass.animate([{ transform: "translateX(-110%)", opacity: 1 }, { transform: "translateX(330%)", opacity: 1 }], slide);
        glass.firstElementChild.animate([{ transform: "translateX(33%)" }, { transform: "translateX(-99%)" }], slide);
    }

    // gold on the page that a light can slide over. the ones after "::" are drawn by that pseudo element
    const GOLD = [
        [":is(.message.assistant, .pi-output-md) :is(h1, h2, h3), .message .content hr, .welcome-title, .login-card h1, .settings-modal .content-wrapper h3, .modal .header h2#title, #docs-title, .pi-page strong"],
        [".message.user:not(.pending)", "::after"],
        [".docs-empty, .pi-preview-empty, .humanizer-empty, .cal-empty, .mem-empty, .sched-empty, .pi-orbit", "::before"],
    ];

    function glint() {
        const seen = GOLD.flatMap(([selector, pseudoElement]) => [...document.querySelectorAll(selector)].filter(gold => {
            const { top, bottom, width } = gold.getBoundingClientRect();
            return width && top >= 0 && bottom <= innerHeight && gold.checkVisibility();
        }).map(gold => ({ gold, pseudoElement })));
        if (!seen.length) return;
        const { gold, pseudoElement } = pick(seen);
        gold.animate({ backgroundPosition: ["-150% 0, 0 0", "250% 0, 0 0"] }, { duration: 1300, easing: "ease-in-out", pseudoElement });
    }

    function strike(art) {
        for (const [side, turn] of [["left", -1], ["right", 1]]) art.querySelector(`.aegis-lines .aegis-${side}`).animate(
            [{ transform: "none" }, { transform: `rotate(${turn * 13}deg)`, offset: 0.45, easing: "cubic-bezier(.6, 0, 1, .6)" }, { transform: `rotate(${turn * -5}deg)`, offset: 0.66 }, { transform: "none" }],
            { duration: 760, easing: "ease-out" });
        art.querySelector(".aegis-sparks").animate(
            [{ opacity: 0, transform: "scale(.3)" }, { opacity: 1, transform: "scale(.8)", offset: 0.3 }, { opacity: 0, transform: "scale(1.7)" }],
            { duration: 420, delay: 480, easing: "ease-out" });
    }

    const layer = (className, innerHTML = "") => Object.assign(document.createElement("div"), { className, innerHTML, ariaHidden: "true" });

    let fade = null;
    function drawStone(page, chat, isStart) {
        fade?.cancel();
        fade = null;
        const { clientWidth: width, clientHeight: height } = page;
        const key = `${chat} ${isStart} ${width}x${Math.round(height / 120)}`;
        if (!width || key === drawnFor) return;
        drawnFor = key;
        stone ??= layer("aegis-stone", `<div class="aegis-smoke"></div><div class="aegis-smoke"></div><div></div><div class="aegis-light"><div></div></div><div class="aegis-torch"><div></div></div>
            <div class="aegis-embers">${embers(width < 700 ? 4 : 8)}</div><div class="aegis-embers aegis-more-embers">${embers(width < 700 ? 3 : 5)}</div><div class="aegis-march"></div>`);
        stone.classList.toggle("is-start", isStart);
        const art = cracks(width, height, crackStarts(width, randomFrom(chat), isStart), chat);
        stone.children[2].innerHTML = art.glow + art.cracks;
        stone.querySelector(".aegis-light > div").innerHTML = art.veins;
        stone.querySelector(".aegis-torch > div").innerHTML = art.plates;
        stone.querySelector(".aegis-march").innerHTML = isStart ? march(width) : "";
        if (!stone.isConnected) page.prepend(stone);
        runVeins(mayMove() ? allVeins() : [], 1700);
    }

    function newEmblem(kind) {
        const art = layer("aegis-emblem", emblem(kind));
        for (const event of ["mouseenter", "click"]) art.addEventListener(event, () => mayMove() && strike(art));
        return art;
    }

    // the plates of the stone light up round the mouse, and the emblem turns to it a little
    function followMouse(page) {
        let aim = null, at = null, frame = 0, still = 0;
        const step = () => {
            at.x += (aim.x - at.x) * 0.2;
            at.y += (aim.y - at.y) * 0.2;
            const torch = stone?.querySelector(".aegis-torch");
            if (torch) {
                const x = Math.round(at.x - torch.offsetWidth / 2), y = Math.round(at.y - torch.offsetHeight / 2);
                torch.style.transform = `translate(${x}px, ${y}px)`;
                torch.firstElementChild.style.transform = `translate(${-x}px, ${-y}px)`;
            }
            const art = page.querySelector(".aegis-emblem");
            if (art) art.style.transform = `perspective(900px) rotateX(${(0.5 - at.y / page.clientHeight) * 16}deg) rotateY(${(at.x / page.clientWidth - 0.5) * 20}deg)`;
            frame = Math.hypot(aim.x - at.x, aim.y - at.y) > 0.5 ? requestAnimationFrame(step) : 0;
        };
        page.addEventListener("pointermove", event => {
            if (event.pointerType !== "mouse" || !mayMove() || !stone) return;
            const { left, top } = page.getBoundingClientRect();
            aim = { x: event.clientX - left, y: event.clientY - top };
            at ??= { ...aim };
            frame ||= requestAnimationFrame(step);
            stone.classList.add("is-lit");
            clearTimeout(still);
            still = setTimeout(() => stone?.classList.remove("is-lit"), 2200);
        }, { passive: true });
    }

    let emblemFor = "";
    function drawEmblem() {
        const chat = Alpine.store("chat").selectedChat ?? "";
        const panel = document.querySelector(".welcome-panel");
        const icon = panel?.querySelector(".welcome-icon");
        const old = panel?.querySelector(".aegis-emblem");
        // not above a card that a module put there, like the tutorial
        if (!on || !panel || (old && emblemFor === chat) || (!icon && [...panel.children].some(child => child !== old && child.offsetHeight))) return;
        emblemFor = chat;
        old?.remove();
        panel.insertBefore(newEmblem(Math.floor(randomFrom(chat)() * emblemCount)), icon);
        // core leaves its greeting out when a module has a card here, also once that card is closed.
        // claude_theme_v6.js puts the right words in
        if (!panel.querySelector(".welcome-title")) panel.append(Object.assign(document.createElement("h2"), { className: "welcome-title aegis-greeting", textContent: "Hello there!" }));
    }
    // the page puts a new panel in whenever a chat is empty again
    const panelWatch = new MutationObserver(() => requestAnimationFrame(drawEmblem));

    function draw() {
        const chat = Alpine.store("chat");
        const id = chat.selectedChat ?? "";
        const isStart = chat.turnHistory.length === 0 && !Alpine.store("stream").turn.steps;
        if (!on) return;
        drawStone(document.getElementById("chat-window"), id, isStart);
        if (isStart) requestAnimationFrame(drawEmblem);
    }

    let wasBusy = false;
    function followReply() {
        const busy = Alpine.store("stream").state !== "idle";
        document.documentElement.classList.toggle("aegis-busy", on && busy);
        if (wasBusy && !busy && mayMove() && stone) runVeins(allVeins());
        wasBusy = busy;
    }

    function setTheme(family) {
        wanted = family;
        if (family === THEME) whenStyled(putUp);
        else if (on) takeDown();
    }

    // lines without their colours would show as thick black ones
    function whenStyled(then) {
        const link = document.querySelector(`link[href$="/${THEME}.css"]`);
        const start = () => wanted === THEME && !on && then();
        if (!link || link.sheet) start();
        else link.addEventListener("load", start, { once: true });
    }

    function takeDown() {
        on = false;
        clearInterval(stirTimer);
        panelWatch.disconnect();
        document.querySelectorAll(".aegis-stone, .aegis-emblem, .aegis-greeting, .aegis-pillar").forEach(art => art.remove());
        stone = null;
        drawnFor = "";
    }

    // now and then something gold catches the light. not during a reply, that has moves of its own
    function stirNowAndThen() {
        let turn = 0;
        stirTimer = setInterval(() => {
            if (!mayMove() || wasBusy || !stone) return;
            turn++;
            if (!stone.querySelector(".aegis-light").getAnimations().length) runVeins([pick(allVeins())]);
            if (turn % 2) setTimeout(glint, 1200);
            const art = turn % 2 && document.querySelector(".aegis-emblem");
            if (art?.offsetHeight) (turn % 4 === 1 ? shine : strike)(art);
        }, STIR_EVERY_MS);
    }

    function putUp() {
        on = true;
        document.querySelector("#sidebar .sidebar-shell")?.append(layer("aegis-pillar", pillar(PILLAR_WIDE)));
        panelWatch.observe(document.getElementById("messages"), { childList: true });
        draw();
        stirNowAndThen();
    }

    function onResize(page, redraw) {
        let resizing = 0;
        let width = 0;
        new ResizeObserver(([{ contentRect }]) => {
            clearTimeout(resizing);
            resizing = setTimeout(() => on && redraw(), 250);
            // the cracks don't fit the new width: they fade out, and grow again once it has settled
            if (width && width !== contentRect.width && mayMove() && stone) fade ??= stone.children[2].animate({ opacity: 0 }, { duration: 160, fill: "forwards" });
            width = contentRect.width;
        }).observe(page);
    }

    // login.html loads this too. that page has no stores, only the effect of the last theme
    const loginPage = document.querySelector(".login-wrapper");
    if (loginPage) {
        const drawLoginStone = () => drawStone(loginPage, "login", true);
        const putUpLogin = () => {
            on = true;
            drawLoginStone();
            loginPage.querySelector(".login-card").prepend(newEmblem(2));
            stone.after(layer("aegis-pillar", pillar(LOGIN_PILLAR_WIDE)), layer("aegis-pillar", pillar(LOGIN_PILLAR_WIDE)));
            onResize(loginPage, drawLoginStone);
            followMouse(loginPage);
            stirNowAndThen();
        };
        const lookUp = type => {
            if (type !== "aegis") return;
            wanted = THEME;
            whenStyled(putUpLogin);
        };
        lookUp(document.documentElement.dataset.themeEffect);
        window.addEventListener("theme-effect-changed", event => lookUp(event.detail?.type));
        return;
    }

    window.addEventListener("theme-changed", event => setTheme(event.detail.family));
    document.addEventListener("alpine:initialized", () => {
        setTheme(Alpine.store("theme").family);
        Alpine.effect(draw);
        Alpine.effect(followReply);
        const chatWindow = document.getElementById("chat-window");
        followMouse(chatWindow);
        onResize(chatWindow, () => drawStone(chatWindow, Alpine.store("chat").selectedChat ?? "", Boolean(stone?.classList.contains("is-start"))));
    }, { once: true });
})();
