// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 20:30 +08:00 harness:Claude
// Mochi, a calico cat. Her tail, whiskers and own moves are in css/puppets/mochi_v1.css
(window.puppets ??= {}).mochi = {
    about: "a calico cat who runs this place",
    size: [12, 10],
    hands: [6, 7.8, 3.4],
    head: [6, 2, 0.3],
    build(box) {
        const fur = "#efe0cb";
        const ginger = "#e39a55";
        const brown = "#6b5148";
        const paw = (x, z) => box([x, 8, z, 1.7, 2, 1.7, fur], "puppet-leg");
        const ear = (x, colour) => box([x, 0.7, 0.6, 2.8, 1.4, 1.6, colour], "", '<i class="mochi-ear"></i>') + box([x + 0.7, -0.5, 0.6, 1.4, 1.3, 1.4, colour]);
        const face = '<i class="mochi-whiskers"></i><i class="puppet-eye"></i><i class="puppet-eye"></i>';
        return paw(2.6, 1) + paw(3.2, -1.4) + paw(7.7, 1) + paw(7.1, -1.4) +
            '<div class="puppet-top">' +
            box([0.3, 6.4, 0.8, 1.8, 1.8, 1.8, fur], "puppet-arm") + box([9.9, 6.4, 0.8, 1.8, 1.8, 1.8, ginger], "puppet-arm") +
            box([2, 6.6, -0.4, 8, 2.2, 4.6, fur]) + box([1.9, 6.5, -1.6, 3, 2, 2.4, brown]) +
            box([1.5, 2, 0.4, 9, 5, 5.2, fur], "puppet-face", face) +
            box([6.8, 1.9, 0.5, 3.8, 1.6, 5.3, ginger]) + box([1.4, 1.9, -0.6, 2.6, 2.4, 3.4, brown]) +
            ear(1.5, brown) + ear(7.7, ginger) +
            '<div class="mochi-tail">' +
            box([8.6, 7, -3, 3.4, 1.4, 1.4, fur]) + box([11, 3.4, -3, 1.4, 4, 1.4, fur]) + box([11.4, 1.8, -3, 1.4, 1.8, 1.4, ginger]) +
            '</div><div class="puppet-head"></div></div>';
    },

    moves: {
        groom: 2600, knead: 2400, loaf: 4200, swish: 1500, mew: 1100, purr: 2400,
        stalk: 1300, caught: 900, shove: 3000, smug: 1500, bat: 3600, boxed: 6200,
    },
    stunts: ({ walk, ride, pose, say, linger, home, onBox, pick, pointer, edge, RUN_MS }) => ({
        meow: () => [() => { say("meow", {}, true); return pose("mew"); }],
        // at the mouse if it has just moved, else at something only she can see
        pounce() {
            const prey = pointer() ?? onBox(home() + pick([-150, 150]));
            return [
                () => { say("hunt"); return pose("stalk"); },
                ride("spring", prey), () => { say("caught"); return pose("caught"); }, linger, () => walk(home()),
            ];
        },
        zoomies() {
            const left = onBox(-Infinity);
            return [
                () => { say("zoomies"); return pose("stalk"); },
                ride("dash", left, 6), ride("dash", 0, 6), ride("dash", left, 6), ride("dash", home(), 8), () => pose("groom"),
            ];
        },
        knock: () => [
            () => walk(edge(), 0, RUN_MS),
            () => { say("knock"); return pose("shove"); },
            () => { say("smug", {}, true); return pose("smug"); },
            () => walk(home(), 0, RUN_MS),
        ],
        yarn: () => [() => { say("yarn"); return pose("bat"); }],
        hideInBox: () => [() => { say("boxed"); return pose("boxed"); }, () => pose("stretch")],
    }),
    idle: ["groom", "groom", "knead", "loaf", "swish", "swish", "purr", "meow", "pounce", "pounce", "zoomies", "secret", "secret"],
    secrets: ["knock", "knock", "yarn", "hideInBox", "hideInBox"],
    words: {
        meow: "meow", sushi: "eat sushi", tuna: "eat sushi", yarn: "yarn", zoomies: "zoomies", cardboard: "hideInBox", "bad cat": "knock", laser: "pounce",
    },
    pokes: ["meow", "love", "hop", "groom"],
    hello: "meow",
    wakeUp: "stretch",

    holds: { munch: ["sushi", "sushi", "melon", "cookie"], shove: "glass", bat: "yarn", boxed: "carton", trophy: ["fish", "fish", "fish", "boot"] },
    props: {
        sushi: [
            [-2.2, -0.9, 1.4, 1.5, 1.5, 1.6, "#f7f3ea", "bite-1"], [-0.7, -0.9, 1.4, 1.5, 1.5, 1.6, "#f7f3ea", "bite-2"], [0.8, -0.9, 1.4, 1.5, 1.5, 1.6, "#f7f3ea", "bite-3"],
            [-2.3, -1.7, 1.4, 1.6, 0.9, 1.8, "#f2835f", "bite-1"], [-0.7, -1.7, 1.4, 1.5, 0.9, 1.8, "#f2835f", "bite-2"], [0.8, -1.7, 1.4, 1.6, 0.9, 1.8, "#f2835f", "bite-3"],
            [-0.4, -1.8, 1.4, 0.9, 2.5, 2, "#24382f", "bite-2"],
        ],
        glass: [
            [-1.1, -0.2, 2.2, 2.2, 2.4, 2.2, "#62a0c4"], [-0.8, -0.3, 2.2, 1.6, 0.2, 1.6, "#6b4128"], [-0.3, 0.4, 0.8, 0.6, 1.2, 0.8, "#4a86aa"],
        ],
        yarn: [
            [-1.4, -2.2, 2, 2.8, 2.8, 2.8, "#e4738a"], [-1.6, -1.4, 2, 3.2, 0.6, 3.2, "#f2a0b0"], [-0.3, -2.4, 2, 0.6, 3.2, 3.2, "#c9566f"],
        ],
        carton: [
            [-6.2, -2.6, 0.2, 12.4, 4.8, 0.5, "#c08a52"], [-6.2, -2.6, -7, 12.4, 4.8, 0.5, "#a87542"],
            [-6.3, -2.6, -3.4, 0.5, 4.8, 7, "#b57f49"], [5.8, -2.6, -3.4, 0.5, 4.8, 7, "#b57f49"],
            [-6.2, -2.9, 1.5, 12.4, 0.4, 2.4, "#d3a067"], [-1, -2.6, 0.5, 2, 1.8, 0.2, "#e8cfa6"],
        ],
    },

    lines: {
        hello: ["Mrrp?", "Oh. It's you.", "You may begin.", "Meow. (That's hello.)"],
        idle: [
            "I could catch that cursor.", "This box? Mine.", "Nap one of nine.", "Your keyboard looks warm.",
            "I'm not cute. I'm in charge.", "Prrr…", "Something moved. I saw it.", "Pet me. Now stop. Now again.",
            "Is that a string?", "You type loudly.", "I do nothing, beautifully.", "Type “cardboard”. Do it.", "Type “hey bolt”. It beeps.",
        ],
        late: ["Night is when I'm fastest.", "Go to bed. I'll take the chair.", "3 a.m.? Zoomies o'clock."],
        poke: ["Mrow!", "Not the belly.", "Hmph.", "Again. Gently."],
        meow: ["Meow.", "Mrrrow?", "MEOW.", "Mew!"],
        love: ["Prrrrr…", "Behind the ears. Yes.", "You may continue."],
        dizzy: ["The room is moving. Hiss.", "Enough booping!"],
        held: ["Put. Me. Down.", "I am liquid now.", "Undignified!"],
        dropped: ["Always on my feet.", "I meant to do that."],
        wake: ["I was NOT asleep.", "This had better be tuna."],
        files: ["A present? For me?", "Does it come in a box?"],
        sent: ["Fetch it yourself. Fine.", "I'll allow it."],
        done: ["You're welcome.", "Done. Treat, please.", "Purrfect."],
        waiting: ["Human. It's your turn.", "It wants an answer."],
        mail: ["I caught a reply in “{title}”."],
        icon: ["{place}? Mine too.", "I sit on {place} now.", "Higher is better."],
        button: ["I could press this…", "So pressable.", "What if I step here?"],
        hang: ["This is fine.", "I regret this.", "Claws: excellent."],
        perch: ["Perfect spot. I live here now.", "You weren't reading this, right?", "Warm."],
        edge: ["I touched the end. Mine.", "Fastest cat alive."],
        flee: ["Hsss!", "Too close!", "Leaving. My idea."],
        hunt: ["Shhh…", "Wiggle, wiggle…", "It hasn't seen me."],
        caught: ["Got it!", "Where did it go?", "Too slow, cursor."],
        zoomies: ["ZOOMIES!", "No reason!", "Must run!"],
        knock: ["What's this doing here…", "Hmm. A mug."],
        smug: ["Oops.", "It was like that.", "Gravity still works."],
        yarn: ["My one weakness.", "Come here, you."],
        boxed: ["If I fits, I sits.", "You can't see me."],
        eat: ["Finally.", "Nom. Nom."],
        full: ["More.", "Acceptable.", "Now I nap."],
        outfit: ["Fine. The {thing}. Once.", "Me, with {thing}. Perfection.", "My {thing} now."],
        plain: ["Fur is enough.", "Hats are for dogs."],
        doze: ["Do not disturb.", "Loafing. Goodnight."],
        fish: ["Now this I like.", "Here, fishy…"],
        trophy: ["Dinner: one {thing}.", "I got a {thing}. Obviously."],
        bubbles: ["Must… pop…", "Shiny round things!"],
        skate: ["Out of my way!", "Cats can skate. Look it up."],
    },
};
