// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 21:00 +08:00 harness:Claude
// Ember, a baby dragon. Wings, fire and own moves are in css/puppets/ember_v1.css
(window.puppets ??= {}).ember = {
    about: "a baby dragon learning to breathe fire",
    size: [17, 10],
    hands: [8.5, 7.4, 4.2],
    head: [8.5, 1.6, 0.2],
    flies: true,
    build(box) {
        const skin = "#8f6fd6";
        const deep = "#6a4cb0";
        const light = "#b59cf0";
        const horn = "#f3e3bd";
        const flame = "#ff9a3d";
        const leg = x => box([x, 8.4, 0.6, 2.3, 1.6, 2.8, deep], "puppet-leg");
        const wing = side => {
            const part = (x, y, width, height, depth, colour) => box([side < 0 ? 17 - x - width : x, y, -2.9, width, height, depth, colour]);
            return `<div class="ember-wing">${part(11.2, 3.6, 5, 0.9, 0.9, deep)}${part(11.4, 4.5, 1.6, 2.8, 0.4, flame)}` +
                `${part(13, 4.5, 1.5, 2, 0.4, "#ffb45e")}${part(14.5, 4.5, 1.4, 1.2, 0.4, flame)}</div>`;
        };
        return leg(5) + leg(9.7) +
            '<div class="puppet-top">' +
            box([2.9, 6, 1, 1.9, 1.9, 1.9, skin], "puppet-arm") + box([12.2, 6, 1, 1.9, 1.9, 1.9, skin], "puppet-arm") +
            box([4.8, 5.8, -0.2, 7.4, 3.2, 4.6, skin], "", '<i class="ember-belly"></i>') +
            wing(-1) + wing(1) +
            '<div class="ember-tail">' +
            box([11, 7.8, -2.6, 2.8, 1.3, 1.7, skin]) + box([13.2, 6.7, -2.6, 1.4, 2, 1.4, skin]) + box([13.3, 5.6, -2.6, 1.2, 1.2, 1.2, flame]) +
            "</div>" +
            box([4, 1.6, 0.6, 9, 4.6, 5, skin], "puppet-face", '<i class="puppet-eye"></i><i class="puppet-eye"></i>') +
            box([5.4, 4.2, 3.6, 6.2, 1.5, 1.6, light], "", '<i class="ember-nose"></i>') +
            box([5.8, 5.7, 3.4, 5.4, 0.6, 1.4, deep], "ember-jaw") +
            box([4.5, 0, -0.6, 1.3, 1.8, 1.3, horn]) + box([11.2, 0, -0.6, 1.3, 1.8, 1.3, horn]) +
            box([8, 0.7, 1.6, 1, 1, 1.2, flame], "ember-spike") + box([8, 0.5, -0.4, 1, 1.2, 1.4, flame], "ember-spike") +
            '<div class="puppet-head"></div></div>';
    },

    moves: {
        flap: 1300, puff: 2200, fire: 1900, roar: 1300, chaseTail: 1700, tickle: 1700, achoo: 1100,
        toast: 4600, hoard: 5200, dig: 2400,
    },
    stunts: ({ walk, ride, pose, say, linger, home, farEnd, edge, RUN_MS }) => ({
        breathe: () => [() => { say("fire"); return pose("fire"); }],
        smoke: () => [() => { say("smoke"); return pose("puff"); }],
        roars: () => [() => { say("roar", {}, true); return pose("roar"); }],
        // a tickle in the nose
        sneeze: () => [
            () => { say("tickle", {}, true); return pose("tickle"); }, () => pose("achoo"),
            () => { say("sneezed", {}, true); return pose("startle"); },
        ],
        // low over the box, wings out
        swoop: () => [() => pose("flap"), () => { say("swoop"); return ride("swoop", farEnd(), 14)(); }, () => pose("land"), ride("swoop", home(), 14), () => pose("land")],
        roast: () => [() => { say("roast"); return pose("toast"); }, () => { say("roasted"); return pose("munch", "marshmallow"); }],
        treasure: () => [
            () => walk(edge(), 0, RUN_MS), () => { say("dig"); return pose("dig"); },
            () => { say("found", {}, true); return pose("trophy", "gem"); }, () => walk(home(), 0, RUN_MS),
        ],
        guardGold: () => [() => { say("gold"); return pose("hoard"); }, linger],
    }),
    idle: ["flap", "flap", "breathe", "breathe", "smoke", "roars", "chaseTail", "sneeze", "swoop", "swoop", "soar", "soar", "soar", "secret", "secret"],
    secrets: ["roast", "roast", "treasure", "guardGold", "guardGold"],
    words: {
        fire: "breathe", dragon: "roars", roar: "roars", marshmallow: "roast", "bless you": "sneeze", achoo: "sneeze",
        gold: "guardGold", treasure: "treasure", fly: "soar", dracarys: "breathe",
    },
    pokes: ["smoke", "flap", "love", "roars"],
    hello: "flap",
    wakeUp: "sneeze",

    holds: {
        fire: "flame", achoo: "flame", toast: "skewer", hoard: "coins", nap: "coins", doze: "coins",
        munch: ["marshmallow", "pepper", "pepper", "pizza"], trophy: ["fish", "fish", "boot", "gem"],
    },
    props: {
        flame: [
            [-0.8, -2.4, 1.8, 1.6, 1.4, 1.8, "#fff0b8", "flame-1"], [-1.2, -2.8, 3.6, 2.4, 2.2, 2, "#ffc54a", "flame-2"],
            [-1.6, -3.3, 5.8, 3.2, 3.1, 2.6, "#ff8a3c", "flame-3"], [-1, -4.2, 8, 2, 2.2, 2, "#e9503a", "flame-3"],
        ],
        skewer: [
            [-0.25, -1.8, 3.6, 0.5, 0.5, 7, "#94633f"], [-1.1, -2.7, 7, 2.2, 2.2, 2.2, "#fbf6ec"], [-1.4, -3, 7, 2.8, 2.8, 2.8, "#b9773a", "toasted"],
            [-0.7, -3, 1.8, 1.4, 1.2, 1.4, "#fff0b8", "flame-1"], [-1, -3.3, 3.6, 2, 1.7, 2, "#ff8a3c", "flame-2"],
        ],
        marshmallow: [
            [-1.6, -1.6, 1.6, 1.1, 2.4, 2, "#e6bd86", "bite-1"], [-0.5, -1.6, 1.6, 1.1, 2.4, 2, "#e6bd86", "bite-2"], [0.6, -1.6, 1.6, 1.1, 2.4, 2, "#b9773a", "bite-3"],
        ],
        pepper: [
            [-2.2, -0.8, 1.6, 1.2, 1, 1, "#e2574c", "bite-1"], [-1, -1.1, 1.6, 1.4, 1.4, 1.3, "#e2574c", "bite-2"], [0.4, -1.3, 1.6, 1.4, 1.7, 1.5, "#e2574c", "bite-3"],
            [1.8, -1.1, 1.6, 0.8, 1, 0.8, "#4d9a55", "bite-3"],
        ],
        gem: [
            [1.2, -8.6, 0, 3.2, 1.2, 1.8, "#7fe3d4"], [1.7, -7.4, 0, 2.2, 1.2, 1.4, "#4fc3b2"], [2.3, -6.2, 0, 1, 0.9, 1, "#36a193"], [1.7, -8.3, 1, 0.9, 0.5, 0.2, "#e9fffb"],
        ],
        coins: [
            [-6.6, 1.2, -2.6, 13.2, 1.5, 7.4, "#e0a53a"], [-5.2, 0, -2.6, 10.4, 1.3, 6, "#f3bf4e"], [-6, 0.8, 1.6, 2, 0.6, 2, "#ffd778"],
            [3.2, -0.4, 0.8, 2, 0.6, 2, "#ffd778"], [-2.4, -0.3, 1, 2, 0.6, 1.6, "#ffe29a", "coin-glint"], [4.6, 0.4, 1.4, 1.2, 1.2, 1.2, "#e4546a"], [-4.4, -0.7, 0.4, 1.2, 1, 1.2, "#7fe3d4"],
        ],
    },

    lines: {
        hello: ["Rawr! (Hi!)", "I'm big and scary!", "Did you bring snacks?", "Watch what I can do!"],
        idle: [
            "I can almost do real fire!", "One day I'll be THIS big.", "Is it hot in here? It's me.", "I counted my gold. One. It's a cookie.",
            "Knights? Where?", "My tail is on fire. It's fine.", "Do you need anything toasted?", "Flap, flap, flap.",
            "I'm fierce. Say it.", "Your fan is loud. Dragon in there?", "Type “marshmallow”. Yum.", "Type “hey ajax”. He has a shield.",
        ],
        late: ["Dragons aren't scared of the dark. Much.", "Yaaawn… *smoke*", "One more story?"],
        poke: ["Rawr!", "Hee hee!", "Careful, I'm hot!", "Do it again!"],
        love: ["Prrr… wait, that's cats.", "My heart's on fire!", "You're warm too."],
        dizzy: ["Wooaaah…", "I think I swallowed smoke."],
        held: ["I can fly by myself!", "Higher! Higher!", "Wheeeee!"],
        dropped: ["Perfect landing!", "I flapped the whole way."],
        wake: ["Who touched my gold?!", "Wha— huh? Rawr?"],
        files: ["Treasure?!", "For my hoard?"],
        sent: ["Sent by dragon mail!", "Fly, message, fly!"],
        done: ["Done! And nothing burned!", "Ta-da! Rawr!", "Hot off the fire!"],
        waiting: ["It's your turn! Quick!", "They asked YOU something."],
        mail: ["I guarded a reply in “{title}”!"],
        icon: ["{place} is my mountain now.", "I claim {place}!", "Good perch."],
        button: ["I won't burn it.", "Is it treasure?", "Tiny mountain!"],
        hang: ["I'm a bat!", "Wings are cheating, so I hang."],
        perch: ["Guarding this.", "My tower!", "All mine, up here."],
        edge: ["The edge of the kingdom!", "First!"],
        flee: ["A giant hand!", "Eek! I mean: rawr!"],
        soar: ["I'm flying! I'm FLYING!", "Look at me!", "Wheeeee!"],
        swoop: ["Low pass!", "Vrooosh!", "Coming in hot!"],
        fire: ["Fwoosh!", "Did you see that one?!", "Stand back!"],
        smoke: ["Poof.", "Only smoke today.", "I meant to do a ring."],
        roar: ["RAWR!", "ROAAAR!", "Rrrr… *cough*"],
        tickle: ["Ah… aah…", "My nose…"],
        sneezed: ["Oops. Excuse me!", "ACHOO! Is that singed?", "Nothing's burning. Good."],
        roast: ["Low and slow…", "Chef's fire!"],
        roasted: ["Golden brown!", "Crispy outside, gooey inside."],
        dig: ["I smell treasure!", "Dig, dig, dig!"],
        found: ["A gem! MINE!", "Ooooh, shiny!"],
        gold: ["Mine. All mine.", "You may look. Not touch."],
        eat: ["Is it spicy?", "Nom! Fwoosh!"],
        full: ["Hot! Hot! Good!", "*smoky burp*"],
        outfit: ["My {thing}! Fierce!", "Dragons and {thing}: best friends!", "Can you still see my horns?"],
        plain: ["Just scales today.", "Free horns!"],
        doze: ["Sleeping on my gold…", "Wake me for snacks."],
        fish: ["Grilled or raw?", "No fire near water…"],
        trophy: ["A {thing} for my hoard!", "I caught a {thing}!"],
        bubbles: ["They don't burn!", "Pop pop pop!"],
        skate: ["Hot wheels!", "Vroooom!"],
    },
};
