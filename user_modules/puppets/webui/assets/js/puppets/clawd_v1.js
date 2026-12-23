// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 11:20 +08:00 harness:Claude
// Clawd, made of a few orange blocks. How his parts move is in css/puppets/clawd_v2.css
(window.puppets ??= {}).clawd = {
    size: [13, 9],
    hands: [6.5, 5, 3],
    head: [6.5, 1, 0],
    // box([x, y, z, width, height, depth, colour], class, what is painted on its front)
    build(box) {
        const clay = "#d97757";
        const leg = (x, z) => box([x, 6, z, 1, 3, 1, clay], "clawd-leg");
        const eyes = '<i class="clawd-eye"></i><i class="clawd-eye"></i>';
        return leg(2, 1) + leg(4, -1) + leg(8, -1) + leg(10, 1) +
            '<div class="clawd-top">' +
            box([0, 3, 0, 2, 2, 2, clay], "clawd-arm") + box([11, 3, 0, 2, 2, 2, clay], "clawd-arm") +
            box([2, 1, 0, 9, 6, 4.6, clay], "clawd-body", eyes) +
            '<div class="puppet-head"></div></div>';
    },

    // his own moves and how long they take in the stylesheet; the engine has more
    moves: { glance: 1300, wave: 1300, stretch: 1400, sip: 2800, dance: 2400 },
    // one of these every few seconds; twice in the list is twice as often
    idle: [
        "glance", "wave", "hop", "stretch", "sip", "dance", "hide", "stroll", "stroll", "lap",
        "climbIcons", "climbIcons", "hang", "playButton", "perch", "secret", "secret",
    ],
    secrets: ["eat", "eat", "dressUp", "dressUp", "doze", "fish", "blowBubbles", "skate"],
    // typed in the message box; nothing leaves the page
    words: {
        pizza: "eat pizza", cookie: "eat cookie", hungry: "eat", "good night": "doze", sleepy: "doze", fishing: "fish",
        bubbles: "blowBubbles", skateboard: "skate", dance: "dance",
        party: "dressUp party hat", wizard: "dressUp wizard hat", music: "dressUp headphones",
    },
    pokes: ["cheer", "hop", "love", "dance"],
    hello: "wave",
    wakeUp: "stretch",
    wardrobe: ["cap", "crown", "party hat", "headphones", "sunglasses", "wizard hat", "sprout"],

    lines: {
        hello: ["Hi there!", "Hey, you!", "Ready when you are.", "Reporting for duty!"],
        idle: [
            "La la la…", "I like it up here.", "Is it snack time yet?", "Tiny legs, big dreams.", "Beep boop.",
            "I'm 90% rectangle.", "You're doing great.", "Did you save your work?", "Remember to drink some water.",
            "Stretch with me?", "I counted my legs. Still four.", "Type “pizza”. Trust me.",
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
        eat: ["Snack time!", "Nom nom nom.", "I'd share, but…"],
        full: ["So good.", "*burp* Sorry.", "Crumbs? What crumbs?"],
        outfit: ["How's the {thing}?", "New {thing}, new me.", "Found this {thing} behind the box!"],
        plain: ["Back to basics.", "Au naturel."],
        doze: ["Just resting my eyes…", "Night night."],
        fish: ["Shh. I'm fishing.", "Any minute now…"],
        trophy: ["Caught a {thing}!", "A {thing}! Is that good?"],
        bubbles: ["Bubbles!", "So shiny."],
        skate: ["Coming through!", "Wheee!"],
    },
};
