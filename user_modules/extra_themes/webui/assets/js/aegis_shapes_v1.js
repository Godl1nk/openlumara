// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:40 +08:00 harness:Claude
/* What the Aegis theme draws: cracks in the stone, emblems, the pillar, marching soldiers and embers.
 * Nothing here touches the page: the aegis_theme script puts it there, custom-aegis.css colours and moves it. */
(() => {
    let drawn = 0;
    const round = value => +value.toFixed(1);
    const radians = degrees => degrees * Math.PI / 180;
    const line = points => "M" + points.map(([x, y]) => `${round(x)} ${round(y)}`).join("L");
    const around = (radius, degrees, x = 262, y = 262) => [x + Math.cos(radians(degrees)) * radius, y + Math.sin(radians(degrees)) * radius];

    function randomFrom(text) {
        let seed = 7;
        for (const letter of String(text)) seed = (seed * 31 + letter.charCodeAt(0)) % 2147483647;
        return () => (seed = seed * 16807 % 2147483647) / 2147483647;
    }

    // The stone is a crooked honeycomb of plates. A crack follows the edges of the plates in from a side
    // of the page and thins out into hairlines; `gold` ones are filled like a mended bowl.
    function cracks(width, height, starts, seed) {
        const random = randomFrom(seed);
        const plate = Math.min(62, 34 + width / 40);
        const corners = new Map();
        const edges = new Map();
        const used = new Set();

        const corner = (column, row) => {
            const key = `${column},${row}`;
            if (!corners.has(key)) corners.set(key, [
                (column - 3) * plate * 0.866 + (random() - 0.5) * plate * 0.78,
                (row - 2) * plate * 1.5 + ((column + row) % 2 ? 0.25 : -0.25) * plate + (random() - 0.5) * plate * 0.78,
            ]);
            return key;
        };
        const neighbours = key => {
            const [column, row] = key.split(",").map(Number);
            return [corner(column - 1, row), corner(column + 1, row), corner(column, row + ((column + row) % 2 ? 1 : -1))];
        };
        const name = (from, to) => [from, to].sort().join("|");
        const edge = (from, to) => {
            const key = name(from, to);
            if (!edges.has(key)) {
                let points = key.split("|").map(end => corners.get(end));
                for (let pass = 0; pass < 3; pass++) points = points.flatMap((point, i) => {
                    if (!i) return [point];
                    const before = points[i - 1];
                    const push = (random() - 0.5) * 0.34;
                    return [[(point[0] + before[0]) / 2 - (point[1] - before[1]) * push, (point[1] + before[1]) / 2 + (point[0] - before[0]) * push], point];
                });
                edges.set(key, points);
            }
            return key.startsWith(from + "|") ? edges.get(key) : [...edges.get(key)].reverse();
        };
        const take = (from, to) => !used.has(name(from, to)) && used.add(name(from, to));

        for (let column = 0; column < width / plate / 0.866 + 6; column++) {
            for (let row = 0; row < height / plate / 1.5 + 5; row++) corner(column, row);
        }

        const mains = [];
        const hairs = [[], []];
        const fills = [];
        const spread = (from, depth) => {
            for (const to of neighbours(from)) {
                if (random() > 0.74 - depth * 0.15 || !take(from, to)) continue;
                const points = edge(from, to);
                const whole = random() < 0.7;
                hairs[depth - 1].push(line(whole ? points : points.slice(0, 5)));
                if (whole && depth < 2) spread(to, depth + 1);
            }
        };
        const ribbon = points => {
            const left = [], right = [];
            points.forEach(([x, y], i) => {
                const [nextX, nextY] = points[Math.min(i + 1, points.length - 1)], [lastX, lastY] = points[Math.max(i - 1, 0)];
                const turn = Math.atan2(nextY - lastY, nextX - lastX) + Math.PI / 2;
                const half = 1.5 * (0.3 + random() * 0.9) * Math.min(1, (points.length - 1 - i) / points.length * 1.9 + 0.06);
                left.push([x + Math.cos(turn) * half, y + Math.sin(turn) * half]);
                right.unshift([x - Math.cos(turn) * half, y - Math.sin(turn) * half]);
            });
            return line([...left, ...right]) + "Z";
        };

        // from just outside the page, so a crack doesn't start in the middle of nothing
        const outside = (part, size) => part * size + (part === 1 ? plate : part === 0 ? -plate : 0);
        for (const { x, y, towards, length, golden } of starts) {
            let here = [...corners].reduce((best, [key, [a, b]]) => {
                const far = Math.hypot(a - outside(x, width), b - outside(y, height));
                return far < best[1] ? [key, far] : best;
            }, ["", Infinity])[0];
            const path = [corners.get(here)];
            const passed = [here];
            for (let done = 0; done < length;) {
                const [a, b] = corners.get(here);
                const next = neighbours(here).filter(key => !passed.includes(key)).map(key => {
                    const [c, d] = corners.get(key), long = Math.hypot(c - a, d - b);
                    return { key, long, fit: ((c - a) * Math.cos(radians(towards)) + (d - b) * Math.sin(radians(towards))) / long + random() * 0.5 };
                }).sort((p, q) => q.fit - p.fit)[0];
                if (!next) break;
                take(here, next.key);
                path.push(...edge(here, next.key).slice(1));
                done += next.long;
                here = next.key;
                passed.push(here);
            }
            mains.push(line(path));
            passed.slice(0, Math.ceil(passed.length * 0.8)).forEach(key => spread(key, 1));
            if (golden) {
                const filled = path.slice(0, Math.ceil(path.length * 0.86));
                fills.push({ shape: ribbon(filled), vein: line(filled) });
            }
        }
        // all plates, for the light that follows the mouse
        let plates = "";
        for (const key of [...corners.keys()]) {
            const [column, row] = key.split(",").map(Number);
            plates += line(edge(key, corner(column + 1, row)));
            if ((column + row) % 2) plates += line(edge(key, corner(column, row + 1)));
        }

        const id = `aegis-${++drawn}`;
        const sheet = (name, body) => `<svg class="${name}" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" fill="none" stroke-linejoin="round" stroke-linecap="round">${body}</svg>`;
        return {
            cracks: sheet("aegis-cracks", `
                <defs>${fills.map(({ vein }, i) => `<mask id="${id}-${i}" maskUnits="userSpaceOnUse" x="-99" y="-99" width="${width + 198}" height="${height + 198}"><path class="aegis-pour" pathLength="1" d="${vein}"/></mask>`).join("")}</defs>
                <path class="aegis-crack-edge" d="${[...mains, ...hairs.flat()].join("")}" transform="translate(.8 1)"/>
                ${mains.map(d => `<path class="aegis-crack aegis-main" pathLength="1" d="${d}"/>`).join("")}
                ${hairs.map((paths, i) => `<path class="aegis-crack aegis-hair" d="${paths.join("")}" stroke-width="${[0.8, 0.55][i]}" opacity="${[0.8, 0.55][i]}"/>`).join("")}
                ${fills.map(({ shape }, i) => `<path class="aegis-gold" mask="url(#${id}-${i})" d="${shape}"/>`).join("")}`),
            veins: sheet("aegis-veins", fills.map(({ vein }) => `<path d="${vein}"/>`).join("")),
            // wide and faint strokes over each other look like a glow and cost less than a blur
            glow: sheet("aegis-glow", [16, 10, 5].map(wide => `<path stroke-width="${wide}" d="${fills.map(({ vein }) => vein).join("")}"/>`).join("")),
            plates: sheet("aegis-plates", `<path d="${plates}"/>`),
        };
    }

    // where cracks come in. a chat only gets two on the right, clear of the text
    function crackStarts(width, random, isStart) {
        const phone = width < 700;
        const shift = () => (random() - 0.5) * 0.12;
        if (!isStart) return [
            { x: 1, y: 0.22 + shift(), towards: 145, length: phone ? 80 : 300, golden: true },
            { x: 1, y: 0.72 + shift(), towards: 205, length: phone ? 60 : 230, golden: true },
        ];
        const flip = random() < 0.5;
        const side = flip ? x => 1 - x : x => x;
        const lean = flip ? towards => 180 - towards : towards => towards;
        return [
            { x: side(1), y: 0.12 + shift(), towards: lean(150), length: phone ? 190 : 420, golden: true },
            { x: side(0), y: 0.8 + shift(), towards: lean(-22), length: phone ? 150 : 430, golden: true },
            { x: side(1), y: 0.72 + shift(), towards: lean(205), length: phone ? 90 : 240, golden: !phone },
            { x: side(0.28) + shift(), y: 0, towards: lean(80), length: phone ? 60 : 130 },
            { x: side(0.46) + shift(), y: 1, towards: lean(-80), length: phone ? 0 : 100 },
        ].filter(start => start.length);
    }

    /* ---------- emblems, in a 524 x 524 square ---------- */
    const HELMET = "M404 246C398 176 344 134 272 134 196 134 146 188 144 260 143 312 134 344 100 388L202 402C226 406 238 418 246 436L352 480C346 440 350 404 370 366L364 352C322 348 284 334 256 302L374 276 386 352 414 380Z";
    const HELMET_TRIM = "M404 246 414 380 386 352 374 276 256 302C284 334 322 348 364 352L370 366C350 404 346 440 352 480L330 471C326 436 330 402 344 372 296 364 252 340 222 296L392 250Z";

    // a brush of hairs standing on an arc, longest a little past the middle
    function brush({ x = 262, y = 262, radius, from, to, long, lean = 0 }) {
        const count = Math.round(Math.abs(to - from) / 2.2);
        const tips = [];
        let hairs = "";
        for (let i = 0; i <= count; i++) {
            const part = i / count;
            const angle = from + (to - from) * part;
            const tip = radius + long * (0.55 + 0.45 * Math.sin(Math.PI * Math.min(1, part * 0.86 + 0.1))) + (i % 4 === 0 ? 7 : i % 2 ? -5 : 0);
            const bend = lean * (0.4 + part);
            const [a, b] = around(radius, angle, x, y), [c, d] = around((radius + tip) / 2, angle - bend * 0.32, x, y), [e, f] = around(tip, angle - bend, x, y);
            tips.push([e, f]);
            hairs += `M${round(a)} ${round(b)}Q${round(c)} ${round(d)} ${round(e)} ${round(f)}`;
        }
        const root = [around(radius, from, x, y), around(radius, to, x, y)];
        return { hairs, area: line([root[0], ...tips, root[1]]) + "Z" };
    }

    // standing upright around 0,0; `area` is its outline, to hide what lies behind
    const axe = (() => {
        let blades = "", wrap = "";
        for (const side of [1, -1]) blades += `M${4 * side}-170C${20 * side}-172 ${40 * side}-186 ${58 * side}-208 ${76 * side}-176 ${76 * side}-124 ${58 * side}-92 ${40 * side}-114 ${20 * side}-128 ${4 * side}-130M${52 * side}-196C${65 * side}-170 ${65 * side}-130 ${52 * side}-104M${14 * side}-163C${26 * side}-166 ${38 * side}-174 ${48 * side}-184 ${57 * side}-164 ${57 * side}-136 ${48 * side}-116 ${38 * side}-126 ${26 * side}-134 ${14 * side}-137Z`;
        for (let y = 96; y < 168; y += 9) wrap += `M-4 ${y}L4 ${y + 9}M4 ${y}L-4 ${y + 9}`;
        return {
            lines: `${blades}M-4-184V178M4-184V178M-7-176H7M-7-124H7M-4-184 0-204 4-184ZM-6 92H6M-6 172H6M0 178a7 7 0 1 0 .1 0Z`,
            fine: `${wrap}M30-156a6 6 0 1 0 .1 0M-30-156a6 6 0 1 0 .1 0`,
            area: "M4-170C20-172 40-186 58-208 76-176 76-124 58-92 40-114 20-128 4-130V178H-4V-130C-20-128-40-114-58-92-76-124-76-176-58-208-40-186-20-172-4-170V-184L0-204 4-184Z",
        };
    })();
    const spear = {
        lines: "M0-262C11-240 16-222 15-204L6-184H-6L-15-204C-16-222-11-240 0-262ZM-3.500-184V212M3.500-184V212M-8-176H8M-8-168H8M-7 212H7L0 246ZM-7 40H7M-7 72H7",
        fine: "M0-250V-186M-3 44 3 50M-3 50 3 56M-3 56 3 62M-3 62 3 68",
        area: "M0-262C11-240 16-222 15-204L6-184V212H-6V-184L-15-204C-16-222-11-240 0-262Z",
    };
    const sword = {
        lines: "M0-268C14-246 18-214 13-176 8-130 9-40 11 120H-11C-9-40-8-130-13-176-18-214-14-246 0-268ZM-34 120H34L27 133H-27ZM-6 133V184M6 133V184M-6 184H6M0 184a11 9 0 1 0 .1 0Z",
        fine: "M0-250V112M-6 141 6 149M-6 151 6 159M-6 161 6 169M-6 171 6 179",
        area: "M0-268C14-246 18-214 13-176 8-130 9-40 11 120H34L27 133H6V204H-6V133H-27L-34 120H-11C-9-40-8-130-13-176-18-214-14-246 0-268Z",
    };

    function ticks() {
        let marks = "";
        for (let i = 0; i < 120; i++) marks += line([around(196, i * 3), around(i % 5 ? 200 : 206, i * 3)]);
        return marks;
    }

    function keyPattern(inner, outer, count) {
        const unit = [[0, 0], [0, 1], [0.76, 1], [0.76, 0.28], [0.34, 0.28], [0.34, 0.64], [0.54, 0.64]];
        let path = "";
        for (let i = 0; i < count; i++) path += line(unit.map(([along, across]) => around(inner + (outer - inner) * across, (i + along) / count * 360)));
        return path;
    }

    function laurel() {
        let stems = "", leaves = "";
        for (const side of [1, -1]) {
            const at = degrees => 90 - side * degrees;
            stems += line(Array.from({ length: 24 }, (_, i) => around(204, at(6 + i * 3.6))));
            for (let i = 0; i < 9; i++) for (const out of [1, -1]) {
                const [x, y] = around(204, at(14 + i * 8.6 + (out > 0 ? 3 : 0)));
                const turn = at(14 + i * 8.6) - side * (90 + out * 34);
                leaves += `<path pathLength="1" transform="translate(${round(x)} ${round(y)}) rotate(${round(turn)})" d="M0 0C7-9 21-11 33-3 24 6 9 8 0 0ZM5-1 25-3"/>`;
            }
        }
        return { stems, leaves };
    }

    const profile = "translate(262 262) scale(.66) translate(-248 -248)";
    const EMBLEMS = [
        // helmet from the side, two axes, a ring with fine marks
        () => {
            const crest = brush({ radius: 151, from: -57, to: -196, long: 118, lean: 14 });
            const band = `${arc(134, -57, 164)}${arc(151, -57, 164)}${line([around(134, -57), around(151, -57)])}${line([around(134, 164), around(151, 164)])}`;
            return {
                weapon: axe, angle: 43, x: 262, y: 292, scale: 1.3, strike: [262, 40],
                back: `<path d="${arc(190)}${arc(212)}"/>`, wheel: `<path d="${ticks()}"/>`,
                area: `<g transform="${profile}"><path d="${HELMET}"/><path d="${crest.area}"/><path d="M246 296 382 262 398 366 372 420 350 458 300 430 290 330Z"/></g>`,
                front: `<g transform="${profile}" class="aegis-big"><path class="aegis-fine" d="${crest.hairs}"/><path d="${band}"/><path d="${HELMET}"/><path d="${HELMET_TRIM}"/>
                    <path class="aegis-fine" d="M246 296 160 306M214 404C226 372 220 340 202 318M112 384 206 396C230 400 246 412 254 428M284 152C330 156 362 180 378 214M236 262C196 250 176 268 180 288 184 304 206 304 206 288 206 278 194 276 192 284"/></g>`,
            };
        },
        // round shield with the Spartan letter, two spears
        () => ({
            weapon: spear, angle: 45, x: 262, y: 262, scale: 1.02, strike: [262, 72],
            back: "", wheel: `<path class="aegis-fine" d="${keyPattern(127, 147, 30)}"/>`, wheelInFront: true,
            area: `<circle cx="262" cy="262" r="166"/>`,
            front: `<path d="${arc(166)}${arc(156)}"/><path class="aegis-fine" d="${arc(122)}"/><path d="${arc(117)}"/>
                <path d="M262 170 330 344H304L262 236 220 344H194Z"/><path class="aegis-fine" d="M262 192 318 336H309L262 215 215 336H206Z"/>`,
        }),
        // helmet from the front with a crest from ear to ear, two swords, laurel
        () => {
            const crest = brush({ y: 236, radius: 112, from: -166, to: -14, long: 62 });
            const leaves = laurel();
            return {
                weapon: sword, angle: 47, x: 262, y: 300, scale: 1.02, strike: [262, 60],
                back: `<path d="${leaves.stems}"/>${leaves.leaves}`,
                area: `<path d="${crest.area}"/><path d="M262 140C196 140 156 186 156 250V306C156 346 170 380 200 408L240 380H284L324 408C354 380 368 346 368 306V250C368 186 328 140 262 140Z"/>`,
                front: `<path class="aegis-fine" d="${crest.hairs}"/><path d="${arc(112, -166, -14, 262, 236)}${arc(102, -164, -16, 262, 236)}"/>
                    <path d="M262 146C202 146 164 188 164 250V306C164 344 177 374 202 396L240 368V296L196 268C212 252 240 250 254 262L262 276 270 262C284 250 312 252 328 268L284 296V368L322 396C347 374 360 344 360 306V250C360 188 322 146 262 146Z"/>
                    <path class="aegis-fine" d="M262 146V262M176 304C178 338 188 360 204 378M348 304C346 338 336 360 320 378M188 252C200 234 236 230 256 246M336 252C324 234 288 230 268 246M200 206C214 182 236 170 252 168"/>`,
            };
        },
    ];

    function arc(radius, from, to, x = 262, y = 262) {
        if (from === undefined) return `M${x - radius} ${y}a${radius} ${radius} 0 1 1 ${radius * 2} 0a${radius} ${radius} 0 1 1 ${-radius * 2} 0`;
        const [a, b] = around(radius, from, x, y), [c, d] = around(radius, to, x, y);
        return `M${round(a)} ${round(b)}A${radius} ${radius} 0 0 ${to - from < 180 ? 1 : 0} ${round(c)} ${round(d)}`;
    }

    function emblem(kind) {
        const { weapon, angle, x, y, scale, strike, back, wheel, wheelInFront, area, front } = EMBLEMS[kind]();
        const id = `aegis-${++drawn}`;
        const placed = turn => `translate(${x} ${y}) rotate(${turn}) scale(${scale})`;
        const outline = turn => `<path transform="${placed(turn)}" d="${weapon.area}" stroke-width="7"/>`;
        const mask = (name, holes) => `<mask id="${id}-${name}" maskUnits="userSpaceOnUse" x="-60" y="-60" width="644" height="644"><path d="M-60-60H584V584H-60Z" fill="#fff"/><g fill="#000" stroke="#000" stroke-width="14">${holes}</g></mask>`;
        const held = (side, turn) => `<g class="aegis-${side}" style="transform-origin:${x}px ${y}px"><g transform="${placed(turn)}"><path d="${weapon.lines}"/><path class="aegis-fine" d="${weapon.fine}"/></g></g>`;
        const sparks = Array.from({ length: 9 }, (_, i) => line([around(12, i * 40, ...strike), around(i % 2 ? 24 : 34, i * 40, ...strike)])).join("");
        const lines = `<g mask="url(#${id}-front)"><g class="aegis-back" mask="url(#${id}-weapons)">${back}</g><g mask="url(#${id}-right)">${held("left", -angle)}</g>${held("right", angle)}</g><g class="aegis-front">${front}</g>`
            .replaceAll('<path d="', '<path pathLength="1" d="').replaceAll('class="aegis-fine" d="', 'class="aegis-fine" pathLength="1" d="');
        const svg = extra => `<svg viewBox="-22 -20 568 556" fill="none" stroke-linecap="round" stroke-linejoin="round">${extra}</svg>`;
        // the turning part has a sheet of its own. what stands in front of it is cut out of that sheet
        const all = "M-60-60H584V584H-60Z";
        const cut = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-22 -20 568 556"><mask id="a" maskUnits="userSpaceOnUse" x="-60" y="-60" width="644" height="644"><path d="${all}" fill="#fff"/><g stroke="#000" stroke-width="14">${area}${outline(angle)}${outline(-angle)}</g></mask><path mask="url(#a)" d="${all}"/></svg>`;
        const turning = wheel ? `<span class="aegis-wheel"${wheelInFront ? "" : ` style="--cut:url('data:image/svg+xml,${encodeURIComponent(cut)}')"`}><span>${svg(`<g class="aegis-lines" stroke="url(#${id}-gold)">${wheel}</g>`)}</span></span>` : "";
        return (wheelInFront ? "" : turning) + svg(`<defs><linearGradient id="${id}-gold" gradientUnits="userSpaceOnUse" x1="60" y1="20" x2="470" y2="500"><stop class="aegis-tone-1"/><stop class="aegis-tone-2" offset=".5"/><stop class="aegis-tone-3" offset="1"/></linearGradient>
                ${mask("front", area)}${mask("right", outline(angle))}${mask("weapons", outline(angle) + outline(-angle))}</defs>
                <g class="aegis-lines" stroke="url(#${id}-gold)">${lines}</g><path class="aegis-sparks" style="transform-origin:${strike[0]}px ${strike[1]}px" d="${sparks}"/>`)
            + (wheelInFront ? turning : "")
            // the same drawing in white, seen through a narrow window that slides over it
            + `<span class="aegis-shine"><span>${svg(`<g class="aegis-lines">${lines}</g>`)}</span></span>`;
    }

    /* ---------- a pillar with a fire on it, for a column `wide` pixels wide ---------- */
    function spiral(x, y, radius, turns, side) {
        const steps = Math.round(turns * 16);
        return line(Array.from({ length: steps + 1 }, (_, i) => around(radius * (1 - i / steps * 0.86), side > 0 ? -90 + i * 22.5 : -90 - i * 22.5, x, y)));
    }

    const flame = "M20 0C24 12 37 21 34 37 33 46 27 52 20 52S7 46 6 37C5 28 12 24 13 14 16 18 19 13 20 0Z";
    const LEAF = "M0 0C5-7 15-8 23-2 17 5 6 6 0 0ZM3-.500 18-1.500";

    // what is seen of a garland that winds round the shaft: once up over the front in every tile
    function garland() {
        const at = part => [30 - Math.cos(part * Math.PI) * 18, 158 - part * 142 - Math.sin(part * Math.PI * 2) * 11];
        let leaves = "";
        for (let i = 1; i < 11; i++) for (const side of [1, -1]) {
            const part = (i + (side > 0 ? 0 : 0.5)) / 11.5, [x, y] = at(part), [nextX, nextY] = at(part + 0.02);
            const turn = Math.atan2(nextY - y, nextX - x) * 180 / Math.PI + side * 42;
            leaves += `<path transform="translate(${round(x)} ${round(y)}) rotate(${round(turn)}) scale(${round(0.5 + Math.sin(part * Math.PI) * 0.4)})" d="${LEAF}"/>`;
        }
        return `<path d="${line(Array.from({ length: 25 }, (_, i) => at(i / 24)))}"/>${leaves}`;
    }

    function pillar(wide) {
        const id = `aegis-${++drawn}`;
        const piece = (name, height, body) => `<svg class="${name}" viewBox="0 0 60 ${height}" fill="none" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
        const eggs = Array.from({ length: 5 }, (_, i) => `M${17.500 + i * 5} 11.500a2.500 4 0 0 0 5 0`).join("");
        const tongue = (name, body = "") => `<svg class="aegis-flame aegis-flame-${name}" viewBox="0 0 40 52"><path d="${flame}"/>${body}</svg>`;
        const vine = lit => `<svg class="aegis-vine"><rect width="100%" height="100%" fill="url(#${id}${lit})"/></svg>`;
        const tile = lit => `<pattern id="${id}${lit}" class="aegis-garland${lit}" patternUnits="userSpaceOnUse" width="60" height="172" patternTransform="scale(${wide / 60})" fill="none" stroke-linecap="round" stroke-linejoin="round">${garland()}</pattern>`;
        return `<div class="aegis-fire"><span class="aegis-fire-light"></span>${tongue("back")}${tongue("middle")}${tongue("front")}${"<b></b>".repeat(5)}</div>
            ${piece("aegis-bowl", 24, `<path class="aegis-stone-fill" d="M7 2H53V6H50C48 16 40 19 34 20L39 24H21L26 20C20 19 12 16 10 6H7Z"/><path d="M7 2H53V6H7ZM10 6C12 16 20 19 26 20H34C40 19 48 16 50 6M26 20 21 24H39L34 20M16 6C18 11 22 14 27 15M44 6C42 11 38 14 33 15"/>`)}
            ${piece("aegis-capital", 34, `<path class="aegis-stone-fill" d="M3 1H57V6H54C60 12 56 24 48 25H46V34H14V25H12C4 24 0 12 6 6H3Z"/><path d="M3 1H57V6H3ZM13 8.500H47M14 26.500H46M14 30H46M14 34V24M46 34V24"/><path d="${spiral(12, 16, 9, 2.25, -1)}${spiral(48, 16, 9, 2.25, 1)}"/><path class="aegis-fine" d="${eggs}M21 20H39"/>`)}
            <div class="aegis-shaft">
                <svg class="aegis-flutes">${[2, 13, 29, 50, 71, 87, 98].map((x, i) => `<line x1="${x}%" x2="${x}%" y2="100%"${i % 6 ? "" : ' class="aegis-side"'}/>`).join("")}</svg>
                <svg class="aegis-shaft-crack" viewBox="0 0 44 60" fill="none" stroke-linejoin="round"><path d="M0 42 6 38 9 41 15 33 21 32 24 24 31 21 34 13 40 11 44 4"/><path class="aegis-fine" d="M15 33 18 43 15 52M24 24 19 17 21 9M31 21 37 27 38 36"/></svg>
                <svg class="aegis-patterns">${tile("")}${tile("-lit")}</svg>
                ${vine("")}<span class="aegis-climb">${vine("-lit")}</span>
            </div>
            ${piece("aegis-foot", 34, `<path class="aegis-stone-fill" d="M12 1H48C54 1 54 9 48 9L52 13C58 13 58 23 52 23H57V33H3V23H8C2 23 2 13 8 13L12 9C6 9 6 1 12 1Z"/><path d="M12 1H48C54 1 54 9 48 9H12C6 9 6 1 12 1ZM11 11H49M8 13H52C58 13 58 23 52 23H8C2 23 2 13 8 13ZM3 23H57V33H3Z"/><path class="aegis-fine" d="M12 5H48M8 18H52M8 28H52"/>`)}`;
    }

    /* ---------- soldiers on the march, like the ones round a Greek vase ---------- */
    const TROOP = 560;
    const MARCH_HEIGHT = 68;
    // hip to knee and knee to foot, in degrees from straight down, for both legs in each of the four steps
    const STEPS = [[[30, 6], [-24, -38]], [[10, 2], [4, -52]], [[-24, -38], [30, 6]], [[4, -52], [10, 2]]];

    function soldier(step, role) {
        const leg = ([thigh, shin]) => {
            const knee = [20 + Math.sin(radians(thigh)) * 9.5, 38 + Math.cos(radians(thigh)) * 9.5];
            const foot = [knee[0] + Math.sin(radians(shin)) * 10.5, knee[1] + Math.cos(radians(shin)) * 10.5];
            return `${line([[20, 38], knee, foot])}l4-.300`;
        };
        const carried = {
            spear: "M31 56 33 4M31.800 6 33.400-3 34.600 6Z",
            leader: "M28 24 37 17M37 17 45 1M35 13.500 40.500 16.500M38.200 14 45.500.500 41 14.800",
            banner: "M30 56V-3M27.500-3H32.500M30-1H47V17L43.200 13.500 39.400 17 35.600 13.500 31.800 17 30 15.500M34.500 10 38.500 2 42.500 10",
        }[role];
        const crest = role === "leader" ? "M14 3C17-4 27-4 30 3M15.500 5C19 0 25 0 28.500 5" : "M23.500 3.500C16-1 9 5 9.500 17M22.500 6C17 3.500 12.500 8 13 15";
        const cloak = role === "leader" ? "M16 18C10 26 9 36 4 45M16 18C14 28 14 38 11 46M4 45 11 46" : "M16.500 19 14 36";
        const lift = step % 2 ? -1.300 : 0;
        return `<path d="${leg(STEPS[step][0])}${leg(STEPS[step][1])}"/><g transform="translate(0 ${lift})">
            <path d="M22 5C17 5 15.500 9 15.500 13L15 17.500H20.500L21 13.500 25 16.500 25.500 10.500 21.500 11M25.500 10.500C25.500 7 24.500 5 22 5M15.500 36H27L28.500 40.500H14ZM18.500 36V40.500M22 36V40.500M25.500 36V40.500${carried}"/><path class="aegis-fine" d="${crest}${cloak}"/>
            ${role === "banner" ? `<path d="M17 19 16 36M25 19 26.500 36M25 21 30 27"/>` : `<path class="aegis-shield" d="${arc(9.5, undefined, undefined, 23, 27)}"/><path class="aegis-fine" d="${arc(7.3, undefined, undefined, 23, 27)}M19.500 31 23 22 26.500 31"/>`}</g>`;
    }

    // all four steps lie under each other; the page shows one of them at a time
    function march(width) {
        const roles = ["leader", "spear", "spear", "banner", "spear", "spear", "spear", "spear"];
        const id = `aegis-${++drawn}`;
        const troops = Math.ceil(width / TROOP) + 1;
        const rows = STEPS.map((_, step) => `<g id="${id}-${step}">${roles.map((role, i) => `<g transform="translate(${(roles.length - 1 - i) * 46 + 20} ${step * MARCH_HEIGHT + 8})">${soldier(step, role)}</g>`).join("")}</g>${Array.from({ length: troops - 1 }, (_, i) => `<use href="#${id}-${step}" x="${(i + 1) * TROOP}"/>`).join("")}`).join("");
        return `<div class="aegis-column"><svg viewBox="0 0 ${troops * TROOP} ${MARCH_HEIGHT * 4}" width="${troops * TROOP}" height="${MARCH_HEIGHT * 4}" fill="none" stroke-linecap="round" stroke-linejoin="round">${rows}</svg></div>`;
    }

    /* ---------- embers ---------- */
    // three sparks to a swarm: every element that moves costs something while a reply is written
    function embers(swarms) {
        const random = randomFrom("embers");
        const between = (low, high) => round(low + random() * (high - low));
        return Array.from({ length: swarms }, (_, i) => {
            const time = between(12, 22);
            const sparks = Array.from({ length: 3 }, () => `<circle cx="${between(12, 228)}" cy="${between(12, 228)}" r="${between(0.8, 2)}"/>`).join("");
            return `<svg viewBox="0 0 240 240" style="left:${round((i + random()) / swarms * 100 - 8)}%;top:${between(30, 92)}%;--time:${time}s;--delay:-${between(0, time)}s">${sparks}</svg>`;
        }).join("");
    }

    window.AegisShapes = { randomFrom, cracks, crackStarts, emblem, emblemCount: EMBLEMS.length, pillar, march, embers };
})();
