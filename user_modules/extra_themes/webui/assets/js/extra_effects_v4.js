// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 16:10 +08:00 harness:Antigravity
/* Lean custom animated canvas engine for the 4 Custom worlds:
 * orbital (Solaris), blueprint (Blueprint), caustics (Abyss), oscilloscope (Cyberdeck).
 */
(() => {
    const CUSTOM_TYPES = new Set(["orbital", "blueprint", "caustics", "oscilloscope"]);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");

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
    let glowCache = {};
    const pointer = {x: -9999, y: -9999, speed: 0, active: false};
    const rand = (min, max) => min + Math.random() * (max - min);

    function cssVar(name, fallback) {
        return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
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
        glowCache = {};
        if (!effectType || !width || !height) return;

        if (effectType === "orbital") {
            const maxR = Math.min(width, height) * 0.48;
            items = Array.from({length: 6}, (_, idx) => ({
                rx: maxR * (0.24 + idx * 0.145),
                ry: maxR * (0.16 + idx * 0.105),
                tilt: -0.28 + idx * 0.11,
                angle: rand(0, Math.PI * 2),
                speed: (0.28 - idx * 0.036) * (idx % 2 === 0 ? 1 : -1) * intensity,
                radius: 2.6 + (idx % 3) * 1.6,
                hasMoon: idx === 2 || idx === 4,
                moonAngle: rand(0, Math.PI * 2),
            }));
        } else if (effectType === "blueprint") {
            items = [
                {x: width * 0.22, y: height * 0.28, size: Math.min(width, height) * 0.11, rx: 0.4, ry: 0.2, kind: "cube"},
                {x: width * 0.78, y: height * 0.68, size: Math.min(width, height) * 0.12, rx: 0.1, ry: 0.6, kind: "octa"},
            ];
        } else if (effectType === "caustics") {
            items = Array.from({length: 3}, (_, idx) => ({
                x: width * (0.2 + idx * 0.3) + rand(-40, 40),
                y: height * (0.28 + (idx % 2) * 0.34),
                vx: rand(-8, 8), vy: rand(-12, -5),
                size: 24 + idx * 7,
                phase: rand(0, Math.PI * 2),
                tentacles: 5 + (idx % 2),
            }));
        } else if (effectType === "oscilloscope") {
            items = Array.from({length: 7}, () => ({
                angle: rand(0, Math.PI * 2),
                dist: rand(0.22, 0.88),
                brightness: 0,
            }));
        }
    }

    function drawOrbital(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#e2b451");
        const secondary = cssVar("--accent-secondary", "#f6d992");
        const cx = width * 0.52 + (pointer.active ? ((pointer.x / width) - 0.5) * 28 : 0);
        const cy = height * 0.50 + (pointer.active ? ((pointer.y / height) - 0.5) * 20 : 0);

        const sunSprite = glowSprite(120, primary);
        ctx.globalAlpha = 0.36;
        ctx.drawImage(sunSprite, cx - 72, cy - 72, 144, 144);
        ctx.globalAlpha = 0.6;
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
            ctx.globalAlpha = deg % 45 === 0 ? 0.28 : 0.12;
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

            ctx.strokeStyle = primary;
            ctx.globalAlpha = 0.24;
            ctx.lineWidth = 1.1;
            ctx.beginPath();
            ctx.ellipse(0, 0, orbit.rx, orbit.ry, 0, 0, Math.PI * 2);
            ctx.stroke();

            ctx.strokeStyle = secondary;
            ctx.globalAlpha = 0.52;
            ctx.lineWidth = 1.8;
            ctx.beginPath();
            const dir = orbit.speed >= 0 ? -1 : 1;
            for (let s = 0; s <= 12; s++) {
                const a = orbit.angle + dir * (s * 0.045);
                const px = Math.cos(a) * orbit.rx;
                const py = Math.sin(a) * orbit.ry;
                if (s === 0) ctx.moveTo(px, py);
                else ctx.lineTo(px, py);
            }
            ctx.stroke();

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
                ctx.globalAlpha = 0.30;
                ctx.beginPath();
                ctx.arc(px, py, orbit.radius * 3.0, 0, Math.PI * 2);
                ctx.stroke();
                ctx.globalAlpha = 0.85;
                ctx.beginPath();
                ctx.arc(mx, my, 1.8, 0, Math.PI * 2);
                ctx.fill();
            }
            ctx.restore();
        }
        ctx.globalAlpha = 1;
    }

    function drawBlueprint(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#60a5fa");
        const secondary = cssVar("--accent-secondary", "#93c5fd");

        const minor = 28;
        const major = minor * 4;
        ctx.strokeStyle = primary;
        ctx.lineWidth = 1;
        ctx.beginPath();
        for (let x = 0; x <= width; x += minor) {
            if (x % major === 0) continue;
            ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, height);
        }
        for (let y = 0; y <= height; y += minor) {
            if (y % major === 0) continue;
            ctx.moveTo(0, y + 0.5); ctx.lineTo(width, y + 0.5);
        }
        ctx.globalAlpha = 0.09;
        ctx.stroke();

        ctx.beginPath();
        for (let x = 0; x <= width; x += major) {
            ctx.moveTo(x + 0.5, 0); ctx.lineTo(x + 0.5, height);
        }
        for (let y = 0; y <= height; y += major) {
            ctx.moveTo(0, y + 0.5); ctx.lineTo(width, y + 0.5);
        }
        ctx.globalAlpha = 0.22;
        ctx.stroke();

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
            const verts = solid.kind === "cube"
                ? [[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]]
                : [[1.3,0,0],[-1.3,0,0],[0,1.3,0],[0,-1.3,0],[0,0,1.3],[0,0,-1.3]];
            const edges = solid.kind === "cube"
                ? [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]]
                : [[0,2],[0,3],[0,4],[0,5],[1,2],[1,3],[1,4],[1,5],[2,4],[4,3],[3,5],[5,2]];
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

            ctx.setLineDash([4, 5]);
            ctx.globalAlpha = 0.30;
            ctx.beginPath();
            ctx.arc(solid.x, solid.y, solid.size * 1.15, 0, Math.PI * 2);
            ctx.stroke();
            ctx.setLineDash([]);
        }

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

    function drawCaustics(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#22d3ee");
        const secondary = cssVar("--accent-secondary", "#818cf8");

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

            const aura = glowSprite(80, primary);
            ctx.globalAlpha = 0.40;
            ctx.drawImage(aura, -bellW * 1.9, -bellH * 1.9, bellW * 3.8, bellH * 3.8);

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

    function drawOscilloscope(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#f59e0b");
        const secondary = cssVar("--accent-secondary", "#fbbf24");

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
        ctx.globalAlpha = 0.20;
        ctx.beginPath();
        ctx.moveTo(rCx - rMax, rCy); ctx.lineTo(rCx + rMax, rCy);
        ctx.moveTo(rCx, rCy - rMax); ctx.lineTo(rCx, rCy + rMax);
        ctx.stroke();

        const sweepAngle = (clock * 1.15) % (Math.PI * 2);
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

    function frame(now) {
        if (!effectType || !ctx) return;
        const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
        lastTime = now;
        pointer.speed *= Math.max(0, 1 - dt * 5);

        if (effectType === "orbital") drawOrbital(dt);
        else if (effectType === "blueprint") drawBlueprint(dt);
        else if (effectType === "caustics") drawCaustics(dt);
        else if (effectType === "oscilloscope") drawOscilloscope(dt);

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
