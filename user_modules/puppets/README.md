# Puppets

A little puppet made of blocks that lives on the message box. It follows what the AI is doing, roams
around when nothing is going on, and can be petted, poked, dragged and dressed up. It runs only in
the browser: no AI, no server, no tokens.

It does not wait for you: every few seconds it may do something, and a trip away from the message box
comes at least every minute or so. After three minutes without a sign of you it naps for 45 seconds.

Settings → Your Modules → Puppets: which puppet, whether it leaves the message box, whether it talks.

## Files

| File | What it does |
| --- | --- |
| `webui/assets/js/engine_v2.js` | where a puppet stands, what it does and says; the same for all |
| `webui/assets/js/props_v1.js` | everything to hold or wear, made of blocks |
| `webui/assets/css/base_v2.css` | blocks, moves of the whole body, speech bubble |
| `webui/assets/js/puppets/<name>_v1.js` | one puppet: its body, character and lines |
| `webui/assets/css/puppets/<name>_v1.css` | how the parts of that puppet move |

Raise the number in a file's name when you change it, or browsers keep the old one.

## Add a puppet

Add the last two files. The name shows up in the settings by itself; restart OpenLumara once.

```js
(window.puppets ??= {}).robot = {
    size: [9, 10],       // width and height in blocks
    hands: [4.5, 6, 3],  // x, y, z between its hands: things it holds go here
    head: [4.5, 0, 0],   // the top of its head: hats go here
    build: box =>
        box([1, 0, 0, 7, 7, 4, "#8fa3b8"], "robot-body", '<i class="robot-eye"></i>') +
        box([2, 7, 0, 2, 3, 2, "#5b6b7d"]) + box([5, 7, 0, 2, 3, 2, "#5b6b7d"]) +
        '<div class="puppet-head"></div>',

    moves: { beep: 900 },                  // its own moves and how long the stylesheet takes for them
    idle: ["beep", "hop", "stroll", "climbIcons", "secret"],
    secrets: ["eat", "fish"],
    words: { oil: "eat cookie" },          // typed in the message box
    wardrobe: ["cap", "crown"],            // names in props_v1.js
    pokes: ["hop", "cheer"],               // one after another, for each click
    lines: { idle: ["Beep."], poke: ["Boop."] },
};
```

`box([x, y, z, width, height, depth, colour], class, front)` is one block. `x` and `y` are its top left
corner, `z` its middle, all in blocks. `front` is what is painted on its front, such as eyes. Only
`size`, `hands`, `head`, `build`, `idle`, `secrets`, `wardrobe` and `pokes` are needed.

Moves every puppet has: `hop` `stomp` `cheer` `love` `dizzy` `startle` `stroll` `lap` `hide`
`climbIcons` `hang` `playButton` `perch`, and the secrets `eat` `dressUp` `doze` `fish` `blowBubbles`
`skate`. Kinds of lines are those in `clawd_v1.js`; leave out what it should not say.

In its stylesheet, start each rule with what the engine sets on `.puppet`: `data-act`, `data-job`
(`reading` `thinking` `tools` `writing` `waiting` `mail` `nap`), `data-walk`, `data-hang`,
`data-blink`, and `--look-x` and `--look-y` for the eyes. `--px` is one block. Move parts with
`translate` and `rotate`: their `transform` is what puts them in place. Animate nothing but those,
`transform` and `opacity`, and give keyframes for `::before` and `::after` a `from`: then the graphics
card does the work. Anything else is drawn again for every frame.

To try a move, in the browser's console:

```js
window.dispatchEvent(new CustomEvent("puppet-do", { detail: "eat pizza" }));
```
