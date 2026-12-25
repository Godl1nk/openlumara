# Puppets

A little puppet made of blocks that lives on the message box. It follows what the AI is doing, roams
around when nothing is going on, and can be petted, poked, dragged and dressed up. It runs only in
the browser: no AI, no server, no tokens.

It does not wait for you: every few seconds it may do something, and a trip away from the message box
comes at least every minute or so. After three minutes without a sign of you it naps for 45 seconds.

Settings → Your Modules → Puppets: which puppet (or a different one every day), whether it leaves the
message box, whether it talks. The box at the top shows the one you are looking at, and it can be played
with there too. What you save counts at once, in other open tabs when they load again. Typing "hey mochi"
in the message box calls another one right away; it stays in that browser until the setting changes or
you send it back in the settings.

| Puppet | Who | Words for its own moves |
| --- | --- | --- |
| Clawd | Claude's little orange friend | `lego` `juggle` `crab` `blocks` |
| Mochi | a calico cat | `meow` `laser` `zoomies` `yarn` `cardboard` `bad cat` `sushi` |
| Bolt | a robot with rocket feet, flies | `beep` `launch` `fly` `reboot` `battery` `juggle` `moonwalk` `i love you` |
| Ember | a baby dragon, flies | `fire` `roar` `fly` `achoo` `marshmallow` `gold` `treasure` |
| Ajax | a tiny hero with a big shield | `shield` `spear` `sparta` `march` `charge` `hero` `frisbee` `gym` `statue` |

All of them know `pizza` `cookie` `hungry` `good night` `sleepy` `fishing` `bubbles` `skateboard`
`dance` `party` `wizard` `music`.

## Files

| File | What it does |
| --- | --- |
| `webui/assets/js/cast_v2.js` | which puppet is on the message box, and the preview in the settings |
| `webui/assets/js/engine_v5.js` | where a puppet stands, what it does and says; the same for all |
| `webui/assets/js/props_v2.js` | what any puppet can hold or wear, made of blocks |
| `webui/assets/css/base_v4.css` | blocks, moves of the whole body, speech bubble |
| `webui/assets/css/parts_v1.css` | how arms, legs and faces move in every pose |
| `webui/assets/css/preview_v1.css` | the preview |
| `webui/assets/js/puppets/<name>_v1.js` | one puppet: its body, own moves and things, character and lines |
| `webui/assets/css/puppets/<name>_v1.css` | where its parts are, and how its own moves look |

Raise the number in a file's name when you change it, or browsers keep the old one.

## Add a puppet

Add the last two files. The name shows up in the settings by itself; restart OpenLumara once.

```js
(window.puppets ??= {}).robot = {
    about: "a small test robot",  // shown in the settings
    size: [13, 9],                // width and height in blocks
    hands: [6.5, 5, 3],           // x, y, z between its hands: things it holds go here
    head: [6.5, 1, 0],            // the top of its head: hats go here, about 8 blocks wide
    build: box =>
        box([3, 6, 0, 2, 3, 2, "#5b6b7d"], "puppet-leg") + box([8, 6, 0, 2, 3, 2, "#5b6b7d"], "puppet-leg") +
        '<div class="puppet-top">' +
        box([0, 3, 0, 2, 2, 2, "#5b6b7d"], "puppet-arm") + box([11, 3, 0, 2, 2, 2, "#5b6b7d"], "puppet-arm") +
        box([2, 1, 0, 9, 6, 4.6, "#8fa3b8"], "puppet-face", '<i class="puppet-eye"></i><i class="puppet-eye"></i>') +
        '<div class="puppet-head"></div></div>',

    moves: { tilt: 900 },  // how long its stylesheet takes for each of its own moves
    // own moves of several steps; what they are made with is `stage` in engine_v5.js
    stunts: ({ pose, say, ride, home, farEnd }) => ({
        beep: () => [() => { say("beep"); return pose("tilt"); }, ride("skate", farEnd()), ride("skate", home())],
    }),
    idle: ["beep", "secret"],
    secrets: ["beep"],
    pokes: ["hop", "beep"],  // one after another, for each click
    lines: { idle: ["Beep."], beep: ["Boop!"] },
};
```

`box([x, y, z, width, height, depth, colour], class, front)` is one block. `x` and `y` are its top left
corner, `z` its middle, all in blocks. `front` is what is painted on its front, such as eyes.

With these classes it can do everything the others do: `.puppet-leg`, then `.puppet-top` with its left
and its right `.puppet-arm` first, and `.puppet-face` with two `.puppet-eye`. If its arms or face are
somewhere else than Clawd's, set the numbers at the top of `parts_v1.css` in its own stylesheet.

`idle`, `secrets` and `words` come on top of what every puppet does (`IDLE`, `SECRETS` and `WORDS` in
the engine); half of what it does is its own. These are optional: `words` (typed in the message box),
`props` (its own things), `holds` and `wears` (what goes with a move or job), `hello`, `wakeUp`, and
`flies: true` for those who go through the air and may `soar`. Leave out lines it should not say; all
kinds are in `mochi_v1.js` and the others.

In its stylesheet, start each rule with what the engine sets on `.puppet`: `data-act`, `data-job`
(`reading` `thinking` `tools` `writing` `waiting` `mail` `nap`), `data-walk`, `data-hang`,
`data-blink`, and `--look-x` and `--look-y` for the eyes. `--px` is one block. Give own moves names no
other puppet uses. Move parts with `translate` and `rotate`: their `transform` is what puts them in
place. Animate nothing but those, `scale`, `transform`, `opacity` and `visibility`, and give keyframes
for `::before` and `::after` a `from`: then the graphics card does the work. Anything else is drawn
again for every frame. Moves without an end go in steps.

To try a move, in the browser's console:

```js
window.dispatchEvent(new CustomEvent("puppet-do", { detail: "eat pizza" }));
```
