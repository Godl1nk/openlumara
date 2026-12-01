// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 15:30 +08:00 harness:Antigravity
/* Custom animated background effects for Extra Themes.
 * Supports: rain, matrix, snow, waves, fireflies,
 *           orbital, blueprint, caustics, oscilloscope, origami.
 */
(() => {
    const CUSTOM_TYPES = new Set([
        "rain", "matrix", "snow", "waves", "fireflies",
        "orbital", "blueprint", "caustics", "oscilloscope", "origami",
    ]);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const MATRIX_GLYPHS = "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン0123456789ABCDEF";

    let canvas = null;
    let ctx = null;
    let raf = 0;
    let lastTime = 0;
    let effectType = null;
    let intensity = 1;
    let width = 0;
    let height = 0;
    let dpr = 1;
    let clock = 0;
    let items = [];
    let ripples = [];
    let meshState = null;
    let glowCache = {};
    const pointer = {x: -9999, y: -9999, prevX: -9999, prevY: -9999, speed: 0, active: false};
    const rand = (min, max) => min + Math.random() * (max - min);

    function cssVar(name, fallback) {
        return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
    }

    function hexToRgb(color) {
        const match = /^#([0-9a-f]{6})$/i.exec((color || "").trim());
        if (!match) return [120, 180, 255];
        const num = parseInt(match[1], 16);
        return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
    }

    function ensureCanvas() {
        if (canvas) return;
        canvas = document.createElement("canvas");
        canvas.id = "extra-theme-effect-canvas";
        canvas.setAttribute("aria-hidden", "true");
        document.body.appendChild(canvas);
        ctx = canvas.getContext("2d", {alpha: true});
    }

    function destroyCanvas() {
        if (raf) cancelAnimationFrame(raf);
        raf = 0;
        if (canvas) canvas.remove();
        canvas = null;
        ctx = null;
        items = [];
        ripples = [];
        meshState = null;
        glowCache = {};
    }

    function resize() {
        if (!canvas) return;
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = Math.max(1, Math.round(width * dpr));
        canvas.height = Math.max(1, Math.round(height * dpr));
        canvas.style.width = width + "px";
        canvas.style.height = height + "px";
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        seed();
    }

    function glowSprite(size, color) {
        const key = `${size}|${color}`;
        if (glowCache[key]) return glowCache[key];
        const off = document.createElement("canvas");
        off.width = off.height = size;
        const g = off.getContext("2d");
        const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
        grad.addColorStop(0, color);
        grad.addColorStop(0.35, color);
        grad.addColorStop(1, "transparent");
        g.fillStyle = grad;
        g.fillRect(0, 0, size, size);
        glowCache[key] = off;
        return off;
    }

    function seed() {
        items = [];
        ripples = [];
        meshState = null;
        glowCache = {};
        if (!effectType || !width || !height) return;

        if (effectType === "rain") {
            const count = Math.round(Math.min(130, (width * height) / 14000) * intensity);
            items = Array.from({length: count}, () => ({
                x: rand(-60, width + 60), y: rand(-height, height),
                len: rand(14, 34), speed: rand(420, 780),
                alt: Math.random() < 0.28, alpha: rand(0.18, 0.52),
            }));
        } else if (effectType === "matrix") {
            const fontSize = 15;
            const cols = Math.max(12, Math.floor(width / fontSize));
            items = Array.from({length: cols}, (_, idx) => ({
                x: idx * fontSize + 2, y: rand(-height, height),
                speed: rand(70, 185) * intensity, stepTimer: 0, fontSize,
                trail: Math.floor(rand(10, 22)),
                chars: Array.from({length: 24}, () => MATRIX_GLYPHS[Math.floor(Math.random() * MATRIX_GLYPHS.length)]),
            }));
        } else if (effectType === "snow") {
            const count = Math.round(Math.min(120, (width * height) / 15000) * intensity);
            items = Array.from({length: count}, () => {
                const depth = rand(0.35, 1.0);
                return {
                    x: rand(0, width), y: rand(0, height),
                    r: 1.0 + depth * 2.8, vy: (18 + depth * 38) * intensity,
                    vx: rand(-10, 10), phase: rand(0, Math.PI * 2), alpha: 0.25 + depth * 0.55,
                };
            });
        } else if (effectType === "fireflies") {
            const count = Math.round(Math.min(58, (width * height) / 26000) * intensity);
            items = Array.from({length: count}, () => ({
                x: rand(0, width), y: rand(0, height),
                vx: rand(-16, 16), vy: rand(-12, 12),
                r: rand(1.6, 3.6), phase: rand(0, Math.PI * 2),
                pulseSpeed: rand(1.2, 2.8), alt: Math.random() < 0.3,
            }));
        } else if (effectType === "orbital") {
            const maxR = Math.min(width, height) * 0.48;
            items = Array.from({length: 6}, (_, idx) => ({
                rx: maxR * (0.24 + idx * 0.145),
                ry: maxR * (0.16 + idx * 0.105),
                tilt: -0.28 + idx * 0.11,
                angle: rand(0, Math.PI * 2),
                speed: (0.28 - idx * 0.036) * (idx % 2 === 0 ? 1 : -1) * intensity,
                radius: 2.5 + (idx % 3) * 1.6,
                hasMoon: idx === 2 || idx === 4,
                moonAngle: rand(0, Math.PI * 2),
            }));
        } else if (effectType === "blueprint") {
            items = [
                {x: width * 0.22, y: height * 0.28, size: Math.min(width, height) * 0.11, rx: 0.4, ry: 0.2, kind: "cube"},
                {x: width * 0.78, y: height * 0.68, size: Math.min(width, height) * 0.12, rx: 0.1, ry: 0.6, kind: "octa"},
            ];
        } else if (effectType === "caustics") {
            // 3 graceful bioluminescent jellyfish
            items = Array.from({length: 3}, (_, idx) => ({
                x: width * (0.2 + idx * 0.3) + rand(-40, 40),
                y: height * (0.28 + (idx % 2) * 0.34),
                vx: rand(-8, 8), vy: rand(-12, -5),
                size: 24 + idx * 7,
                phase: rand(0, Math.PI * 2),
                tentacles: 5 + (idx % 2),
            }));
        } else if (effectType === "oscilloscope") {
            // Radar blips
            items = Array.from({length: 7}, () => ({
                angle: rand(0, Math.PI * 2),
                dist: rand(0.22, 0.88),
                brightness: 0,
            }));
        } else if (effectType === "origami") {
            const cols = Math.max(7, Math.min(13, Math.round(width / 125)));
            const rows = Math.max(5, Math.min(9, Math.round(height / 125)));
            const cellW = width / cols;
            const cellH = height / rows;
            const pts = [];
            for (let r = 0; r <= rows; r++) {
                for (let c = 0; c <= cols; c++) {
                    const edge = r === 0 || r === rows || c === 0 || c === cols;
                    pts.push({
                        bx: c * cellW + (edge ? 0 : rand(-cellW * 0.34, cellW * 0.34)),
                        by: r * cellH + (edge ? 0 : rand(-cellH * 0.34, cellH * 0.34)),
                        x: 0, y: 0, z: 0,
                        amp: edge ? 0 : rand(10, 22),
                        phase: rand(0, Math.PI * 2),
                        speed: rand(0.45, 0.95),
                    });
                }
            }
            meshState = {cols, rows, pts};
        }
    }

    function drawRain(dt) {
        ctx.clearRect(0, 0, width, height);
        const primary = cssVar("--effect-color", "#22d3ee");
        const secondary = cssVar("--accent-secondary", "#f472b6");
        const windBase = pointer.active ? ((pointer.x / Math.max(1, width)) - 0.5) * 140 : -55;

        ctx.lineCap = "round";
        for (const drop of items) {
            drop.y += drop.speed * dt;
            drop.x += windBase * dt;
            if (drop.y > height + 10) {
                if (ripples.length < 28 && Math.random() < 0.45) {
                    ripples.push({x: drop.x, y: height - rand(4, 18), r: 1, maxR: rand(10, 22), alt: drop.alt, a: 0.42});
                }
                drop.y = rand(-80, -10);
                drop.x = rand(-60, width + 60);
            }
            const dx = (windBase / drop.speed) * drop.len;
            ctx.strokeStyle = drop.alt ? secondary : primary;
            ctx.globalAlpha = drop.alpha;
            ctx.lineWidth = drop.alt ? 1.4 : 1.1;
            ctx.beginPath();
            ctx.moveTo(drop.x, drop.y);
            ctx.lineTo(drop.x - dx, drop.y - drop.len);
            ctx.stroke();
        }
        for (let i = ripples.length - 1; i >= 0; i--) {
            const rip = ripples[i];
            rip.r += 48 * dt;
            rip.a -= 1.2 * dt;
            if (rip.a <= 0 || rip.r >= rip.maxR) {
                ripples.splice(i, 1);
                continue;
            }
            ctx.strokeStyle = rip.alt ? secondary : primary;
            ctx.globalAlpha = rip.a;
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.ellipse(rip.x, rip.y, rip.r, rip.r * 0.28, 0, 0, Math.PI * 2);
            ctx.stroke();
        }
        ctx.globalAlpha = 1;
    }

    function drawMatrix(dt) {
        ctx.clearRect(0, 0, width, height);
        const primary = cssVar("--effect-color", "#22c55e");
        const headColor = cssVar("--text-primary", "#dcfce7");
        ctx.font = "600 14px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
        ctx.textBaseline = "top";
        for (const col of items) {
            col.y += col.speed * dt;
            col.stepTimer += dt;
            if (col.stepTimer > 0.14) {
                col.stepTimer = 0;
                col.chars[Math.floor(Math.random() * col.chars.length)] =
                    MATRIX_GLYPHS[Math.floor(Math.random() * MATRIX_GLYPHS.length)];
            }
            for (let t = 0; t < col.trail; t++) {
                const cy = col.y - t * col.fontSize;
                if (cy < -col.fontSize || cy > height + col.fontSize) continue;
                ctx.fillStyle = t === 0 ? headColor : primary;
                ctx.globalAlpha = t === 0 ? 0.72 : Math.max(0.03, (1 - t / col.trail) * 0.42);
                ctx.fillText(col.chars[t % col.chars.length], col.x, cy);
            }
            if (col.y - col.trail * col.fontSize > height + 30) {
                col.y = rand(-220, -20);
                col.speed = rand(70, 185) * intensity;
            }
        }
        ctx.globalAlpha = 1;
    }

    function drawSnow(dt) {
        ctx.clearRect(0, 0, width, height);
        const sprite = glowSprite(24, cssVar("--effect-color", "#e0f2fe"));
        for (const flake of items) {
            flake.phase += dt * 1.1;
            let swirl = Math.sin(flake.phase) * 18;
            if (pointer.active) {
                const dx = flake.x - pointer.x;
                const dy = flake.y - pointer.y;
                const distSq = dx * dx + dy * dy;
                if (distSq < 18000 && distSq > 1) {
                    const dist = Math.sqrt(distSq);
                    swirl += (dx / dist) * (1 - dist / 134) * 55;
                }
            }
            flake.x += (flake.vx + swirl) * dt;
            flake.y += flake.vy * dt;
            if (flake.y > height + 10) { flake.y = -10; flake.x = rand(0, width); }
            if (flake.x < -15) flake.x = width + 15;
            if (flake.x > width + 15) flake.x = -15;
            ctx.globalAlpha = flake.alpha;
            const sz = flake.r * 3.6;
            ctx.drawImage(sprite, flake.x - sz / 2, flake.y - sz / 2, sz, sz);
        }
        ctx.globalAlpha = 1;
    }

    function drawWaves(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#f43f5e");
        const secondary = cssVar("--accent-secondary", "#38bdf8");
        const horizonY = height * 0.58;
        const sunRadius = Math.min(width, height) * 0.16;
        const sunX = width * 0.5 + (pointer.active ? ((pointer.x / width) - 0.5) * 32 : 0);

        const sunGrad = ctx.createRadialGradient(sunX, horizonY, 0, sunX, horizonY, sunRadius * 1.7);
        sunGrad.addColorStop(0, "rgba(251, 146, 60, 0.48)");
        sunGrad.addColorStop(0.5, "rgba(244, 63, 94, 0.24)");
        sunGrad.addColorStop(1, "transparent");
        ctx.fillStyle = sunGrad;
        ctx.fillRect(0, horizonY - sunRadius * 1.8, width, sunRadius * 2.2);

        ctx.strokeStyle = primary;
        ctx.lineWidth = 1.2;
        const speedOffset = (clock * 0.42) % 1;
        for (let i = 0; i < 11; i++) {
            const p = (i + speedOffset) / 11;
            const y = horizonY + Math.pow(p, 2.2) * (height - horizonY);
            ctx.globalAlpha = 0.14 + p * 0.40;
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(width, y);
            ctx.stroke();
        }
        for (let i = -14; i <= 14; i++) {
            ctx.globalAlpha = 0.26;
            ctx.beginPath();
            ctx.moveTo(sunX + (i / 14) * width * 0.16, horizonY);
            ctx.lineTo(sunX + (i / 14) * width * 1.35, height);
            ctx.stroke();
        }
        for (let band = 0; band < 2; band++) {
            ctx.strokeStyle = band === 0 ? primary : secondary;
            ctx.globalAlpha = band === 0 ? 0.62 : 0.50;
            ctx.lineWidth = band === 0 ? 2.4 : 1.7;
            ctx.beginPath();
            for (let x = 0; x <= width; x += 18) {
                const wave = Math.sin(x * 0.0055 + clock * (1.2 + band * 0.4) + band * 2.1) * (16 + band * 10)
                    + Math.cos(x * 0.011 - clock * 0.8) * 7;
                if (x === 0) ctx.moveTo(x, horizonY - 10 + wave);
                else ctx.lineTo(x, horizonY - 10 + wave);
            }
            ctx.stroke();
        }
        ctx.globalAlpha = 1;
    }

    function drawFireflies(dt) {
        ctx.clearRect(0, 0, width, height);
        const spriteA = glowSprite(34, cssVar("--effect-color", "#a3e635"));
        const spriteB = glowSprite(34, cssVar("--accent-secondary", "#2dd4bf"));
        for (const bug of items) {
            bug.phase += bug.pulseSpeed * dt;
            bug.vx += Math.sin(bug.phase * 0.7) * 8 * dt;
            bug.vy += Math.cos(bug.phase * 0.6) * 8 * dt;
            if (pointer.active) {
                const dx = pointer.x - bug.x;
                const dy = pointer.y - bug.y;
                const dist = Math.hypot(dx, dy);
                if (dist > 28 && dist < 240) {
                    bug.vx += (dx / dist) * 18 * dt;
                    bug.vy += (dy / dist) * 18 * dt;
                }
            }
            const spd = Math.hypot(bug.vx, bug.vy);
            if (spd > 36) { bug.vx = (bug.vx / spd) * 36; bug.vy = (bug.vy / spd) * 36; }
            bug.x += bug.vx * dt;
            bug.y += bug.vy * dt;
            if (bug.x < -20) bug.x = width + 20;
            if (bug.x > width + 20) bug.x = -20;
            if (bug.y < -20) bug.y = height + 20;
            if (bug.y > height + 20) bug.y = -20;
            const pulse = 0.22 + 0.68 * (0.5 + 0.5 * Math.sin(bug.phase));
            const sz = bug.r * (5.5 + pulse * 3.5);
            ctx.globalAlpha = pulse;
            ctx.drawImage(bug.alt ? spriteB : spriteA, bug.x - sz / 2, bug.y - sz / 2, sz, sz);
        }
        ctx.globalAlpha = 1;
    }

    /* 1. SOLARIS: Celestial Orrery with brass astrolabe rings & orbiting planets */
    function drawOrbital(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#e8b954");
        const secondary = cssVar("--accent-secondary", "#f5d791");
        const cx = width * 0.52 + (pointer.active ? ((pointer.x / width) - 0.5) * 28 : 0);
        const cy = height * 0.50 + (pointer.active ? ((pointer.y / height) - 0.5) * 20 : 0);

        // Luminous solar core & degree dial ticks
        const sunSprite = glowSprite(120, primary);
        ctx.globalAlpha = 0.34;
        ctx.drawImage(sunSprite, cx - 72, cy - 72, 144, 144);
        ctx.globalAlpha = 0.55;
        ctx.fillStyle = secondary;
        ctx.beginPath();
        ctx.arc(cx, cy, 6.5, 0, Math.PI * 2);
        ctx.fill();

        const dialR = Math.min(width, height) * 0.42;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 1;
        for (let deg = 0; deg < 360; deg += 15) {
            const rad = (deg * Math.PI) / 180 + clock * 0.02;
            const inner = deg % 45 === 0 ? dialR - 12 : dialR - 5;
            ctx.globalAlpha = deg % 45 === 0 ? 0.22 : 0.10;
            ctx.beginPath();
            ctx.moveTo(cx + Math.cos(rad) * inner, cy + Math.sin(rad) * inner);
            ctx.lineTo(cx + Math.cos(rad) * dialR, cy + Math.sin(rad) * dialR);
            ctx.stroke();
        }

        const planetGlow = glowSprite(28, secondary);
        for (const orbit of items) {
            orbit.angle += orbit.speed * dt;
            const tilt = orbit.tilt + Math.sin(clock * 0.15) * 0.04;
            ctx.save();
            ctx.translate(cx, cy);
            ctx.rotate(tilt);

            // Elliptical orbit ring
            ctx.strokeStyle = primary;
            ctx.globalAlpha = 0.24;
            ctx.lineWidth = 1.1;
            ctx.beginPath();
            ctx.ellipse(0, 0, orbit.rx, orbit.ry, 0, 0, Math.PI * 2);
            ctx.stroke();

            // Glowing arc trail behind planet
            ctx.strokeStyle = secondary;
            ctx.globalAlpha = 0.52;
            ctx.lineWidth = 1.8;
            ctx.beginPath();
            const trailDir = orbit.speed >= 0 ? -1 : 1;
            for (let s = 0; s <= 12; s++) {
                const a = orbit.angle + trailDir * (s * 0.045);
                const px = Math.cos(a) * orbit.rx;
                const py = Math.sin(a) * orbit.ry;
                if (s === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            }
            ctx.stroke();

            // Planet body + optional orbiting moon
            const px = Math.cos(orbit.angle) * orbit.rx;
            const py = Math.sin(orbit.angle) * orbit.ry;
            ctx.globalAlpha = 0.72;
            ctx.drawImage(planetGlow, px - orbit.radius * 3.5, py - orbit.radius * 3.5, orbit.radius * 7, orbit.radius * 7);
            ctx.globalAlpha = 0.9;
            ctx.fillStyle = secondary;
            ctx.beginPath();
            ctx.arc(px, py, orbit.radius, 0, Math.PI * 2);
            ctx.fill();

            if (orbit.hasMoon) {
                orbit.moonAngle += 1.45 * dt;
                const mx = px + Math.cos(orbit.moonAngle) * (orbit.radius * 3.2);
                const my = py + Math.sin(orbit.moonAngle) * (orbit.radius * 2.4);
                ctx.globalAlpha = 0.28;
                ctx.beginPath();
                ctx.arc(px, py, orbit.radius * 3.0, 0, Math.PI * 2);
                ctx.stroke();
                ctx.globalAlpha = 0.8;
                ctx.beginPath();
                ctx.arc(mx, my, 1.8, 0, Math.PI * 2);
                ctx.fill();
            }
            ctx.restore();
        }
        ctx.globalAlpha = 1;
    }

    /* 2. BLUEPRINT: Live CAD drafting grid + rotating 3D wireframes + cursor callouts */
    function drawBlueprint(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#60a5fa");
        const secondary = cssVar("--accent-secondary", "#93c5fd");

        // Major & minor CAD drafting grid
        const minor = 28;
        const major = minor * 4;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let x = 0; x <= width; x += minor) {
            if (x % major === 0) continue;
            ctx.moveTo(x + 0.5, 0);
            ctx.lineTo(x + 0.5, height);
        }
        for (let y = 0; y <= height; y += minor) {
            if (y % major === 0) continue;
            ctx.moveTo(0, y + 0.5);
            ctx.lineTo(width, y + 0.5);
        }
        ctx.globalAlpha = 0.09;
        ctx.stroke();

        ctx.beginPath();
        for (let x = 0; x <= width; x += major) {
            ctx.moveTo(x + 0.5, 0);
            ctx.lineTo(x + 0.5, height);
        }
        for (let y = 0; y <= height; y += major) {
            ctx.moveTo(0, y + 0.5);
            ctx.lineTo(width, y + 0.5);
        }
        ctx.globalAlpha = 0.22;
        ctx.stroke();

        // Rotating 3D wireframe polyhedra
        const project = (v, rx, ry, size, cx, cy) => {
            let [x, y, z] = v;
            const cy1 = Math.cos(ry), sy1 = Math.sin(ry);
            [x, z] = [x * cy1 - z * sy1, x * sy1 + z * cy1];
            const cx1 = Math.cos(rx), sx1 = Math.sin(rx);
            [y, z] = [y * cx1 - z * sx1, y * sx1 + z * cx1];
            const scale = size / (3.4 + z * 0.45);
            return [cx + x * scale, cy + y * scale];
        };

        for (const solid of items) {
            solid.rx += 0.28 * dt;
            solid.ry += 0.42 * dt;
            let verts, edges;
            if (solid.kind === "cube") {
                verts = [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]];
                edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
            } else {
                verts = [[1.3,0,0],[-1.3,0,0],[0,1.3,0],[0,-1.3,0],[0,0,1.3],[0,0,-1.3]];
                edges = [[0,2],[0,3],[0,4],[0,5],[1,2],[1,3],[1,4],[1,5],[2,4],[4,3],[3,5],[5,2]];
            }
            const projected = verts.map(v => project(v, solid.rx, solid.ry, solid.size * 2.1, solid.x, solid.y));
            ctx.strokeStyle = secondary;
            ctx.globalAlpha = 0.48;
            ctx.lineWidth = 1.5;
            ctx.beginPath();
            for (const [a, b] of edges) {
                ctx.moveTo(projected[a][0], projected[a][1]);
                ctx.lineTo(projected[b][0], projected[b][1]);
            }
            ctx.stroke();

            // Dimension circle around drafting object
            ctx.setLineDash([4, 5]);
            ctx.globalAlpha = 0.30;
            ctx.beginPath();
            ctx.arc(solid.x, solid.y, solid.size * 1.15, 0, Math.PI * 2);
            ctx.stroke();
            ctx.setLineDash([]);
        }

        // Live CAD calibration crosshair + coordinate readout following pointer
        const tx = pointer.active ? pointer.x : width * 0.5 + Math.cos(clock * 0.4) * width * 0.18;
        const ty = pointer.active ? pointer.y : height * 0.48 + Math.sin(clock * 0.3) * height * 0.14;
        ctx.strokeStyle = primary;
        ctx.globalAlpha = 0.36;
        ctx.setLineDash([5, 5]);
        ctx.beginPath();
        ctx.moveTo(tx, 0); ctx.lineTo(tx, height);
        ctx.moveTo(0, ty); ctx.lineTo(width, ty);
        ctx.stroke();
        ctx.setLineDash([]);

        ctx.globalAlpha = 0.68;
        ctx.beginPath();
        ctx.arc(tx, ty, 14, 0, Math.PI * 2);
        ctx.stroke();
        ctx.font = "600 11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";
        ctx.fillStyle = secondary;
        ctx.fillText(`X:${Math.round(tx)}  Y:${Math.round(ty)}`, tx + 18, ty - 8);
        ctx.globalAlpha = 1;
    }

    /* 3. ABYSS: Volumetric underwater light shafts + caustic ribbons + pulsing jellyfish */
    function drawCaustics(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#22d3ee");
        const secondary = cssVar("--accent-secondary", "#818cf8");

        // Volumetric sunbeams swaying from surface
        for (let i = 0; i < 5; i++) {
            const topX = width * (0.12 + i * 0.2) + Math.sin(clock * 0.35 + i * 1.4) * 55;
            const spread = 85 + i * 18;
            const grad = ctx.createLinearGradient(topX, 0, topX + 90, height * 0.85);
            grad.addColorStop(0, "rgba(56, 189, 248, 0.24)");
            grad.addColorStop(0.55, "rgba(34, 211, 238, 0.08)");
            grad.addColorStop(1, "transparent");
            ctx.fillStyle = grad;
            ctx.beginPath();
            ctx.moveTo(topX - spread * 0.3, 0);
            ctx.lineTo(topX + spread * 0.3, 0);
            ctx.lineTo(topX + spread * 1.6, height * 0.9);
            ctx.lineTo(topX - spread * 0.4, height * 0.9);
            ctx.closePath();
            ctx.fill();
        }

        // Translucent pulsing jellyfish with sinusoidal trailing tentacles
        for (const jelly of items) {
            jelly.phase += 1.65 * dt;
            const thrust = Math.max(0, Math.sin(jelly.phase));
            jelly.y += (jelly.vy - thrust * 14) * dt;
            jelly.x += (jelly.vx + Math.sin(jelly.phase * 0.5) * 10) * dt;
            if (pointer.active) {
                const dx = jelly.x - pointer.x;
                const dy = jelly.y - pointer.y;
                const dist = Math.hypot(dx, dy);
                if (dist > 1 && dist < 170) {
                    jelly.x += (dx / dist) * 28 * dt;
                    jelly.y += (dy / dist) * 28 * dt;
                }
            }
            if (jelly.y < -90) { jelly.y = height + 70; jelly.x = rand(80, width - 80); }
            if (jelly.x < -60) jelly.x = width + 60;
            if (jelly.x > width + 60) jelly.x = -60;

            const bellW = jelly.size * (1.0 + 0.16 * Math.sin(jelly.phase));
            const bellH = jelly.size * (0.76 - 0.12 * Math.sin(jelly.phase));
            ctx.save();
            ctx.translate(jelly.x, jelly.y);

            // Soft aura
            const aura = glowSprite(80, primary);
            ctx.globalAlpha = 0.40;
            ctx.drawImage(aura, -bellW * 1.9, -bellH * 1.9, bellW * 3.8, bellH * 3.8);

            // Tentacles
            ctx.strokeStyle = secondary;
            ctx.lineWidth = 1.5;
            ctx.globalAlpha = 0.54;
            for (let t = 0; t < jelly.tentacles; t++) {
                const offset = ((t / (jelly.tentacles - 1)) - 0.5) * bellW * 1.3;
                ctx.beginPath();
                ctx.moveTo(offset, 0);
                for (let seg = 1; seg <= 6; seg++) {
                    const ty = seg * 12;
                    const tx = offset + Math.sin(jelly.phase * 1.3 - seg * 0.65 + t) * (4 + seg * 1.4);
                    ctx.lineTo(tx, ty);
                }
                ctx.stroke();
            }

            // Bell dome
            ctx.strokeStyle = primary;
            ctx.fillStyle = primary;
            ctx.globalAlpha = 0.28;
            ctx.beginPath();
            ctx.ellipse(0, 0, bellW, bellH, 0, Math.PI, 0, false);
            ctx.quadraticCurveTo(0, bellH * 0.25, -bellW, 0);
            ctx.fill();
            ctx.globalAlpha = 0.72;
            ctx.lineWidth = 1.7;
            ctx.stroke();
            ctx.restore();
        }
        ctx.globalAlpha = 1;
    }

    /* 4. CYBERDECK: Vector Oscilloscope (Lissajous + Polar Radar + Live Waveform) */
    function drawOscilloscope(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#f59e0b");
        const secondary = cssVar("--accent-secondary", "#fbbf24");

        // Polar radar scope in top-right quadrant
        const rCx = width * 0.78;
        const rCy = height * 0.34;
        const rMax = Math.min(width, height) * 0.22;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 1.2;
        for (let ring = 1; ring <= 3; ring++) {
            ctx.globalAlpha = 0.32;
            ctx.beginPath();
            ctx.arc(rCx, rCy, (rMax * ring) / 3, 0, Math.PI * 2);
            ctx.stroke();
        }
        // Radar crosshairs
        ctx.globalAlpha = 0.20;
        ctx.beginPath();
        ctx.moveTo(rCx - rMax, rCy); ctx.lineTo(rCx + rMax, rCy);
        ctx.moveTo(rCx, rCy - rMax); ctx.lineTo(rCx, rCy + rMax);
        ctx.stroke();
        const sweepAngle = (clock * 1.15) % (Math.PI * 2);
        // Sweeping phosphor wedge
        ctx.fillStyle = primary;
        for (let s = 0; s < 10; s++) {
            const a1 = sweepAngle - s * 0.055;
            const a2 = sweepAngle - (s + 1) * 0.055;
            ctx.globalAlpha = (1 - s / 10) * 0.18;
            ctx.beginPath();
            ctx.moveTo(rCx, rCy);
            ctx.arc(rCx, rCy, rMax, a2, a1);
            ctx.closePath();
            ctx.fill();
        }
        ctx.globalAlpha = 0.85;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(rCx, rCy);
        ctx.lineTo(rCx + Math.cos(sweepAngle) * rMax, rCy + Math.sin(sweepAngle) * rMax);
        ctx.stroke();

        // Blips light up as sweep passes
        for (const blip of items) {
            const diff = Math.abs(((sweepAngle - blip.angle + Math.PI * 3) % (Math.PI * 2)) - Math.PI);
            if (diff < 0.14) blip.brightness = 1;
            else blip.brightness = Math.max(0, blip.brightness - dt * 0.30);
            if (blip.brightness > 0.02) {
                const bx = rCx + Math.cos(blip.angle) * (blip.dist * rMax);
                const by = rCy + Math.sin(blip.angle) * (blip.dist * rMax);
                ctx.fillStyle = secondary;
                ctx.globalAlpha = blip.brightness * 0.95;
                ctx.beginPath();
                ctx.arc(bx, by, 3.4, 0, Math.PI * 2);
                ctx.fill();
            }
        }

        // Harmonic Lissajous curve on left
        const lCx = width * 0.25;
        const lCy = height * 0.45;
        const lScale = Math.min(width, height) * 0.18;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 2.0;
        ctx.globalAlpha = 0.56;
        ctx.beginPath();
        for (let i = 0; i <= 180; i++) {
            const t = (i / 180) * Math.PI * 2;
            const x = lCx + Math.sin(3 * t + clock * 0.7) * lScale;
            const y = lCy + Math.sin(2 * t + clock * 0.45) * lScale * 0.82;
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();

        // Bottom live audio-style waveform reactive to cursor speed
        const waveY = height * 0.84;
        const energy = 14 + Math.min(38, pointer.speed * 0.05);
        ctx.strokeStyle = secondary;
        ctx.globalAlpha = 0.62;
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        for (let x = 0; x <= width; x += 12) {
            const env = Math.sin((x / Math.max(1, width)) * Math.PI);
            const y = waveY + (Math.sin(x * 0.022 + clock * 4.2) * 0.6 + Math.sin(x * 0.051 - clock * 6.5) * 0.4) * energy * env;
            if (x === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        }
        ctx.stroke();
        ctx.globalAlpha = 1;
    }

    /* 5. ORIGAMI: Live 3D-lit faceted low-poly glass crystal mesh reacting to pointer light */
    function drawOrigami(dt) {
        if (!meshState) return;
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const {cols, rows, pts} = meshState;
        const [r, g, b] = hexToRgb(cssVar("--effect-color", "#c084fc"));
        const isLight = document.documentElement.dataset.themeMode === "light";

        for (const p of pts) {
            p.x = p.bx + Math.cos(clock * p.speed + p.phase) * p.amp;
            p.y = p.by + Math.sin(clock * p.speed * 0.9 + p.phase) * p.amp;
            p.z = Math.sin(clock * p.speed * 1.2 + p.phase) * 32;
        }

        const lightX = pointer.active ? pointer.x : width * (0.5 + 0.3 * Math.cos(clock * 0.35));
        const lightY = pointer.active ? pointer.y : height * (0.45 + 0.25 * Math.sin(clock * 0.28));
        const lightZ = 220;
        const stride = cols + 1;

        const shadeTriangle = (a, bPt, c) => {
            const ux = bPt.x - a.x, uy = bPt.y - a.y, uz = bPt.z - a.z;
            const vx = c.x - a.x, vy = c.y - a.y, vz = c.z - a.z;
            let nx = uy * vz - uz * vy;
            let ny = uz * vx - ux * vz;
            let nz = ux * vy - uy * vx;
            const nLen = Math.hypot(nx, ny, nz) || 1;
            nx /= nLen; ny /= nLen; nz = Math.abs(nz / nLen);

            const cx = (a.x + bPt.x + c.x) / 3;
            const cy = (a.y + bPt.y + c.y) / 3;
            const lx = lightX - cx, ly = lightY - cy, lz = lightZ;
            const lLen = Math.hypot(lx, ly, lz) || 1;
            const dot = Math.max(0, (nx * lx + ny * ly + nz * lz) / lLen);
            const distFalloff = Math.max(0.20, 1 - Math.hypot(lx, ly) / (Math.max(width, height) * 0.76));
            const alpha = (isLight ? 0.05 : 0.05) + dot * distFalloff * (isLight ? 0.26 : 0.38);

            ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${alpha.toFixed(3)})`;
            ctx.strokeStyle = `rgba(${r}, ${g}, ${b}, ${(0.12 + distFalloff * 0.28).toFixed(3)})`;
            ctx.lineWidth = 1.0;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(bPt.x, bPt.y);
            ctx.lineTo(c.x, c.y);
            ctx.closePath();
            ctx.fill();
            ctx.stroke();
        };

        for (let row = 0; row < rows; row++) {
            for (let col = 0; col < cols; col++) {
                const i0 = row * stride + col;
                const p00 = pts[i0];
                const p10 = pts[i0 + 1];
                const p01 = pts[i0 + stride];
                const p11 = pts[i0 + stride + 1];
                if ((row + col) % 2 === 0) {
                    shadeTriangle(p00, p10, p11);
                    shadeTriangle(p00, p11, p01);
                } else {
                    shadeTriangle(p00, p10, p01);
                    shadeTriangle(p10, p11, p01);
                }
            }
        }
    }

    function frame(now) {
        if (!effectType || !ctx) return;
        const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
        lastTime = now;
        pointer.speed *= Math.max(0, 1 - dt * 5);

        if (effectType === "rain") drawRain(dt);
        else if (effectType === "matrix") drawMatrix(dt);
        else if (effectType === "snow") drawSnow(dt);
        else if (effectType === "waves") drawWaves(dt);
        else if (effectType === "fireflies") drawFireflies(dt);
        else if (effectType === "orbital") drawOrbital(dt);
        else if (effectType === "blueprint") drawBlueprint(dt);
        else if (effectType === "caustics") drawCaustics(dt);
        else if (effectType === "oscilloscope") drawOscilloscope(dt);
        else if (effectType === "origami") drawOrigami(dt);

        raf = requestAnimationFrame(frame);
    }

    function start() {
        if (!effectType || reduced.matches || document.hidden) return;
        ensureCanvas();
        resize();
        lastTime = performance.now();
        if (!raf) raf = requestAnimationFrame(frame);
    }

    function stop() {
        if (raf) cancelAnimationFrame(raf);
        raf = 0;
    }

    function applyEffect(detail) {
        const nextType = detail?.type && CUSTOM_TYPES.has(detail.type) ? detail.type : null;
        intensity = Number(detail?.intensity) || 1;
        if (!nextType) {
            effectType = null;
            destroyCanvas();
            return;
        }
        effectType = nextType;
        if (reduced.matches) {
            destroyCanvas();
            return;
        }
        ensureCanvas();
        resize();
        if (!document.hidden && !raf) {
            lastTime = performance.now();
            raf = requestAnimationFrame(frame);
        }
    }

    window.addEventListener("theme-effect-changed", event => applyEffect(event.detail));
    window.addEventListener("theme-changed", () => { glowCache = {}; });
    window.addEventListener("resize", () => { if (canvas) resize(); });
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) stop();
        else if (effectType) start();
    });
    window.addEventListener("pointermove", event => {
        if (pointer.active) {
            pointer.speed = Math.min(900, pointer.speed + Math.hypot(event.clientX - pointer.x, event.clientY - pointer.y) * 4);
        }
        pointer.x = event.clientX;
        pointer.y = event.clientY;
        pointer.active = true;
    }, {passive: true});
    window.addEventListener("pointerleave", () => { pointer.active = false; });
    reduced.addEventListener?.("change", () => {
        if (reduced.matches) destroyCanvas();
        else if (effectType) start();
    });

    const boot = () => {
        const current = document.documentElement.dataset.themeEffect;
        if (current && CUSTOM_TYPES.has(current)) {
            applyEffect({
                type: current,
                intensity: Number(document.documentElement.dataset.themeEffectIntensity || 1),
            });
        }
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
    else boot();
})();
