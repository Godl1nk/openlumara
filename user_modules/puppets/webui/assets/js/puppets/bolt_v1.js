// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 20:45 +08:00 harness:Claude
// Bolt, a robot with rocket feet. Its screen, jets and own moves are in css/puppets/bolt_v1.css
(window.puppets ??= {}).bolt = {
    about: "a small robot with rocket feet",
    size: [12, 11],
    hands: [6, 8, 3.4],
    head: [6, 2.2, 0],
    flies: true,
    build(box) {
        const shell = "#d3dae4";
        const steel = "#8592a6";
        const teal = "#36b3a8";
        const foot = x => box([x, 9.2, 0.4, 2.4, 1.8, 3, steel], "puppet-leg");
        const flame = x => box([x, 11, 0.4, 1.6, 1.8, 1.6, "#ffb347"], "bolt-flame") + box([x + 0.4, 12.6, 0.4, 0.8, 1.4, 0.8, "#fff0b8"], "bolt-flame");
        const screen = '<i class="bolt-screen"></i><i class="puppet-eye"></i><i class="puppet-eye"></i>';
        return foot(2.7) + foot(6.9) + flame(3.1) + flame(7.3) +
            '<div class="puppet-top">' +
            box([0.2, 6.8, 0.6, 1.7, 2.4, 1.8, teal], "puppet-arm") + box([10.1, 6.8, 0.6, 1.7, 2.4, 1.8, teal], "puppet-arm") +
            box([2.4, 6.6, -0.2, 7.2, 2.8, 4, shell], "", '<i class="bolt-heart"></i>') +
            '<div class="bolt-head">' +
            box([1.6, 2.2, 0, 8.8, 4.6, 5, shell], "puppet-face", screen) +
            box([0.9, 3.5, 0, 0.8, 2, 2, teal]) + box([10.3, 3.5, 0, 0.8, 2, 2, teal]) +
            box([5.75, 1, 0, 0.5, 1.3, 0.5, steel], "bolt-antenna") + box([5.3, 0, 0, 1.4, 1.2, 1.4, "#ff8a4c"], "bolt-antenna bolt-tip") +
            '<div class="puppet-head"></div></div></div>';
    },

    moves: {
        scan: 2600, spinHead: 1400, reboot: 3400, blip: 1000, glitch: 900, launch: 3400,
        charge: 4200, print: 4000, juggle: 3600,
    },
    stunts: ({ walk, ride, pose, say, linger, home, farEnd }) => ({
        beep: () => [() => { say("beep", {}, true); return pose("blip"); }],
        // low over the box, looking for lost commas
        patrol: () => [
            () => { say("patrol"); return pose("scan"); }, ride("hover", farEnd(), 24), () => pose("scan"), ride("hover", home(), 24),
        ],
        restart: () => [
            () => pose("glitch"), () => { say("reboot"); return pose("reboot"); }, () => pose("spinHead"),
        ],
        countdown: () => [() => { say("launch", {}, true); return pose("launch"); }, () => pose("land")],
        recharge: () => [() => { say("charge"); return pose("charge"); }, () => { say("charged"); return pose("cheer"); }],
        printLove: () => [() => { say("print"); return pose("print"); }, linger],
        juggleNuts: () => [() => { say("juggle"); return pose("juggle"); }, () => pose("hop")],
        moonwalk: () => [() => { say("moonwalk"); return ride("moonwalk", farEnd(), 40)(); }, () => pose("spinHead"), () => walk(home())],
    }),
    idle: ["scan", "scan", "spinHead", "spinHead", "beep", "patrol", "patrol", "restart", "countdown", "soar", "soar", "soar", "secret", "secret"],
    secrets: ["recharge", "printLove", "juggleNuts", "moonwalk"],
    words: {
        beep: "beep", reboot: "restart", restart: "restart", "3 2 1": "countdown", launch: "countdown", battery: "recharge",
        "i love you": "printLove", juggle: "juggleNuts", moonwalk: "moonwalk", fly: "soar",
    },
    pokes: ["beep", "spinHead", "love", "hop"],
    hello: "scan",
    wakeUp: "reboot",

    holds: { scan: "beam", sip: "oil", munch: ["battery", "battery", "cookie", "pizza"], charge: "charger", print: "receipt", juggle: "nuts", nap: "dock", doze: "dock" },
    wears: { nap: "", doze: "" },
    props: {
        beam: [[-5, -3.6, 4.4, 10, 0.3, 5, "rgba(125, 240, 255, 0.55)"]],
        oil: [
            [3.7, -1.6, 1.2, 2.2, 2.6, 1.8, "#e2574c"], [4.4, -2.5, 1.2, 0.7, 1, 0.7, "#2f323b"], [4.1, -0.9, 2.1, 1.4, 1.1, 0.2, "#f5f3ec"],
        ],
        battery: [
            [-2.2, -1.2, 1.4, 1.4, 1.8, 1.8, "#3fb56b", "bite-1"], [-0.8, -1.2, 1.4, 1.4, 1.8, 1.8, "#3fb56b", "bite-2"], [0.6, -1.2, 1.4, 1.4, 1.8, 1.8, "#2f323b", "bite-3"],
            [2, -0.8, 1.4, 0.5, 1, 1, "#c9ccd3", "bite-3"],
        ],
        // filled one cell after another
        charger: [
            [-3, -2, 1, 6, 2.6, 1.4, "#2f323b"], [3, -1.4, 1, 0.6, 1.4, 1, "#8f929b"],
            [-2.6, -1.6, 1.8, 1.5, 1.8, 0.3, "#4fd08a", "cell-1"], [-0.8, -1.6, 1.8, 1.5, 1.8, 0.3, "#4fd08a", "cell-2"], [1, -1.6, 1.8, 1.5, 1.8, 0.3, "#4fd08a", "cell-3"],
        ],
        receipt: [
            [-1.9, -1.8, 0, 3.8, 4.4, 0.2, "#f7f4ec"], [-1.2, -0.7, 0.2, 1, 0.9, 0.2, "#ec6a78"], [0.2, -0.7, 0.2, 1, 0.9, 0.2, "#ec6a78"],
            [-1.2, 0.1, 0.2, 2.4, 0.7, 0.2, "#ec6a78"], [-0.6, 0.8, 0.2, 1.2, 0.7, 0.2, "#ec6a78"],
        ],
        nuts: [
            [-0.8, -5, 0.6, 1.6, 1.6, 1.2, "#f3bf4e", "nut-1"], [-0.8, -5, 0.6, 1.6, 1.6, 1.2, "#8592a6", "nut-2"], [-0.8, -5, 0.6, 1.6, 1.6, 1.2, "#36b3a8", "nut-3"],
        ],
        dock: [
            [-5.4, 3.2, -2.8, 10.8, 0.8, 6.4, "#3a4152"], [-4.6, -4.4, -6.6, 9.2, 8, 1.2, "#4b5468"], [-3.6, -5, -6.6, 7.2, 0.7, 1.4, "#5d6880"],
            [-4.8, 3, 0.2, 9.6, 0.4, 0.5, "#4fd08a", "dock-light"],
        ],
    },

    lines: {
        hello: ["BOOT OK. Hello!", "Unit BOLT, online.", "Hello, user. Smile detected.", "Beep! That means hi."],
        idle: [
            "Running idle.exe…", "I dream in binary.", "Bugs found: 0. Suspicious.", "My battery likes you.", "01101000 01101001. That's “hi”.",
            "Dust level: acceptable.", "I am 100% not a toaster.", "Have you tried turning it off and on?", "Uptime: very up.",
            "Counting pixels… lost count.", "Type “launch”. Stand back.", "Type “hey ember”. It's warm.",
        ],
        late: ["Humans need to recharge too.", "Night mode suggested.", "Low light. Low human battery?"],
        beep: ["Beep!", "Boop.", "Beep boop beep.", "*happy modem noises*"],
        poke: ["Input received.", "Button works.", "Poke logged.", "Haha.wav"],
        love: ["Warmth: 100%.", "Heart module engaged.", "Affection stored."],
        dizzy: ["Gyro error. Gyro error.", "Too much input!"],
        held: ["Altitude rising!", "Lift assist accepted.", "Where are we going?"],
        dropped: ["Soft landing complete.", "New coordinates saved."],
        wake: ["Rebooting… rebooting…", "I was defragmenting!"],
        files: ["Upload port open!", "Feed me data!"],
        sent: ["Transmitting…", "Packet away!", "Message launched."],
        done: ["Task complete!", "Exit code 0!", "Output delivered."],
        waiting: ["Awaiting human input.", "Your turn, user."],
        mail: ["1 new reply: “{title}”."],
        icon: ["Docking at {place}.", "{place}: scanned.", "Landing pad found."],
        button: ["Do not press. Do not press.", "What does it launch?", "Button integrity: good."],
        hang: ["Inverted mode.", "Magnets: holding.", "Blood to head: n/a."],
        perch: ["Landing zone secured.", "Reading over your shoulder.", "Great antenna spot."],
        edge: ["Edge of map.", "Lap time: excellent."],
        flee: ["Evasive action!", "Collision warning!"],
        soar: ["Wheeee.mp3!", "Look, no wires!", "Flight test 42."],
        patrol: ["Patrolling for typos.", "Perimeter check.", "Scanning for lost commas."],
        reboot: ["Er-er-error…", "Have to restart…"],
        launch: ["3… 2… 1…", "Ignition!"],
        charge: ["Snack for robots.", "Charging… 12%…"],
        charged: ["100%!", "Fully juiced!"],
        print: ["Printing something for you…", "Paper jam? No. Paper love."],
        juggle: ["Three nuts, zero bolts.", "Watch this subroutine."],
        moonwalk: ["Reverse gear. Stylish.", "Smoooth.", "Am I going or coming?"],
        eat: ["Energy intake.", "Crunchy volts."],
        full: ["Tank full.", "Tasty. 9 volts."],
        outfit: ["Installing {thing}… done.", "{thing} driver found.", "Upgrade: {thing}."],
        plain: ["Factory settings.", "Default skin loaded."],
        doze: ["Entering sleep mode.", "Charging. Do not unplug."],
        fish: ["Phishing? No, fishing.", "Waiting for a bite. 8 bits."],
        trophy: ["Object found: {thing}.", "Caught a {thing}. Logging it."],
        bubbles: ["Bubble sort!", "Spheres. Well, cubes."],
        skate: ["Wheels: a classic.", "Turbo mode!"],
    },
};
