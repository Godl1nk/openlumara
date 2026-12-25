// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 20:55 +08:00 harness:Claude
/* Brings one puppet to a floor, such as the message box: where it stands, what it does and says, and
 * how you can play with it. cast_v2.js picks who it is. Its looks and character are in js/puppets/ and
 * css/puppets/, what it holds and wears in props_v2.js. README.md explains how to add one.
 * The stylesheets draw what is set here:
 *   data-act    one move (hop, wave, being held..), wins over a job
 *   data-job    what the AI is busy with, else "mail" for a reply you have not seen, else "nap"
 *   data-walk   left, right, up or down
 *   data-hang   hanging by its hands
 *   data-prop   what it holds
 * window.dispatchEvent(new CustomEvent("puppet-do", { detail: "eat pizza" })) makes it do any move.
 * A preview plays by itself: it does not follow the AI, and changes nothing for the one on the box.
 * settings: { roams, talks }; findFloor: gives the element it stands on; call: brings another one by name */
function bringPuppet(firstName, { settings, findFloor, call, preview = false }) {
    const PHASES = {
        message_sending: "reading", message_received: "reading", processing: "reading",
        thinking: "thinking",
        calling_tools: "tools", processing_tools: "tools",
        streaming: "writing",
    };
    const SHORTEST_PHASE_MS = 700;
    const AWAKE_MS = 3 * 60 * 1000;
    const NAP_MS = 45 * 1000;
    const TRIP_GAP_MS = 30 * 1000;
    const TRIP_DUE_MS = 70 * 1000;
    const WALK_MS = 75;  // per block
    const RUN_MS = 24;
    const HOME_KEY = "puppetHome";
    const OUTFIT_KEY = "puppetOutfit";
    const HOME_RIGHT = 24;

    const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
    const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
    const pick = list => list[Math.floor(Math.random() * list.length)];
    const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
    const between = (low, high) => low + Math.random() * (high - low);

    let puppet = null;          // the one on the box, see js/puppets/
    let body = null;
    let bubble = null;
    let block = 3;              // one of its blocks, in px
    let spot = { x: 0, y: 0 };  // px from the right end of the box; y is 0 on the box, negative above it
    let turn = 0;               // number of the newest run of moves; older ones stop when it changes
    let busy = false;
    let flight = null;          // while in the air, which nothing interrupts
    let phase = null;
    let mail = null;            // { chatId, title } of a reply you have not seen
    let napping = false;
    let napEnds = 0;
    let grip = null;            // where the pointer took hold of it
    let pointer = null;         // where the mouse or a finger was last seen
    let lastSign = 0;
    let lastTyped = 0;
    let lastTrip = 0;
    let lastSaid = 0;

    const gone = new AbortController();  // stops all it listens to
    const kept = {
        [HOME_KEY]: preview ? 0.5 : Number(localStorage.getItem(HOME_KEY)) || 0,
        [OUTFIT_KEY]: localStorage.getItem(OUTFIT_KEY) ?? "",
    };

    function keep(key, value) {
        kept[key] = value;
        if (!preview) localStorage.setItem(key, value);
    }

    /* ---------- one move at a time ---------- */

    // what goes with a move or a job; one of a list is picked each time
    const HOLDS = {
        reading: "book", tools: "hammer", writing: "laptop", mail: "letter", nap: "bed", doze: "bed",
        sip: "mug", munch: ["cookie", "pizza", "melon"], angle: "rod", trophy: ["fish", "fish", "boot", "star"],
        blow: "wand", skate: "skateboard",
    };
    const WEARS = { tools: "hardhat", nap: "nightcap", doze: "nightcap" };
    // the same with what is different for this puppet, see choose()
    let holds, wears, moves;

    // a block with its five visible sides: front, right, left, top, back
    function box([x, y, z, width, height, depth, colour, name = ""], extraName = "", front = "") {
        return `<i class="voxel ${name} ${extraName}" style="--x:${x};--y:${y};--z:${z};--w:${width};--h:${height};--d:${depth};--c:${colour}">` +
            `<b>${front}</b><b></b><b></b><b></b><b></b></i>`;
    }

    const model = name => (puppet.props?.[name] ?? window.puppetProps[name] ?? []).map(part => box(part)).join("");

    let dressedFor = null;

    function dress(thing) {
        const doing = body.dataset.act ?? body.dataset.job ?? "";
        if (doing === dressedFor) return;
        dressedFor = doing;
        const held = thing || pick([holds[doing] ?? ""].flat());
        const worn = wears[doing] ?? kept[OUTFIT_KEY];
        if (held !== (body.dataset.prop ?? "")) {
            body.querySelector(".puppet-prop").innerHTML = model(held);
            if (held) body.dataset.prop = held;
            else delete body.dataset.prop;
        }
        const head = body.querySelector(".puppet-head");
        if (head.dataset.worn !== worn) {
            head.dataset.worn = worn;
            head.innerHTML = model(worn);
        }
    }

    let afterExit = null;  // what comes once it has ducked away; nothing may interrupt that

    // does the steps one after another, until another run begins
    async function run(...steps) {
        if (afterExit) return;
        const mine = ++turn;
        busy = true;
        await flight;
        if (mine !== turn) return;
        stopWalking();
        rest();
        for (const step of steps) {
            if (!calm.matches) await step();
            if (mine !== turn) return;
        }
        busy = false;
        rest();
    }

    function rest() {
        delete body.dataset.act;
        body.removeAttribute("data-hang");
        showJob();
    }

    function showJob() {
        if (body.dataset.act) return;
        const job = phase ?? (mail ? "mail" : napping ? "nap" : null);
        if (job && (!body.dataset.walk || job === "thinking")) body.dataset.job = job;
        else delete body.dataset.job;
        dress();
    }

    function setAct(name, thing) {
        delete body.dataset.job;
        delete body.dataset.act;
        void body.offsetWidth;  // lets the same move start again
        body.dataset.act = name;
        dress(thing);
    }

    async function pose(move, thing) {
        const mine = turn;
        setAct(move, thing);
        await (moves[move] ? wait(moves[move]) : new Promise(() => {}));
        if (mine !== turn) return;
        delete body.dataset.act;
        showJob();
    }

    // "hop", or a move and what it is about: "eat pizza"
    function act(request) {
        const [, name, thing] = request.match(/^(\S+) ?(.*)$/);
        const move = moves[name];
        const steps = typeof move === "function" ? move(thing) : move && [() => pose(name)];
        if (steps) run(down, ...steps);
        return Boolean(steps);
    }

    /* ---------- getting around ---------- */

    const reach = () => Math.max(0, body.parentElement.clientWidth - body.offsetWidth - 2 * HOME_RIGHT);
    const onBox = x => clamp(x, -reach(), 0);
    const home = () => -reach() * kept[HOME_KEY];

    // where it may be seen
    const room = () => preview ? body.parentElement.parentElement.getBoundingClientRect() : { left: 0, top: 0, right: window.innerWidth };

    // the middle of its feet at spot 0, 0
    function origin() {
        const box = body.parentElement;
        const { x, y } = box.getBoundingClientRect();
        return {
            x: x + box.clientLeft + body.offsetLeft + body.offsetWidth / 2,
            y: y + box.clientTop + body.offsetTop + body.offsetHeight,
        };
    }

    // whole screen pixels keep its edges sharp; `timing` is how long it takes to get there
    function place(x, y = 0, timing = "") {
        const scale = window.devicePixelRatio || 1;
        spot = { x: Math.round(x * scale) / scale, y: Math.round(y * scale) / scale };
        body.style.translate = `${spot.x}px ${spot.y}px`;
        body.toggleAttribute("data-away", spot.y !== 0);
        bubble.style.transition = timing && `--shift ${timing}`;
        keepBubbleOnScreen();
    }

    const seenAt = () => getComputedStyle(body).translate.split(" ").map(value => parseFloat(value) || 0);

    function stopWalking() {
        if (!body.dataset.walk) return;
        const [x, y] = seenAt();
        body.style.transition = "";
        delete body.dataset.walk;
        place(x, y);
    }

    async function walk(x, y = spot.y, stepMs = WALK_MS, smooth = false) {
        const steps = Math.round(Math.hypot(x - spot.x, y - spot.y) / block);
        if (!steps) return;
        const mine = turn;
        if (Math.abs(y - spot.y) > Math.abs(x - spot.x)) body.dataset.walk = y < spot.y ? "up" : "down";
        else body.dataset.walk = x < spot.x ? "left" : "right";
        showJob();
        // reading it ends the walk before this one; two at once are drawn by hand
        seenAt();
        body.style.transition = `translate ${steps * stepMs}ms ${smooth ? "ease-in-out" : `steps(${steps})`}`;
        place(x, y, `${steps * stepMs}ms ${smooth ? "ease-in-out" : "linear"}`);
        await wait(steps * stepMs);
        if (mine !== turn) return;
        body.style.transition = "";
        delete body.dataset.walk;
        showJob();
    }

    // jumps or falls to a spot; `height` is how far it rises above the higher end
    async function fly(x, y, height = 40) {
        const mine = turn;
        if (puppet.flies) {
            flight = glide(x, y).then(() => { flight = null; });
            await flight;
            if (mine === turn) await pose("land");
            return;
        }
        const from = spot;
        const top = Math.min(from.y, y) - height;
        const up = Math.sqrt(from.y - top);
        const total = up + Math.sqrt(y - top);
        const path = Array.from({ length: 17 }, (_, step) => {
            const done = step / 16;
            return { translate: `${from.x + (x - from.x) * done}px ${top + (total * done - up) ** 2}px` };
        });
        setAct("leap");
        const duration = Math.max(total * 26, Math.abs(x - from.x) * 0.9);
        const jump = body.animate(path, { duration });
        place(x, y, `${duration}ms linear`);
        flight = jump.finished.catch(() => {}).then(() => {
            jump.cancel();
            flight = null;
        });
        await flight;
        if (mine === turn) await pose("land");
    }

    // through the air in one go, for those with wings or a rocket; it hovers there until its next move
    async function glide(x, y) {
        setAct("glide");
        await walk(x, y, 11, true);
    }

    const down = async () => { if (spot.y) await fly(onBox(spot.x), 0, spot.y < -300 ? 0 : 40); };

    // things on the page it could stand on or hang from
    function inView(selector) {
        return [...document.querySelectorAll(selector)].filter(thing => {
            const { x, y, width, height } = thing.getBoundingClientRect();
            if (!width || y < 0 || y + height > window.innerHeight) return false;
            const front = document.elementFromPoint(x + width / 2, y + height / 2);
            return front && (thing.contains(front) || front.contains(thing));
        });
    }

    function above(thing) {
        const box = thing.getBoundingClientRect();
        const start = origin();
        const half = body.offsetWidth / 2 + 4;
        return { x: clamp(box.x + box.width / 2, half, window.innerWidth - half) - start.x, y: box.y - start.y };
    }

    function wobble(thing) {
        const turns = ["0deg", "-9deg", "7deg", "-4deg", "0deg"];
        (thing.querySelector("svg") ?? thing).animate(turns.map(rotate => ({ rotate })), { duration: 600, delay: 330 });
    }

    /* ---------- moves made of several steps ---------- */

    const linger = () => wait(between(900, 2500));
    const smallMove = () => pose(pick(habits.filter(name => typeof moves[name] === "number")));
    const farEnd = () => home() < -reach() / 2 ? 0 : -reach();
    // along the box while one move goes on, such as skating
    const ride = (move, x, stepMs = 16) => () => { setAct(move); return walk(x, 0, stepMs, true); };

    // there, a look around, and back
    function stroll() {
        const start = home();
        const distance = between(70, 230);
        const roomLeft = start + reach() > distance;
        const roomRight = -start > distance;
        const way = roomLeft && (!roomRight || Math.random() < 0.5) ? -1 : 1;
        return [() => walk(onBox(start + way * distance)), linger, () => walk(start)];
    }

    // to the far end of the box and back
    function lap() {
        const start = home();
        return [() => walk(farEnd(), 0, RUN_MS), () => { say("edge"); return linger(); }, () => walk(start, 0, RUN_MS)];
    }

    // behind the box, and up again somewhere else
    function hide() {
        const start = home();
        return [
            () => pose("duck"),
            () => { place(onBox(start + between(-180, 180))); return pose("climb"); },
            linger,
            () => walk(start),
        ];
    }

    function climbIcons() {
        const icons = inView("#sidebar .sidebar-tab");
        if (icons.length < 3) return null;
        const lowest = icons.pop();
        const higher = pick(icons);
        const visit = icon => [
            () => { const { x, y } = above(icon); return puppet.flies ? glide(x, y) : walk(x, y, 45); },
            () => { wobble(icon); say("icon", { place: icon.title || "this" }); return pose("stomp"); },
            linger,
        ];
        return [
            () => walk(-reach(), 0, RUN_MS),
            () => { const { x, y } = above(lowest); return fly(x, y); },
            ...visit(lowest), ...visit(higher), ...visit(pick(icons)),
            smallMove, down, () => walk(home(), 0, RUN_MS),
        ];
    }

    // ducks behind the box, then dangles from something in the header and lets go
    function hang() {
        const bar = pick(inView("#chat-window :is(#tok-rate, .monitor-chip, .back-btn, .chat-menu-btn)"));
        if (!bar) return null;
        return [
            () => pose("duck"),
            () => {
                const { x, y } = above(bar);
                place(x, y + bar.offsetHeight + body.offsetHeight);
                body.toggleAttribute("data-hang", true);
                return pose("unroll");
            },
            () => { say("hang"); return wait(between(3000, 5000)); },
            () => { body.removeAttribute("data-hang"); return down(); },
            linger,
            () => walk(home(), 0, RUN_MS),
        ];
    }

    // hops about on a button of the message box, without pressing it
    function playButton() {
        const button = pick(inView("#input .input-wrapper :is(button, select)").filter(thing => Math.abs(above(thing).y) < 20));
        if (!button) return null;
        const { x, y } = above(button);
        return [
            () => walk(onBox(x), 0, RUN_MS),
            () => fly(onBox(x), y, 12),
            () => { wobble(button); say("button"); return pose("stomp"); },
            linger, down,
            () => walk(home()),
        ];
    }

    // sits on something for a while, but not in the middle of a reply you may be reading
    function perch() {
        const seats = inView("#messages :is(.message.user, .welcome-icon), #scroll-to-bottom, #chat-list .item.active")
            .filter(seat => seat.getBoundingClientRect().y > 90 && above(seat).y < -30);
        if (!seats.length) return null;
        const { x, y } = above(pick(seats));
        return [
            () => walk(onBox(x), 0, RUN_MS),
            () => fly(x, y),
            () => { say("perch"); return smallMove(); },
            linger, smallMove, linger, down,
            () => walk(home(), 0, RUN_MS),
        ];
    }

    // once around the chat, for those who fly
    function soar() {
        const highest = Math.max(140 - origin().y, -480);
        if (!puppet.flies || highest > -160) return null;
        const point = () => glide(between(-reach(), 0), between(highest, highest / 2));
        return [
            point, () => { say("soar"); return point(); }, linger, point, down,
            () => walk(home(), 0, RUN_MS),
        ];
    }

    /* ---------- secrets ---------- */

    function eat(food) {
        return [() => { say("eat"); return pose("munch", food); }, () => { say("full"); return linger(); }];
    }

    // comes up from behind the box in something else, or in nothing
    function dressUp(thing) {
        const next = thing || pick(["", ...WARDROBE].filter(thing => thing !== kept[OUTFIT_KEY]));
        return [
            () => pose("duck"),
            () => { keep(OUTFIT_KEY, next); return pose("climb"); },
            () => { say(next ? "outfit" : "plain", { thing: next }, true); return pose("cheer"); },
        ];
    }

    // over the left edge of the box
    function fish() {
        return [
            () => walk(-reach() - HOME_RIGHT, 0, RUN_MS),
            () => { say("fish"); return pose("angle"); },
            () => { const caught = pose("trophy"); say("trophy", { thing: body.dataset.prop }, true); return caught; },
            () => walk(home(), 0, RUN_MS),
        ];
    }

    function blowBubbles() {
        return [() => { say("bubbles"); return pose("blow"); }];
    }

    function skate() {
        const start = home();
        return [() => { say("skate"); return ride("skate", farEnd())(); }, () => pose("hop"), ride("skate", start)];
    }

    // these leave the message box
    const TRIPS = { climbIcons, hang, playButton, perch, soar };
    // a number is how long the stylesheet takes for it; "held", "catch", "leap" and "glide" last until something ends them
    const MOVES = {
        climb: 600, duck: 500, hop: 700, stomp: 900, startle: 800, land: 420, unroll: 600,
        glance: 1300, wave: 1300, stretch: 1400, sip: 2800, dance: 2400,
        cheer: 1200, love: 1700, dizzy: 2200, send: 1000, doze: 9000, munch: 3600, angle: 7000, trophy: 2600, blow: 4200,
        stroll, lap, hide, eat, dressUp, fish, blowBubbles, skate, ...TRIPS,
    };

    // what every puppet does and wears; twice in a list is twice as often
    const IDLE = [
        "glance", "wave", "hop", "stretch", "sip", "dance", "hide", "stroll", "stroll", "lap",
        "climbIcons", "climbIcons", "hang", "playButton", "perch", "secret", "secret",
    ];
    const SECRETS = ["eat", "eat", "dressUp", "dressUp", "doze", "fish", "blowBubbles", "skate"];
    const WARDROBE = ["cap", "crown", "party hat", "headphones", "sunglasses", "wizard hat", "sprout"];
    // typed in the message box; nothing leaves the page
    const WORDS = {
        pizza: "eat pizza", cookie: "eat cookie", hungry: "eat", "good night": "doze", sleepy: "doze", fishing: "fish",
        bubbles: "blowBubbles", skateboard: "skate", dance: "dance",
        party: "dressUp party hat", wizard: "dressUp wizard hat", music: "dressUp headphones",
    };
    // the same and what only this puppet does, see choose()
    let habits, words;

    // what a puppet makes its own moves of several steps with, see js/puppets/
    const stage = {
        walk, ride, pose, say, linger, home, farEnd, onBox, pick, RUN_MS,
        edge: () => -reach() - HOME_RIGHT,
        // over the box, below the mouse; null if that was too long ago
        pointer: () => pointer && Date.now() - pointer.seen < 20000 ? onBox(pointer.x - origin().x) : null,
    };

    function choose(name) {
        puppet = window.puppets[name];
        puppet.name = name;
        holds = { ...HOLDS, ...puppet.holds };
        wears = { ...WEARS, ...puppet.wears };
        moves = { ...MOVES, ...puppet.moves, ...puppet.stunts?.(stage) };
        habits = [...IDLE, ...puppet.idle];
        words = { ...WORDS, ...puppet.words };
    }

    // ducks behind the floor before what comes next
    function exit(next) {
        if (calm.matches) return next();
        if (!afterExit) {
            run(down, () => pose("duck"), () => {
                const newest = afterExit;
                afterExit = null;
                newest();
            });
        }
        afterExit = next;
    }

    // another one comes up instead
    function swap(name) {
        if (name === puppet.name && !afterExit) return;
        exit(() => { body.remove(); choose(name); mount(); });
    }

    function remove() {
        turn++;
        gone.abort();
        boxWatcher.disconnect();
        body.remove();
    }

    // the words only this puppet knows and what they make it do; one word for each move, and no trips
    function tricks(name) {
        if (calm.matches) return [];
        return Object.entries(window.puppets[name].words ?? {}).filter(([, move], index, all) =>
            !(move in TRIPS) && index === all.findIndex(([, other]) => other === move));
    }

    /* ---------- speech bubbles ---------- */

    let bubbleTimer = 0;

    // `sure` is for things you should know, all else is only said now and then
    function say(kind, values = {}, sure = false) {
        const lines = puppet.lines?.[kind];
        if (!settings.talks || !lines) return;
        if (!sure && (Math.random() < 0.4 || Date.now() - lastSaid < 9000)) return;
        lastSaid = Date.now();
        bubble.textContent = pick(lines).replace(/\{(\w+)\}/g, (_, key) => values[key]);
        bubble.hidden = false;
        bubble.style.transition = "";
        keepBubbleOnScreen();
        clearTimeout(bubbleTimer);
        bubbleTimer = setTimeout(() => { bubble.hidden = true; }, 1900 + 55 * bubble.textContent.length);
    }

    function keepBubbleOnScreen() {
        if (bubble.hidden) return;
        const middle = origin().x + spot.x;
        const half = bubble.offsetWidth / 2 + 10;
        const { left, right } = room();
        bubble.style.setProperty("--shift", `${Math.round(clamp(0, left + half - middle, right - half - middle))}px`);
    }

    /* ---------- on its own ---------- */

    async function blink() {
        body.toggleAttribute("data-blink", true);
        await wait(130);
        body.removeAttribute("data-blink");
    }

    function wakeUp() {
        napping = false;
        lastSign = Date.now();
        act(puppet.wakeUp ?? "hop");
    }

    const pace = preview ? 3 : 1;

    function idle() {
        if (gone.signal.aborted) return;
        setTimeout(idle, between(2500, 6500) / pace);
        if (!body.isConnected) return mount();
        if (document.hidden || !body.offsetParent || calm.matches || grip) return;
        if (napping) {
            if (Date.now() > napEnds) wakeUp();
            return;
        }
        if (!busy && !phase && !mail && Date.now() - lastSign > AWAKE_MS) {
            napping = true;
            napEnds = Date.now() + NAP_MS;
            return showJob();
        }
        blink();
        if (busy) return;
        if (phase === "thinking" && Math.random() < 0.4) return act("stroll");
        // no showing off while you type
        if (phase || Date.now() - lastTyped < 8000) return;
        // a letter should be seen too
        if (mail && Math.random() < 0.3) return;
        if (Math.abs(spot.x - home()) > block) return run(() => walk(home()));
        if (Math.random() < 0.25 && Date.now() - lastSaid > 45000) {
            say(new Date().getHours() < 5 ? pick(["late", "idle"]) : "idle", {}, true);
        }
        if (Math.random() < 0.3 / pace) return;
        const sinceTrip = Date.now() - lastTrip;
        const trips = settings.roams ? habits.filter(name => name in TRIPS) : [];
        // half of what it does is its own
        const next = pick(sinceTrip > TRIP_DUE_MS && trips.length ? trips : Math.random() < 0.5 ? puppet.idle : habits);
        if (next === "secret") return act(pick(Math.random() < 0.5 ? puppet.secrets : SECRETS));
        if (!(next in TRIPS)) return act(next);
        // some trips have nowhere to go, like the icons of a closed sidebar
        if (trips.length && sinceTrip > TRIP_GAP_MS && act(next)) lastTrip = Date.now();
        else act("stroll");
    }

    /* ---------- noticing you ---------- */

    let lastLook = 0;
    let filesTimer = 0;

    const endsWith = (typed, word) => typed.endsWith(word) && !/\w/.test(typed.at(-word.length - 1) ?? "");

    function look(x, y) {
        body.style.setProperty("--look-x", clamp(Math.round(x), -2, 2));
        body.style.setProperty("--look-y", clamp(Math.round(y), -1, 2));
    }

    function notice(event) {
        lastSign = Date.now();
        if (napping) wakeUp();
        if (event.type === "input") {
            if (event.target.id !== "user-input") return;
            lastTyped = lastSign;
            const typed = event.target.value.toLowerCase();
            if (event.inputType?.startsWith("insert") && !phase && !grip) {
                const called = Object.keys(window.puppets).find(name => name !== puppet.name && endsWith(typed, `hey ${name}`));
                if (called) return call(called);
                const word = Object.keys(words).find(secret => endsWith(typed, secret));
                if (word) return act(words[word]);
            }
            const field = event.target.getBoundingClientRect();
            look((field.x + field.width / 2 - origin().x - spot.x) / 60, 2);
            return;
        }
        if (event.type === "pointermove" && event.timeStamp - lastLook < 90) return;
        pointer = { x: event.clientX, seen: lastSign };
        lastLook = event.timeStamp;
        const box = body.getBoundingClientRect();
        const x = event.clientX - box.x - box.width / 2;
        const y = event.clientY - box.y - box.height / 2;
        if (event.pointerType === "mouse") look(x / 90, y / 90);
        // away from the box it lets clicks through and makes room
        if (spot.y && !flight && !grip && Math.hypot(x, y) < 48) {
            say("flee");
            run(down);
        }
    }

    function noticeScroll() {
        if (spot.y && !flight && !grip) run(down);
    }

    // arms up while you hold files over the page
    function noticeFiles(event) {
        if (!event.dataTransfer?.types.includes("Files")) return;
        clearTimeout(filesTimer);
        if (event.type === "drop") return act("cheer");
        if (body.dataset.act !== "catch" && !flight) {
            run(down, () => { say("files"); return pose("catch"); });
        }
        filesTimer = setTimeout(run, 600);
    }

    /* ---------- playing with it ---------- */

    let strokes = [];  // times the mouse changed direction over it
    let strokeWay = 0;
    let pokes = [];
    let pokeCount = 0;

    function poke() {
        if (mail && !phase) return openMail();
        const now = Date.now();
        pokes = [...pokes.filter(time => now - time < 2500), now];
        if (pokes.length > 5) {
            pokes = [];
            say("dizzy", {}, true);
            return act("dizzy");
        }
        say("poke");
        act(puppet.pokes[pokeCount++ % puppet.pokes.length]);
    }

    // moving the mouse to and fro over it pets it
    function stroke(event) {
        const way = Math.sign(event.movementX);
        if (event.pointerType !== "mouse" || !way || way === strokeWay) return;
        strokeWay = way;
        const now = Date.now();
        strokes = [...strokes.filter(time => now - time < 1200), now];
        if (strokes.length > 3 && body.dataset.act !== "love") {
            strokes = [];
            say("love");
            act("love");
        }
    }

    function hold(event) {
        if (event.button || grip || flight) return;
        body.setPointerCapture(event.pointerId);
        grip = { x: event.clientX, y: event.clientY, carried: false, wokeIt: napping };
        if (napping) {
            napping = false;
            say("wake", {}, true);
            act("startle");
        }
    }

    function carry(event) {
        if (!grip) return stroke(event);
        const x = event.clientX - grip.x;
        const y = event.clientY - grip.y;
        if (!grip.carried) {
            if (Math.hypot(x, y) < 6 || calm.matches) return;
            stopWalking();
            const start = origin();
            const half = body.offsetWidth / 2 + 6;
            const { left, top, right } = room();
            Object.assign(grip, {
                carried: true, from: spot.x,
                left: left + half - start.x, right: right - half - start.x, top: top + body.offsetHeight + 20 - start.y,
            });
            run(() => pose("held"));
            say("held");
        }
        place(clamp(grip.from + x, grip.left, grip.right), clamp(y, grip.top, 0));
    }

    function letGo() {
        if (!grip) return;
        const { carried, wokeIt } = grip;
        grip = null;
        if (!carried) return wokeIt || poke();
        const landing = onBox(spot.x);
        keep(HOME_KEY, reach() ? -landing / reach() : 0);
        run(() => fly(landing, 0, landing === spot.x ? 0 : 30), () => say("dropped"));
    }

    /* ---------- letters: replies you have not seen ---------- */

    function openMail() {
        const { chatId } = mail;
        mail = null;
        act("cheer");
        const chat = Alpine.store("chat");
        if (chat.selectedChat === chatId) Alpine.store("ui").forceScrollToBottom("messages");
        else chat.loadChat(chatId).catch(() => {});
    }

    function dropMail(chatId) {
        if (mail?.chatId !== chatId) return;
        mail = null;
        showJob();
    }

    // needed now: down from wherever it is, and to work
    const attend = () => { if (spot.y || busy) run(down); else showJob(); };

    function watchReplies() {
        const chat = Alpine.store("chat");
        const stream = Alpine.store("stream");
        let running = [];
        stay(() => {
            const nowRunning = [...(stream.streamingChatIds ?? [])];
            const open = chat.selectedChat;
            const finished = running.filter(chatId => !nowRunning.includes(chatId)).pop();
            running = nowRunning;
            if (finished && (finished !== open || !document.hasFocus())) {
                mail = { chatId: finished, title: stream.chatTitles[finished] ?? "another chat" };
                attend();
                say("mail", mail, true);
            } else if (document.hasFocus()) dropMail(open);
        });
        // back at the page: it shows the letter for a moment, then you have seen the reply
        hear(window, ["focus"], () => setTimeout(() => dropMail(chat.selectedChat), 6000));
        hear(window, ["chat-deleted"], event => dropMail(event.detail.id));
    }

    /* ---------- what the AI is doing ---------- */

    let phaseSince = 0;
    let phaseTimer = 0;
    let openChat = null;

    function setPhase(next, switched) {
        clearTimeout(phaseTimer);
        if (next === phase) return;
        // tools can start and end within a blink: let every job be seen
        const left = phase && next ? SHORTEST_PHASE_MS - (Date.now() - phaseSince) : 0;
        if (left > 0) {
            phaseTimer = setTimeout(setPhase, left, next, switched);
            return;
        }
        const sent = !phase && next === "reading" && !switched;
        const finished = !next && !switched;
        phase = next;
        phaseSince = lastSign = Date.now();
        napping = false;
        if (grip) return;
        if (sent) {
            say("sent");
            run(down, () => pose("send"));
        } else if (finished) {
            say("done");
            run(down, () => pose("cheer"));
        } else {
            if (phase === "waiting") say("waiting", {}, true);
            attend();
        }
    }

    function follow() {
        const stream = Alpine.store("stream");
        const chatId = Alpine.store("chat").selectedChat;
        const asking = stream.pendingAsk || stream.pendingConfirm;
        const state = stream.state;
        const stillRunning = stream.isStreamingChat(chatId);
        // a message sent from the start page only gets its chat later
        const switched = Boolean(openChat) && chatId !== openChat;
        openChat = chatId;
        if (state !== "idle") setPhase(asking ? "waiting" : PHASES[state] ?? "thinking", switched);
        else if (switched || !stillRunning) setPhase(null, switched);
    }

    /* ---------- start ---------- */

    // whole screen pixels per block keep it sharp at 125% or 150% display scale too
    function fit() {
        const scale = window.devicePixelRatio || 1;
        const pixels = Math.round(((window.innerWidth > 768 ? 4 : 3) + (preview ? 2 : 0)) * scale);
        block = pixels / scale;
        body.style.setProperty("--px", `${block}px`);
        body.style.setProperty("--dot", `${Math.max(1, Math.round(pixels / 2)) / scale}px`);
        body.style.marginRight = "";
        const right = (origin().x + body.offsetWidth / 2) * scale;
        body.style.marginRight = `${(right - Math.floor(right)) / scale}px`;
        if (grip) return;
        body.style.transition = "";
        delete body.dataset.walk;
        place(home());
    }

    let fittedTo = "";
    const boxWatcher = new ResizeObserver(([{ contentRect }]) => {
        const size = `${contentRect.width} ${window.devicePixelRatio}`;
        if (size === fittedTo || !body.offsetParent) return;
        fittedTo = size;
        fit();
    });

    function mount() {
        const floor = findFloor();
        if (!floor) return;
        body = document.createElement("div");
        body.className = "puppet";
        body.dataset.puppet = puppet.name;
        body.setAttribute("aria-hidden", "true");
        for (const part of ["size", "hands", "head"]) {
            puppet[part].forEach((blocks, axis) => body.style.setProperty(`--${part}-${"xyz"[axis]}`, blocks));
        }
        body.innerHTML =
            '<div class="puppet-stage"><div class="puppet-space">' +
            '<div class="puppet-figure"><div class="puppet-camera"><div class="puppet-turn">' +
            `${puppet.build(box)}<div class="puppet-hands"><div class="puppet-prop"></div></div></div></div></div>` +
            '<i class="puppet-float"></i></div></div><span class="puppet-bubble" hidden></span>';
        dressedFor = grip = null;
        bubble = body.lastElementChild;
        floor.appendChild(body);

        // touching it must not take the cursor out of the message box
        body.addEventListener("mousedown", event => event.preventDefault());
        body.addEventListener("pointerdown", hold);
        body.addEventListener("pointermove", carry);
        body.addEventListener("pointerup", letGo);
        body.addEventListener("pointercancel", letGo);

        lastSign = Date.now();
        lastTrip = lastSign - TRIP_GAP_MS;
        fit();
        boxWatcher.disconnect();
        boxWatcher.observe(floor);
        run(() => pose("climb"), () => { say("hello"); return pose(puppet.hello ?? "hop"); });
    }

    function hear(source, types, listener, options = {}) {
        for (const type of types) source.addEventListener(type, listener, { passive: true, signal: gone.signal, ...options });
    }

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:37 +08:00 harness:Claude
    // runs it again whenever what it reads from a store changes.
    // an error in there would stop every later update of the page
    function stay(watcher) {
        const effect = Alpine.effect(() => {
            try {
                watcher();
            } catch (error) {
                console.error("puppet:", error);
            }
        });
        gone.signal.addEventListener("abort", () => Alpine.release(effect));
    }

    choose(firstName);
    mount();
    if (!body) return null;
    hear(document, ["pointermove", "pointerdown"], notice);
    setTimeout(idle, 4000 / pace);
    if (!preview) {
        hear(document, ["input"], notice);
        hear(document, ["dragover", "drop"], noticeFiles, { capture: true });
        hear(document, ["scroll"], noticeScroll, { capture: true });
        hear(window, ["puppet-do"], ({ detail }) => act(detail));
        watchReplies();
        stay(follow);
    }
    return { act, swap, remove, tricks, leave: () => exit(remove) };
}
