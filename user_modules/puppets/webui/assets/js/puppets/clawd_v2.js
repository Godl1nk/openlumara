// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 11:20 +08:00 harness:Claude
// Clawd, made of a few orange blocks.
(window.puppets ??= {}).clawd = {
    about: "Claude's little orange friend",
    size: [13, 9],
    hands: [6.5, 5, 3],
    head: [6.5, 1, 0],
    // box([x, y, z, width, height, depth, colour], class, what is painted on its front)
    build(box) {
        const clay = "#d97757";
        const leg = (x, z) => box([x, 6, z, 1, 3, 1, clay], "puppet-leg");
        const eyes = '<i class="puppet-eye"></i><i class="puppet-eye"></i>';
        return leg(2, 1) + leg(4, -1) + leg(8, -1) + leg(10, 1) +
            '<div class="puppet-top">' +
            box([0, 3, 0, 2, 2, 2, clay], "puppet-arm") + box([11, 3, 0, 2, 2, 2, clay], "puppet-arm") +
            box([2, 1, 0, 9, 6, 4.6, clay], "puppet-face clawd-body", eyes) +
            '<div class="puppet-head"></div></div>';
    },

    moves: { popApart: 2600, toss: 3600, stack: 5200, snip: 1200 },
    stunts: ({ walk, ride, pose, say, linger, home, farEnd }) => ({
        rebuild: () => [() => { say("rebuild"); return pose("popApart"); }, () => pose("hop")],
        juggle: () => [() => { say("juggle"); return pose("toss"); }],
        // like a crab, claws up
        scuttle: () => [
            () => { say("scuttle"); return pose("snip"); }, ride("scuttle", farEnd(), 34), () => pose("snip"), ride("scuttle", home(), 34),
        ],
        tower: () => [() => { say("tower"); return pose("stack"); }, () => { say("toppled", {}, true); return pose("startle"); }, linger],
    }),
    idle: ["rebuild", "juggle", "scuttle", "scuttle", "secret"],
    secrets: ["tower"],
    words: { juggle: "juggle", crab: "scuttle", blocks: "tower", lego: "rebuild" },
    pokes: ["cheer", "hop", "love", "dance"],
    hello: "wave",
    wakeUp: "stretch",
    holds: { toss: "balls", stack: "tower" },
    props: {
        balls: [
            [-0.8, -5, 0.6, 1.6, 1.6, 1.6, "#62a0c4", "ball-1"], [-0.8, -5, 0.6, 1.6, 1.6, 1.6, "#f3bf4e", "ball-2"], [-0.8, -5, 0.6, 1.6, 1.6, 1.6, "#67b86f", "ball-3"],
        ],
        tower: [
            [-9.6, 1.9, 1, 2.2, 2.1, 2.2, "#62a0c4", "floor-1"], [-9.4, -0.2, 1, 2.2, 2.1, 2.2, "#f3bf4e", "floor-2"], [-9.7, -2.3, 1, 2.2, 2.1, 2.2, "#67b86f", "floor-3"],
            [-9.5, -4.4, 1, 2.2, 2.1, 2.2, "#e4546a", "floor-4"],
        ],
    },

    lines: {
        hello: ["Hi there!", "Hey, you!", "Ready when you are.", "Reporting for duty!"],
        idle: [
            "La la la…", "I like it up here.", "Is it snack time yet?", "Tiny legs, big dreams.", "Beep boop.",
            "I'm 90% rectangle.", "You're doing great.", "Did you save your work?", "Remember to drink some water.",
            "Stretch with me?", "I counted my legs. Still four.", "Type “pizza”. Trust me.", "Type “hey mochi”. She's shy.",
        ],
        late: ["It's late. Sleep soon?", "Just us and the moon.", "Yawn…"],
        poke: ["Hehe!", "Boop!", "That tickles!", "Again!", "Hey, that's my belly."],
        love: ["Aww.", "Best. Day. Ever.", "Don't stop."],
        dizzy: ["Whoa… everything's spinning.", "Too many boops!"],
        held: ["Wheee!", "I can see everything!", "Put me somewhere nice."],
        dropped: ["Nailed it.", "Oof.", "New home!"],
        wake: ["Huh? I'm awake!", "Five more minutes…"],
        files: ["Ooh, for me?", "Drop it here!"],
        sent: ["On it!", "Off it goes!", "Special delivery!"],
        done: ["Ta-da!", "All done!", "Fresh out of the oven."],
        waiting: ["Over to you!", "Psst, a question for you."],
        mail: ["New reply in “{title}”!"],
        icon: ["What's in {place}?", "{place}! Fancy.", "Boing!", "I can see my box from here."],
        button: ["What does this do?", "Not pressing it. Promise.", "Boing!"],
        hang: ["Hang in there!", "Just hanging out.", "Don't look down…"],
        perch: ["Nice view.", "Comfy.", "I'll just sit here a bit."],
        edge: ["End of the box!", "Edge of the world.", "Lap one done."],
        flee: ["Eep!", "Going, going!", "Excuse me!"],
        rebuild: ["Some assembly required.", "Pop! Wait, which leg goes here?", "I'm modular."],
        juggle: ["Don't blink.", "Three at once!"],
        scuttle: ["Snip snip!", "Sideways is a direction.", "Crab mode."],
        tower: ["One more block…", "Steady… steady…"],
        toppled: ["Nooo!", "It was art.", "Structural issues."],
        eat: ["Snack time!", "Nom nom nom.", "I'd share, but…"],
        full: ["So good.", "*burp* Sorry.", "Crumbs? What crumbs?"],
        outfit: ["My {thing}! Thoughts?", "New {thing}, new me.", "Look what was behind the box: {thing}!"],
        plain: ["Back to basics.", "Au naturel."],
        doze: ["Just resting my eyes…", "Night night."],
        fish: ["Shh. I'm fishing.", "Any minute now…"],
        trophy: ["Caught a {thing}!", "A {thing}! Is that good?"],
        bubbles: ["Bubbles!", "So shiny."],
        skate: ["Coming through!", "Wheee!"],
    },
};
