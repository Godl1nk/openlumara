// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 09:20 +08:00 harness:Claude
/* The line under the chat while the AI works: a small animation, a word that keeps changing, and the time.
 * Drawn by templates/chat/index.html. */
(() => {
    const PHASES = {
        message_sending: "reading", message_received: "reading", processing: "reading",
        thinking: "thinking",
        calling_tools: "tools", processing_tools: "tools",
        streaming: "writing",
    };
    const CLAUDE_WORDS = {
        reading: ["Reading", "Settling in", "Warming up", "Gathering thoughts", "Finding the page"],
        thinking: ["Thinking", "Pondering", "Musing", "Noodling", "Mulling it over", "Percolating", "Puzzling",
            "Ruminating", "Cogitating", "Contemplating", "Marinating", "Connecting dots"],
        tools: ["Tinkering", "Rummaging", "Hammering away", "Assembling", "Wrangling", "Sleuthing", "Digging in"],
        writing: ["Writing", "Composing", "Scribbling", "Drafting", "Wordsmithing", "Penning"],
        waiting: ["Waiting for you"],
        done: ["Baked", "Brewed", "Cooked", "Churned", "Crunched", "Simmered", "Worked"],
    };
    const WARRIOR_WORDS = {
        reading: ["Reading", "Scouting ahead", "Unrolling the scroll", "Gathering the legion", "Reading the omens"],
        thinking: ["Thinking", "Sharpening the axes", "Consulting the oracle", "Planning the battle", "Holding council",
            "Polishing the shield", "Weighing the omens", "Drawing up the lines", "Studying the map", "Asking Athena"],
        tools: ["Forging", "Hammering away", "Raising the shields", "Sending scouts", "Storming the gates", "Breaking the siege"],
        writing: ["Writing", "Carving in stone", "Sealing the scroll", "Sounding the horn", "Dictating to the scribe"],
        waiting: ["Awaiting your orders"],
        done: ["Fought", "Marched", "Forged", "Battled", "Held the line", "Stood guard"],
    };
    const WORD_MS = 7000;
    const SHORTEST_PHASE_MS = 700;

    const line = { on: false, phase: null, word: "", seconds: 0, done: "" };
    let words = CLAUDE_WORDS;
    let shown = line;  // what the page shows; Alpine makes it reactive
    let phase = null;
    let phaseSince = 0;
    let wordSince = 0;
    let openChat = null;
    let lastState = "idle";
    let startedAt = {};
    let phaseTimer = 0;
    let secondsTimer = 0;

    const pick = list => list[Math.floor(Math.random() * list.length)];
    const secondsSince = time => Math.round((Date.now() - time) / 1000);
    const duration = seconds => seconds < 60 ? `${seconds}s` : `${Math.floor(seconds / 60)}m ${String(seconds % 60).padStart(2, "0")}s`;

    function newWord(opening) {
        const others = words[phase].filter(word => word !== line.word);
        // the plain word first, so it is clear what is going on
        shown.word = opening || !others.length ? words[phase][0] : pick(others);
        wordSince = Date.now();
    }

    function tick() {
        shown.seconds = secondsSince(startedAt[openChat]);
        if (Date.now() - wordSince >= WORD_MS) newWord();
    }

    function setPhase(next) {
        clearTimeout(phaseTimer);
        if (next === phase) return;
        // tools can start and end within a blink: let every phase be seen
        const left = phase && next ? SHORTEST_PHASE_MS - (Date.now() - phaseSince) : 0;
        if (left > 0) {
            phaseTimer = setTimeout(setPhase, left, next);
            return;
        }
        phase = next;
        phaseSince = Date.now();
        shown.phase = next;
        if (next) newWord(true);
    }

    function start(next, justSent) {
        if (justSent) startedAt[openChat] = Date.now();
        startedAt[openChat] ??= Date.now();
        shown.done = "";
        setPhase(next);
        secondsTimer ||= setInterval(tick, 1000);
        shown.seconds = secondsSince(startedAt[openChat]);
    }

    function stop(finished) {
        clearInterval(secondsTimer);
        secondsTimer = 0;
        if (finished && phase) shown.done = `${pick(words.done)} for ${duration(Math.max(1, secondsSince(startedAt[openChat])))}`;
        if (finished) delete startedAt[openChat];
        setPhase(null);
    }

    function follow() {
        const stream = Alpine.store("stream");
        const chatId = Alpine.store("chat").selectedChat;
        const asking = stream.pendingAsk || stream.pendingConfirm;
        const state = stream.state;
        const stillRunning = stream.isStreamingChat(chatId);

        if (chatId !== openChat) {
            // a message sent from the start page only gets its chat now
            if (phase && !openChat) startedAt[chatId] = startedAt[openChat];
            else {
                stop(false);
                shown.done = "";
            }
            openChat = chatId;
        }
        if (state !== "idle") {
            start(asking ? "waiting" : PHASES[state] ?? "thinking", state === "message_sending" && lastState !== state);
        } else if (!stillRunning) stop(true);
        lastState = state;
    }

    document.addEventListener("alpine:init", () => {
        shown = Alpine.reactive(line);

        Alpine.data("claudeWorking", () => ({
            line: shown,
            get visible() { return shown.on && Boolean(shown.phase || shown.done); },
            get progress() {
                const progress = shown.phase === "reading" ? Alpine.store("chat").promptprogress : null;
                return progress?.has_progress ? progress : null;
            },
            get text() {
                if (!shown.phase) return shown.done;
                if (shown.phase === "waiting") return shown.word;
                const loading = this.progress?.mode === "model_load" && this.progress.remaining_str.replace(/^\(|\)$/g, "");
                return `${loading || shown.word}…`;
            },
            get detail() {
                if (!shown.phase || shown.phase === "waiting") return "";
                if (!this.progress) return shown.seconds > 2 ? duration(shown.seconds) : "";
                const left = this.progress.show_eta ? ` · ${duration(Math.ceil(this.progress.remaining))} left` : "";
                return this.progress.percent_str + left;
            },
        }));
    });

    window.addEventListener("claude-theme", event => {
        shown.on = Boolean(event.detail.family);
        words = event.detail.family === "custom-aegis" ? WARRIOR_WORDS : CLAUDE_WORDS;
    });
    document.addEventListener("alpine:initialized", () => Alpine.effect(follow), { once: true });
})();
