// -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:15 +08:00 harness:Claude
/* The animated backgrounds. A theme picks one in its JSON: "effects": { "type": "petals" }.
 * `fill` makes the things that move, `draw` paints one frame. `trail` fades the last frame instead of clearing it,
 * `overlay` puts it in front of the page, for a theme with solid surfaces.
 * Nothing runs while the page is hidden or when less motion is asked for. */
(() => {
    const TURN = Math.PI * 2;
    const calm = matchMedia("(prefers-reduced-motion: reduce)");
    const pointer = {x: 0, y: 0, speed: 0, active: false};

    let effect = null;
    let canvas = null;
    let ctx = null;
    let frame = 0;
    let last = 0;
    let clock = 0;
    let width = 0;
    let height = 0;
    let items = [];
    let main = "";    // the two colours of the theme
    let second = "";
    let glows = {};

    const rand = (low, high) => low + Math.random() * (high - low);
    const many = (count, make) => Array.from({length: Math.round(count)}, (_, index) => make(index));
    const perArea = (pixels, most) => Math.min(most, width * height / pixels);
    const smaller = () => Math.min(width, height);

    // one drawing of a glow costs less than a gradient for every dot
    function glow(x, y, radius, color) {
        if (!glows[color]) {
            const drawing = glows[color] = document.createElement("canvas");
            drawing.width = drawing.height = 128;
            const brush = drawing.getContext("2d");
            const fade = brush.createRadialGradient(64, 64, 0, 64, 64, 64);
            fade.addColorStop(0, color);
            fade.addColorStop(0.4, color);
            fade.addColorStop(1, "transparent");
            brush.fillStyle = fade;
            brush.fillRect(0, 0, 128, 128);
        }
        ctx.drawImage(glows[color], x - radius, y - radius, radius * 2, radius * 2);
    }

    function dot(x, y, radius) {
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, TURN);
        ctx.fill();
    }

    function ring(x, y, radius) {
        ctx.beginPath();
        ctx.arc(x, y, radius, 0, TURN);
        ctx.stroke();
    }

    function line(x1, y1, x2, y2) {
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
    }

    // `at` gives the point of every step
    function curve(steps, at) {
        ctx.beginPath();
        for (let step = 0; step <= steps; step++) ctx.lineTo(...at(step));
        ctx.stroke();
    }

    // how far off the pointer is, and the direction away from it
    function fromPointer({x, y}, reach) {
        const dx = x - pointer.x;
        const dy = y - pointer.y;
        const distance = Math.hypot(dx, dy);
        return pointer.active && distance > 1 && distance < reach
            ? {near: 1 - distance / reach, dx: dx / distance, dy: dy / distance} : null;
    }

    function pushAway(item, reach, speed) {
        const push = fromPointer(item, reach);
        if (!push) return;
        item.x += push.dx * push.near * speed;
        item.y += push.dy * push.near * speed;
    }

    // Hanami: cherry petals that fall, tumble and make way for the pointer
    const petals = {
        overlay: true,
        fill: () => many(perArea(26000, 70), () => ({
            x: rand(-40, width + 40), y: rand(-height * 0.25, height), radius: rand(3.5, 8), fall: rand(16, 44),
            sway: rand(0.5, 1.5), phase: rand(0, TURN), turn: rand(0, TURN), spin: rand(-0.9, 0.9),
            alpha: rand(0.35, 0.9), color: Math.random() > 0.45 ? main : second,
        })),
        draw(dt) {
            for (const petal of items) {
                petal.y += petal.fall * dt;
                petal.x += Math.sin(clock * petal.sway + petal.phase) * 26 * dt;
                petal.turn += petal.spin * dt;
                pushAway(petal, 150, 150 * dt);
                if (petal.y > height + 24) Object.assign(petal, {x: rand(-40, width + 40), y: -24});
                if (petal.x < -60) petal.x = width + 40;
                else if (petal.x > width + 60) petal.x = -40;
                ctx.globalAlpha = petal.alpha;
                ctx.fillStyle = petal.color;
                ctx.beginPath();
                ctx.ellipse(petal.x, petal.y, petal.radius, petal.radius * 0.52, petal.turn, 0, TURN);
                ctx.fill();
            }
        },
    };

    // Ink: thin streams of ink, and stains that spread and dry
    const flow = {
        trail: 0.08,
        stains: [],
        nextStain: 0,
        drop: () => ({x: rand(0, width), y: rand(0, height), left: rand(2.5, 7), color: Math.random() > 0.5 ? main : second}),
        fill() {
            this.stains = [];
            this.nextStain = clock + 1.4;
            return many(perArea(5200, 360), this.drop);
        },
        addStain() {
            const nearPointer = pointer.active && Math.random() < 0.45;
            this.stains.push({
                x: nearPointer ? pointer.x + rand(-70, 70) : rand(width * 0.12, width * 0.88),
                y: nearPointer ? pointer.y + rand(-70, 70) : rand(height * 0.12, height * 0.88),
                age: 0, life: rand(3.4, 5), radius: rand(55, 130), color: Math.random() > 0.45 ? main : second,
                threads: many(rand(8, 12), () => ({angle: rand(0, TURN), length: rand(45, 150), bend: rand(-1.1, 1.1), width: rand(0.7, 2.4)})),
            });
            this.nextStain = clock + 1.4;
        },
        drawStain({x, y, age, life, radius, color, threads}) {
            const done = Math.min(1, age / life);
            ctx.globalAlpha = 0.22 * (1 - done);
            glow(x, y, radius * (0.2 + 0.8 * Math.sin(Math.PI * Math.min(1, done * 1.15))), color);
            ctx.globalAlpha = 0.42 * (1 - done);
            ctx.strokeStyle = color;
            for (const thread of threads) {
                const length = thread.length * (0.35 + 0.65 * Math.min(1, done * 1.8));
                const bend = thread.angle + thread.bend;
                ctx.lineWidth = thread.width;
                ctx.beginPath();
                ctx.moveTo(x, y);
                ctx.quadraticCurveTo(x + Math.cos(bend) * length * 0.55, y + Math.sin(bend) * length * 0.55,
                    x + Math.cos(thread.angle) * length, y + Math.sin(thread.angle) * length);
                ctx.stroke();
            }
        },
        draw(dt) {
            ctx.lineCap = "round";
            if (clock > this.nextStain) this.addStain();
            for (const stain of this.stains) {
                stain.age += dt;
                this.drawStain(stain);
            }
            this.stains = this.stains.filter(stain => stain.age < stain.life);

            for (const drop of items) {
                const {x, y} = drop;
                // three slow waves make a smooth stream that does not repeat
                const angle = Math.sin(x * 0.0025 + clock * 0.15) * 1.6 + Math.cos(y * 0.003 - clock * 0.11) * 1.6
                    + Math.sin((x + y) * 0.0012) * 1.2 + Math.sin(clock * 0.2) * 0.3;
                const swirl = fromPointer(drop, 190);
                drop.x += (Math.cos(angle) * 46 - (swirl ? swirl.dy * swirl.near * 160 : 0)) * dt;
                drop.y += (Math.sin(angle) * 46 + (swirl ? swirl.dx * swirl.near * 160 : 0)) * dt;
                ctx.strokeStyle = drop.color;
                for (const [lineWidth, alpha] of [[2.6, 0.1], [1, 0.55]]) {
                    ctx.lineWidth = lineWidth;
                    ctx.globalAlpha = alpha;
                    line(x, y, drop.x, drop.y);
                }
                drop.left -= dt;
                if (drop.left < 0 || drop.x < -20 || drop.x > width + 20 || drop.y < -20 || drop.y > height + 20) Object.assign(drop, this.drop());
            }
        },
    };

    // Wire: drifting knots, tied to each other and to the pointer
    const network = {
        reach: 140,
        pulses: [],
        rings: [],
        nextPulse: 0,
        nextRing: 0,
        fill() {
            this.pulses = [];
            this.rings = [];
            return many(perArea(14000, 110), () => ({
                x: rand(0, width), y: rand(0, height), vx: rand(-16, 16), vy: rand(-16, 16),
                radius: rand(1, 2.2), depth: rand(0.55, 1.3), phase: rand(0, TURN),
            }));
        },
        move(knot, dt) {
            knot.x += knot.vx * dt * knot.depth;
            knot.y += knot.vy * dt * knot.depth;
            if (knot.x < 0 || knot.x > width) knot.vx = Math.abs(knot.vx) * (knot.x < 0 ? 1 : -1);
            if (knot.y < 0 || knot.y > height) knot.vy = Math.abs(knot.vy) * (knot.y < 0 ? 1 : -1);
            const pull = fromPointer(knot, 260);
            if (pull) {
                const strength = pull.near * 26 * dt;
                knot.vx += (pull.dy * 0.55 - pull.dx) * strength;
                knot.vy -= (pull.dx * 0.55 + pull.dy) * strength;
            }
            const tooFast = Math.hypot(knot.vx, knot.vy) / 30;
            if (tooFast > 1) {
                knot.vx /= tooFast;
                knot.vy /= tooFast;
            }
        },
        draw(dt) {
            ctx.strokeStyle = main;
            ctx.lineWidth = 1;
            for (const knot of items) this.move(knot, dt);
            const wires = [];
            items.forEach((from, index) => {
                for (let other = index + 1; other < items.length; other++) {
                    const to = items[other];
                    const distance = Math.hypot(from.x - to.x, from.y - to.y);
                    if (distance > this.reach) continue;
                    const near = fromPointer({x: (from.x + to.x) / 2, y: (from.y + to.y) / 2}, 220)?.near ?? 0;
                    ctx.globalAlpha = (1 - distance / this.reach) * (0.42 + 0.53 * near);
                    line(from.x, from.y, to.x, to.y);
                    wires.push({from, to});
                }
            });
            for (const knot of items) {
                const near = fromPointer(knot, 210)?.near;
                if (!near) continue;
                ctx.globalAlpha = near * 0.6;
                line(knot.x, knot.y, pointer.x, pointer.y);
            }

            ctx.globalCompositeOperation = "lighter";
            if (clock > this.nextPulse && wires.length) {
                this.pulses.push({...wires[Math.floor(Math.random() * wires.length)], done: 0, speed: rand(0.6, 1.5)});
                this.nextPulse = clock + 0.16;
            }
            for (const pulse of this.pulses) {
                pulse.done += pulse.speed * dt;
                ctx.globalAlpha = 0.85 * Math.sin(Math.PI * Math.min(1, pulse.done));
                glow(pulse.from.x + (pulse.to.x - pulse.from.x) * pulse.done, pulse.from.y + (pulse.to.y - pulse.from.y) * pulse.done, 9, main);
            }
            this.pulses = this.pulses.filter(pulse => pulse.done < 1);

            if (pointer.speed > 40 && clock > this.nextRing) {
                this.rings.push({x: pointer.x, y: pointer.y, done: 0});
                this.nextRing = clock + 0.26;
            }
            for (const wave of this.rings) {
                wave.done = Math.min(1, wave.done + dt / 1.5);
                ctx.globalAlpha = (1 - wave.done) * 0.5;
                ring(wave.x, wave.y, 8 + 110 * wave.done);
            }
            this.rings = this.rings.filter(wave => wave.done < 1);

            for (const knot of items) {
                ctx.globalAlpha = 0.5 * knot.depth;
                glow(knot.x, knot.y, 3 * knot.radius * knot.depth * (1 + 0.3 * Math.sin(clock * 1.6 + knot.phase)), main);
            }
            ctx.globalCompositeOperation = "source-over";
        },
    };

    // Solaris: planets and moons round a sun, inside a slow dial
    const orbital = {
        fill: () => many(6, index => ({
            rx: smaller() * 0.48 * (0.24 + index * 0.145), ry: smaller() * 0.48 * (0.16 + index * 0.105),
            tilt: -0.28 + index * 0.11, angle: rand(0, TURN), speed: (0.28 - index * 0.036) * (index % 2 ? -1 : 1),
            radius: 2.6 + (index % 3) * 1.6, moon: index === 2 || index === 4 ? rand(0, TURN) : null,
        })),
        drawPlanet(planet, dt) {
            const {rx, ry, radius} = planet;
            planet.angle += planet.speed * dt;
            ctx.strokeStyle = main;
            ctx.globalAlpha = 0.24;
            ctx.lineWidth = 1.1;
            ctx.beginPath();
            ctx.ellipse(0, 0, rx, ry, 0, 0, TURN);
            ctx.stroke();

            ctx.strokeStyle = ctx.fillStyle = second;
            ctx.globalAlpha = 0.52;
            ctx.lineWidth = 1.8;
            const back = -Math.sign(planet.speed) * 0.045;
            curve(12, step => [Math.cos(planet.angle + step * back) * rx, Math.sin(planet.angle + step * back) * ry]);
            const x = Math.cos(planet.angle) * rx;
            const y = Math.sin(planet.angle) * ry;
            ctx.globalAlpha = 0.72;
            glow(x, y, radius * 3.5, second);
            ctx.globalAlpha = 0.9;
            dot(x, y, radius);
            if (planet.moon === null) return;
            planet.moon += 1.45 * dt;
            ctx.globalAlpha = 0.3;
            ring(x, y, radius * 3);
            ctx.globalAlpha = 0.85;
            dot(x + Math.cos(planet.moon) * radius * 3.2, y + Math.sin(planet.moon) * radius * 2.4, 1.8);
        },
        draw(dt) {
            const x = width * 0.52 + (pointer.active ? (pointer.x / width - 0.5) * 28 : 0);
            const y = height * 0.5 + (pointer.active ? (pointer.y / height - 0.5) * 20 : 0);
            ctx.globalAlpha = 0.36;
            glow(x, y, 72, main);
            ctx.globalAlpha = 0.6;
            ctx.fillStyle = second;
            dot(x, y, 6.5);

            ctx.strokeStyle = main;
            ctx.lineWidth = 1;
            for (let mark = 0; mark < 24; mark++) {
                const angle = mark / 24 * TURN + clock * 0.02;
                const isLong = mark % 3 === 0;
                const [inner, outer] = [smaller() * 0.42 - (isLong ? 12 : 5), smaller() * 0.42];
                ctx.globalAlpha = isLong ? 0.28 : 0.12;
                line(x + Math.cos(angle) * inner, y + Math.sin(angle) * inner, x + Math.cos(angle) * outer, y + Math.sin(angle) * outer);
            }
            for (const planet of items) {
                ctx.save();
                ctx.translate(x, y);
                ctx.rotate(planet.tilt + Math.sin(clock * 0.15) * 0.04);
                this.drawPlanet(planet, dt);
                ctx.restore();
            }
        },
    };

    // Blueprint: a drawing grid, two turning wire solids and a cross that follows the pointer
    const CUBE = {
        corners: [[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]],
        edges: [[0, 1], [1, 2], [2, 3], [3, 0], [4, 5], [5, 6], [6, 7], [7, 4], [0, 4], [1, 5], [2, 6], [3, 7]],
    };
    const OCTAHEDRON = {
        corners: [[1.3, 0, 0], [-1.3, 0, 0], [0, 1.3, 0], [0, -1.3, 0], [0, 0, 1.3], [0, 0, -1.3]],
        edges: [[0, 2], [0, 3], [0, 4], [0, 5], [1, 2], [1, 3], [1, 4], [1, 5], [2, 4], [4, 3], [3, 5], [5, 2]],
    };
    const blueprint = {
        fill: () => [
            {...CUBE, x: width * 0.22, y: height * 0.28, size: smaller() * 0.11, rx: 0.4, ry: 0.2},
            {...OCTAHEDRON, x: width * 0.78, y: height * 0.68, size: smaller() * 0.12, rx: 0.1, ry: 0.6},
        ],
        grid(step, alpha) {
            ctx.globalAlpha = alpha;
            ctx.beginPath();
            for (let x = 0.5; x <= width; x += step) { ctx.moveTo(x, 0); ctx.lineTo(x, height); }
            for (let y = 0.5; y <= height; y += step) { ctx.moveTo(0, y); ctx.lineTo(width, y); }
            ctx.stroke();
        },
        drawSolid(solid, dt) {
            solid.rx += 0.28 * dt;
            solid.ry += 0.42 * dt;
            const corners = solid.corners.map(([x, y, z]) => {
                const x1 = x * Math.cos(solid.ry) - z * Math.sin(solid.ry);
                const z1 = x * Math.sin(solid.ry) + z * Math.cos(solid.ry);
                const y1 = y * Math.cos(solid.rx) - z1 * Math.sin(solid.rx);
                const z2 = y * Math.sin(solid.rx) + z1 * Math.cos(solid.rx);
                const scale = solid.size * 2.1 / (3.4 + z2 * 0.45);
                return [solid.x + x1 * scale, solid.y + y1 * scale];
            });
            ctx.globalAlpha = 0.48;
            for (const [from, to] of solid.edges) line(...corners[from], ...corners[to]);
            ctx.setLineDash([4, 5]);
            ctx.globalAlpha = 0.3;
            ring(solid.x, solid.y, solid.size * 1.15);
            ctx.setLineDash([]);
        },
        draw(dt) {
            ctx.strokeStyle = main;
            ctx.lineWidth = 1;
            this.grid(28, 0.09);
            this.grid(112, 0.15);
            ctx.strokeStyle = second;
            ctx.lineWidth = 1.5;
            for (const solid of items) this.drawSolid(solid, dt);

            const x = pointer.active ? pointer.x : width * (0.5 + Math.cos(clock * 0.4) * 0.18);
            const y = pointer.active ? pointer.y : height * (0.48 + Math.sin(clock * 0.3) * 0.14);
            ctx.strokeStyle = main;
            ctx.globalAlpha = 0.36;
            ctx.setLineDash([5, 5]);
            line(x, 0, x, height);
            line(0, y, width, y);
            ctx.setLineDash([]);
            ctx.globalAlpha = 0.68;
            ring(x, y, 14);
            ctx.font = "600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
            ctx.fillStyle = second;
            ctx.fillText(`X:${Math.round(x)}  Y:${Math.round(y)}`, x + 18, y - 8);
        },
    };

    // Abyss: light from above and jellyfish
    const caustics = {
        fill: () => many(3, index => ({
            x: width * (0.2 + index * 0.3) + rand(-40, 40), y: height * (0.28 + (index % 2) * 0.34),
            vx: rand(-8, 8), vy: rand(-12, -5), size: 24 + index * 7, phase: rand(0, TURN), arms: 5 + (index % 2),
        })),
        drawRay(index) {
            const x = width * (0.12 + index * 0.2) + Math.sin(clock * 0.35 + index * 1.4) * 55;
            const spread = 85 + index * 18;
            const light = ctx.createLinearGradient(x, 0, x + 90, height * 0.85);
            light.addColorStop(0, "rgba(56, 189, 248, 0.24)");
            light.addColorStop(0.55, "rgba(34, 211, 238, 0.08)");
            light.addColorStop(1, "transparent");
            ctx.fillStyle = light;
            ctx.beginPath();
            ctx.moveTo(x - spread * 0.3, 0);
            ctx.lineTo(x + spread * 0.3, 0);
            ctx.lineTo(x + spread * 1.6, height * 0.9);
            ctx.lineTo(x - spread * 0.4, height * 0.9);
            ctx.fill();
        },
        drawJelly({x, y, size, phase, arms}) {
            const bell = size * (1 + 0.16 * Math.sin(phase));
            const dome = size * (0.76 - 0.12 * Math.sin(phase));
            ctx.globalAlpha = 0.4;
            glow(x, y, bell * 1.9, main);
            ctx.strokeStyle = second;
            ctx.lineWidth = 1.5;
            ctx.globalAlpha = 0.54;
            for (let arm = 0; arm < arms; arm++) {
                const root = x + (arm / (arms - 1) - 0.5) * bell * 1.3;
                curve(6, step => [root + (step && Math.sin(phase * 1.3 - step * 0.65 + arm) * (4 + step * 1.4)), y + step * 12]);
            }
            ctx.strokeStyle = ctx.fillStyle = main;
            ctx.globalAlpha = 0.28;
            ctx.beginPath();
            ctx.ellipse(x, y, bell, dome, 0, Math.PI, 0);
            ctx.quadraticCurveTo(x, y + dome * 0.25, x - bell, y);
            ctx.fill();
            ctx.globalAlpha = 0.72;
            ctx.lineWidth = 1.7;
            ctx.stroke();
        },
        draw(dt) {
            for (let ray = 0; ray < 5; ray++) this.drawRay(ray);
            for (const jelly of items) {
                jelly.phase += 1.65 * dt;
                jelly.x += (jelly.vx + Math.sin(jelly.phase * 0.5) * 10) * dt;
                jelly.y += (jelly.vy - Math.max(0, Math.sin(jelly.phase)) * 14) * dt;
                pushAway(jelly, 170, 56 * dt);
                if (jelly.y < -90) Object.assign(jelly, {x: rand(80, width - 80), y: height + 70});
                if (jelly.x < -60) jelly.x = width + 60;
                else if (jelly.x > width + 60) jelly.x = -60;
                this.drawJelly(jelly);
            }
        },
    };

    // Cyberdeck: a radar, a figure on a scope, and a wave that grows with the speed of the pointer
    const oscilloscope = {
        fill: () => many(7, () => ({angle: rand(0, TURN), distance: rand(0.22, 0.88), light: 0})),
        drawRadar(dt) {
            const [x, y, radius] = [width * 0.78, height * 0.34, smaller() * 0.22];
            const sweep = clock * 1.15 % TURN;
            ctx.strokeStyle = ctx.fillStyle = main;
            ctx.lineWidth = 1.2;
            ctx.globalAlpha = 0.32;
            for (const part of [1 / 3, 2 / 3, 1]) ring(x, y, radius * part);
            ctx.globalAlpha = 0.2;
            line(x - radius, y, x + radius, y);
            line(x, y - radius, x, y + radius);
            for (let step = 0; step < 10; step++) {
                ctx.globalAlpha = (1 - step / 10) * 0.18;
                ctx.beginPath();
                ctx.moveTo(x, y);
                ctx.arc(x, y, radius, sweep - (step + 1) * 0.055, sweep - step * 0.055);
                ctx.fill();
            }
            ctx.globalAlpha = 0.85;
            ctx.lineWidth = 1.8;
            line(x, y, x + Math.cos(sweep) * radius, y + Math.sin(sweep) * radius);
            ctx.fillStyle = second;
            for (const blip of items) {
                const behind = (sweep - blip.angle + TURN) % TURN;
                blip.light = behind < 0.14 ? 1 : Math.max(0, blip.light - dt * 0.3);
                ctx.globalAlpha = blip.light * 0.95;
                dot(x + Math.cos(blip.angle) * blip.distance * radius, y + Math.sin(blip.angle) * blip.distance * radius, 3.4);
            }
        },
        draw(dt) {
            this.drawRadar(dt);
            const size = smaller() * 0.18;
            ctx.lineWidth = 2;
            ctx.globalAlpha = 0.56;
            curve(180, step => {
                const angle = step / 180 * TURN;
                return [width * 0.25 + Math.sin(3 * angle + clock * 0.7) * size, height * 0.45 + Math.sin(2 * angle + clock * 0.45) * size * 0.82];
            });
            const swing = 14 + Math.min(38, pointer.speed * 0.05);
            ctx.strokeStyle = second;
            ctx.globalAlpha = 0.62;
            curve(Math.ceil(width / 12), step => {
                const x = step * 12;
                const wave = Math.sin(x * 0.022 + clock * 4.2) * 0.6 + Math.sin(x * 0.051 - clock * 6.5) * 0.4;
                return [x, height * 0.84 + wave * swing * Math.sin(x / width * Math.PI)];
            });
        },
    };

    const EFFECTS = {petals, flow, network, orbital, blueprint, caustics, oscilloscope};

    /* ---------- showing it ---------- */

    function paint(now) {
        frame = requestAnimationFrame(paint);
        const dt = Math.min(0.05, (now - last) / 1000);
        last = now;
        clock += dt;
        pointer.speed *= 1 - dt * 5;
        ctx.globalAlpha = effect.trail ?? 1;
        ctx.globalCompositeOperation = "destination-out";
        ctx.fillStyle = "#000";
        ctx.fillRect(0, 0, width, height);
        ctx.globalCompositeOperation = "source-over";
        effect.draw(dt);
    }

    function fit() {
        const scale = Math.min(devicePixelRatio, 2);
        width = innerWidth;
        height = innerHeight;
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
        ctx.scale(scale, scale);
        items = effect.fill();
    }

    // starts, stops or goes on, whichever is due
    function run() {
        cancelAnimationFrame(frame);
        if (!effect || calm.matches) {
            canvas?.remove();
            canvas = null;
        } else if (!document.hidden) {
            if (!canvas) {
                canvas = Object.assign(document.createElement("canvas"), {id: "theme-effect-canvas", ariaHidden: "true"});
                ctx = canvas.getContext("2d");
                document.body.append(canvas);
                fit();
            }
            canvas.classList.toggle("is-overlay", Boolean(effect.overlay));
            last = performance.now();
            frame = requestAnimationFrame(paint);
        }
    }

    function show(name) {
        effect = EFFECTS[name];
        const colors = getComputedStyle(document.documentElement);
        main = colors.getPropertyValue("--effect-color").trim();
        second = colors.getPropertyValue("--accent-secondary").trim();
        glows = {};
        canvas?.remove();
        canvas = null;
        run();
    }

    // the app only says which theme is on: tell the styles and the other scripts what goes with it.
    // First in line, so nothing reads the old one
    addEventListener("theme-changed", ({detail}) => {
        const {dataset} = document.documentElement;
        const effects = Alpine.store("theme").themeCache[detail.family].effects;
        dataset.themeMode = detail.mode;
        if (effects) dataset.themeEffect = effects.type;
        else delete dataset.themeEffect;
        dispatchEvent(new CustomEvent("theme-effect-changed", {detail: effects}));
    }, true);

    addEventListener("theme-effect-changed", ({detail}) => show(detail?.type));
    addEventListener("resize", () => canvas && fit(), {passive: true});
    addEventListener("pointermove", ({clientX, clientY}) => {
        if (pointer.active) pointer.speed = Math.min(900, pointer.speed + Math.hypot(clientX - pointer.x, clientY - pointer.y) * 4);
        Object.assign(pointer, {x: clientX, y: clientY, active: true});
    }, {passive: true});
    document.addEventListener("pointerleave", () => { pointer.active = false; });
    document.addEventListener("visibilitychange", run);
    calm.addEventListener("change", run);

    // the login page may have picked the theme before this was loaded
    if (document.documentElement.dataset.themeEffect) show(document.documentElement.dataset.themeEffect);
})();
