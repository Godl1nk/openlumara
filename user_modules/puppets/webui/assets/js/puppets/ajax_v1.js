// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 21:15 +08:00 harness:Claude
// Ajax, a tiny Greek hero with a big shield. Cape, crest and own moves are in css/puppets/ajax_v1.css
(window.puppets ??= {}).ajax = {
    about: "a tiny hero with a very big shield",
    size: [14, 12],
    hands: [7, 8.4, 3.2],
    head: [7, 2.4, 0],
    build(box) {
        const bronze = "#d9a24e";
        const gold = "#f0c878";
        const skin = "#c98a5e";
        const red = "#c8372f";
        const leg = x => box([x, 9.8, 0.4, 1.9, 2.2, 2.2, bronze], "puppet-leg");
        const face = '<i class="ajax-visor"></i><i class="puppet-eye"></i><i class="puppet-eye"></i>';
        const shield = box([0, 6.6, 2.3, 3.8, 3.8, 0.7, red], "", '<i class="ajax-mark"></i>') + box([0.7, 5.9, 2.2, 2.4, 5.2, 0.6, gold]) +
            box([-0.7, 7.3, 2.2, 5.2, 2.4, 0.6, gold]);
        return leg(4.5) + leg(7.6) +
            '<div class="puppet-top">' +
            `<div class="puppet-arm">${box([1.4, 7.4, 0.6, 2.2, 2.2, 2.2, skin])}<div class="ajax-shield">${shield}</div></div>` +
            box([10.4, 7.4, 0.6, 2.2, 2.2, 2.2, skin], "puppet-arm") +
            box([3.8, 7.2, 0, 6.4, 2.9, 3.6, bronze], "", '<i class="ajax-chest"></i>') +
            '<div class="ajax-cape">' + box([3.4, 7, -2.3, 7.2, 4.4, 0.5, "#a62a26"]) + "</div>" +
            box([2.5, 2.4, 0, 9, 5, 5.2, bronze], "puppet-face", face) + box([2.4, 2.3, 0.1, 9.2, 0.8, 5.4, gold]) +
            '<div class="ajax-crest">' +
            box([6, 1.2, 0, 2, 1.3, 6.8, red]) + box([6, -0.2, -0.2, 2, 1.5, 5.2, "#e2493f"]) + box([6, 2.4, -3.3, 2, 3.4, 1.4, red]) +
            '</div><div class="puppet-head"></div></div>';
    },

    moves: {
        salute: 1400, guard: 1900, thrust: 1600, flex: 2100, heroic: 2600, kick: 1500,
        discus: 2800, lift: 3800, statue: 4600, polish: 2600,
    },
    stunts: ({ walk, ride, pose, say, linger, home, farEnd }) => ({
        march: () => [() => { say("march"); return ride("march", farEnd(), 60)(); }, () => pose("salute"), ride("march", home(), 60)],
        charge: () => [
            () => { say("guard"); return pose("guard"); }, () => { say("charge", {}, true); return ride("charge", farEnd(), 12)(); },
            () => pose("stomp"), () => walk(home()),
        ],
        thisIs: () => [() => { say("kick", {}, true); return pose("kick"); }, linger],
        pose: () => [() => { say("heroic"); return pose("heroic"); }],
        muscles: () => [() => { say("flex"); return pose("flex"); }],
        spear: () => [() => { say("spear"); return pose("thrust"); }],
        throwShield: () => [() => { say("discus"); return pose("discus"); }, () => { say("caughtIt"); return pose("cheer"); }],
        train: () => [() => { say("train"); return pose("lift"); }, () => { say("trained"); return pose("flex"); }],
        // so still you could put him in a museum
        beStatue: () => [() => { say("statue"); return pose("statue"); }, () => pose("startle")],
        shine: () => [() => { say("polish"); return pose("polish"); }, () => pose("guard")],
    }),
    idle: ["salute", "salute", "guard", "spear", "spear", "muscles", "pose", "pose", "march", "march", "charge", "thisIs", "secret", "secret"],
    secrets: ["throwShield", "throwShield", "train", "beStatue", "shine"],
    words: {
        shield: "guard", aegis: "guard", spear: "spear", sparta: "thisIs", charge: "charge", march: "march", gym: "train", statue: "beStatue", hero: "pose", frisbee: "throwShield",
    },
    pokes: ["guard", "muscles", "love", "salute"],
    hello: "salute",
    wakeUp: "salute",

    holds: {
        thrust: "spear", lift: "barbell", discus: "flying shield", polish: "cloth", sip: "goblet",
        munch: ["grapes", "grapes", "melon", "cookie"], trophy: ["fish", "boot", "star", "star"],
    },
    props: {
        spear: [
            [4.3, -0.4, 1, 0.6, 0.6, 14, "#94633f"], [4.1, -0.6, 8.6, 1, 1, 1.6, "#c9ccd3"], [4.35, -0.35, 9.8, 0.5, 0.5, 1.2, "#eef0f4"], [4.1, -0.6, 7.4, 1, 1, 0.8, "#c8372f"],
        ],
        barbell: [
            [-6, -0.3, 0.6, 12, 0.6, 0.6, "#aeb2bb"], [-7, -1.7, 0.6, 1.2, 3.4, 3.4, "#3a3d47"], [5.8, -1.7, 0.6, 1.2, 3.4, 3.4, "#3a3d47"],
            [-7.7, -1.1, 0.6, 0.8, 2.2, 2.2, "#c8372f"], [6.9, -1.1, 0.6, 0.8, 2.2, 2.2, "#c8372f"],
        ],
        "flying shield": [
            [-1.9, -1.9, 0, 3.8, 3.8, 0.7, "#c8372f"], [-1.2, -2.6, -0.1, 2.4, 5.2, 0.6, "#f0c878"], [-2.6, -1.2, -0.1, 5.2, 2.4, 0.6, "#f0c878"],
        ],
        cloth: [[-4.6, -1.6, 1.4, 2, 1.8, 0.6, "#f5f3ec"], [-4.3, 0.1, 1.4, 1.4, 0.6, 0.6, "#d9d6cb"]],
        goblet: [
            [3.7, -1.9, 1.2, 2.2, 1.8, 2.2, "#f0c878"], [3.9, -2, 1.2, 1.8, 0.2, 1.8, "#7a2440"], [4.5, -0.2, 1.2, 0.7, 1, 0.7, "#d9a24e"], [4, 0.7, 1.2, 1.7, 0.4, 1.7, "#d9a24e"],
        ],
        grapes: [
            [-1.9, -1.4, 1.4, 1.3, 1.3, 1.3, "#7a4fa3", "bite-1"], [-0.6, -1.4, 1.6, 1.3, 1.3, 1.3, "#8d62b8", "bite-2"], [0.7, -1.4, 1.4, 1.3, 1.3, 1.3, "#7a4fa3", "bite-3"],
            [-1.2, -0.2, 1.5, 1.3, 1.3, 1.3, "#8d62b8", "bite-1"], [0.1, -0.2, 1.5, 1.3, 1.3, 1.3, "#7a4fa3", "bite-3"], [-0.6, 1, 1.4, 1.2, 1.2, 1.2, "#8d62b8", "bite-2"],
            [-0.3, -2.4, 1.4, 0.6, 1.1, 0.6, "#4d9a55", "bite-2"],
        ],
    },

    lines: {
        hello: ["Hail, friend!", "Ajax, at your service!", "Your guard has arrived.", "By Zeus, a visitor!"],
        idle: [
            "No bug shall pass.", "I stand guard. You type.", "My shield is bigger than me. Good.", "I once fought a pop-up.", "Glory to the message box!",
            "My crest needs no gel.", "Today I'll be brave. Again.", "Which way to Olympus?", "A hero also drinks water.", "Honour! Glory! Autosave!",
            "Type “gym”. Train with me.", "Type “hey clawd”. He's all right.",
        ],
        late: ["Even heroes sleep.", "I'll take the night watch.", "Rest. I guard the tabs."],
        poke: ["Ha! Blocked!", "You strike well!", "Have at you!", "A worthy poke."],
        love: ["Even heroes need hugs.", "My armour is blushing.", "Tell no one."],
        dizzy: ["Is this… the underworld?", "Which way… is honour?"],
        held: ["I fly like Pegasus!", "Unhand me! Actually, don't.", "To Olympus!"],
        dropped: ["A hero's landing!", "New post secured."],
        wake: ["To arms! …Oh, it's you.", "I was guarding with my eyes shut."],
        files: ["Tribute!", "Reinforcements?"],
        sent: ["Swift as Hermes!", "The message is away!"],
        done: ["Victory!", "It is done! Sing of it!", "Another glorious reply."],
        waiting: ["The oracle asks YOU.", "Your command, friend?"],
        mail: ["A messenger! News of “{title}”!"],
        icon: ["I hold {place}!", "{place} is ours!", "The high ground."],
        button: ["Is this a catapult?", "I sense a trap.", "Hop!"],
        hang: ["A hero… never… lets go…", "Arm day."],
        perch: ["The watchtower.", "I see all from here.", "Nothing gets past."],
        edge: ["The end of the world!", "The border is safe."],
        flee: ["Tactical retreat!", "Fall back!"],
        march: ["Left, right, left, right.", "On patrol!", "Hup, hup, hup."],
        guard: ["Shield up!", "None shall pass!"],
        charge: ["CHAAARGE!", "FOR GLORY!"],
        kick: ["THIS! IS! AEGIS!"],
        heroic: ["Paint me like this.", "Feel that wind?", "Hero pose. Hold it."],
        flex: ["Forged at Olympus.", "Behold!", "Leg day was yesterday."],
        spear: ["Hyah!", "Take that, bug!", "Thrust and… thrust!"],
        discus: ["Mind your heads!", "And… it comes back!"],
        caughtIt: ["Every time!", "Gold medal!"],
        train: ["One… two…", "For strength!"],
        trained: ["Stronger already.", "Personal best!"],
        statue: ["Don't mind me. I'm marble.", "Museum mode."],
        polish: ["A clean shield is a strong shield.", "I can see my face in it."],
        eat: ["A feast!", "Food of the gods."],
        full: ["A worthy meal.", "Fit for a hero."],
        outfit: ["My {thing}, fit for battle!", "Behold: {thing}!", "The {thing} of legend."],
        plain: ["The crest returns!", "Nothing beats bronze."],
        doze: ["Guard duty… zzz…", "Wake me for glory."],
        fish: ["Poseidon, be kind.", "Patience is a weapon."],
        trophy: ["A {thing}! Bards will sing!", "I bested a {thing}!"],
        bubbles: ["Tiny shields!", "They fall before me."],
        skate: ["My chariot!", "Onward!"],
    },
};
