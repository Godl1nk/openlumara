// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 15:23 +08:00 harness:Antigravity
/* Custom animated background effects for Extra Themes (rain, matrix, snow, waves, fireflies). */
(() => {
    const CUSTOM_TYPES = new Set(["rain", "matrix", "snow", "waves", "fireflies"]);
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
    let glowCache = {};
    const pointer = {x: -9999, y: -9999, active: false};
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
        ripples = [];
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
        glowCache = {};
        if (!effectType || !width || !height) return;

        if (effectType === "rain") {
            const count = Math.round(Math.min(130, (width * height) / 14000) * intensity);
            items = Array.from({length: count}, () => ({
                x: rand(-60, width + 60),
                y: rand(-height, height),
                len: rand(14, 34),
                speed: rand(420, 780),
                alt: Math.random() < 0.28,
                alpha: rand(0.18, 0.52),
            }));
        } else if (effectType === "matrix") {
            const fontSize = 15;
            const cols = Math.max(12, Math.floor(width / fontSize));
            items = Array.from({length: cols}, (_, idx) => ({
                x: idx * fontSize + 2,
                y: rand(-height, height),
                speed: rand(70, 185) * intensity,
                stepTimer: 0,
                fontSize,
                trail: Math.floor(rand(10, 22)),
                chars: Array.from({length: 24}, () => MATRIX_GLYPHS[Math.floor(Math.random() * MATRIX_GLYPHS.length)]),
            }));
        } else if (effectType === "snow") {
            const count = Math.round(Math.min(120, (width * height) / 15000) * intensity);
            items = Array.from({length: count}, () => {
                const depth = rand(0.35, 1.0);
                return {
                    x: rand(0, width),
                    y: rand(0, height),
                    r: 1.0 + depth * 2.8,
                    vy: (18 + depth * 38) * intensity,
                    vx: rand(-10, 10),
                    phase: rand(0, Math.PI * 2),
                    alpha: 0.25 + depth * 0.55,
                };
            });
        } else if (effectType === "fireflies") {
            const count = Math.round(Math.min(58, (width * height) / 26000) * intensity);
            items = Array.from({length: count}, () => ({
                x: rand(0, width),
                y: rand(0, height),
                vx: rand(-16, 16),
                vy: rand(-12, 12),
                r: rand(1.6, 3.6),
                phase: rand(0, Math.PI * 2),
                pulseSpeed: rand(1.2, 2.8),
                alt: Math.random() < 0.3,
            }));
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
                const idx = Math.floor(Math.random() * col.chars.length);
                col.chars[idx] = MATRIX_GLYPHS[Math.floor(Math.random() * MATRIX_GLYPHS.length)];
            }
            const headY = col.y;
            for (let t = 0; t < col.trail; t++) {
                const cy = headY - t * col.fontSize;
                if (cy < -col.fontSize || cy > height + col.fontSize) continue;
                const glyph = col.chars[t % col.chars.length];
                if (t === 0) {
                    ctx.fillStyle = headColor;
                    ctx.globalAlpha = 0.72;
                } else {
                    ctx.fillStyle = primary;
                    ctx.globalAlpha = Math.max(0.03, (1 - t / col.trail) * 0.42);
                }
                ctx.fillText(glyph, col.x, cy);
            }
            if (headY - col.trail * col.fontSize > height + 30) {
                col.y = rand(-220, -20);
                col.speed = rand(70, 185) * intensity;
            }
        }
        ctx.globalAlpha = 1;
    }

    function drawSnow(dt) {
        ctx.clearRect(0, 0, width, height);
        const color = cssVar("--effect-color", "#e0f2fe");
        const sprite = glowSprite(24, color);

        for (const flake of items) {
            flake.phase += dt * 1.1;
            let swirl = Math.sin(flake.phase) * 18;
            if (pointer.active) {
                const dx = flake.x - pointer.x;
                const dy = flake.y - pointer.y;
                const distSq = dx * dx + dy * dy;
                if (distSq < 18000 && distSq > 1) {
                    const push = (1 - Math.sqrt(distSq) / 134) * 55;
                    swirl += (dx / Math.sqrt(distSq)) * push;
                }
            }
            flake.x += (flake.vx + swirl) * dt;
            flake.y += flake.vy * dt;
            if (flake.y > height + 10) {
                flake.y = -10;
                flake.x = rand(0, width);
            }
            if (flake.x < -15) flake.x = width + 15;
            if (flake.x > width + 15) flake.x = -15;

            ctx.globalAlpha = flake.alpha;
            const drawSize = flake.r * 3.6;
            ctx.drawImage(sprite, flake.x - drawSize / 2, flake.y - drawSize / 2, drawSize, drawSize);
        }
        ctx.globalAlpha = 1;
    }

    function drawWaves(dt) {
        ctx.clearRect(0, 0, width, height);
        clock += dt * intensity;
        const primary = cssVar("--effect-color", "#f43f5e");
        const secondary = cssVar("--accent-secondary", "#38bdf8");
        const horizonY = height * 0.58;

        // Glowing retro horizon sun
        const sunRadius = Math.min(width, height) * 0.16;
        const sunX = width * 0.5 + (pointer.active ? ((pointer.x / width) - 0.5) * 32 : 0);
        const sunGrad = ctx.createRadialGradient(sunX, horizonY, 0, sunX, horizonY, sunRadius * 1.7);
        sunGrad.addColorStop(0, "rgba(251, 146, 60, 0.30)");
        sunGrad.addColorStop(0.5, "rgba(244, 63, 94, 0.14)");
        sunGrad.addColorStop(1, "transparent");
        ctx.fillStyle = sunGrad;
        ctx.fillRect(0, horizonY - sunRadius * 1.8, width, sunRadius * 2.2);

        // Animated scrolling perspective grid below horizon
        ctx.strokeStyle = primary;
        ctx.lineWidth = 1;
        const hLines = 11;
        const speedOffset = (clock * 0.42) % 1;
        for (let i = 0; i < hLines; i++) {
            const p = (i + speedOffset) / hLines;
            const y = horizonY + Math.pow(p, 2.2) * (height - horizonY);
            ctx.globalAlpha = 0.06 + p * 0.24;
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(width, y);
            ctx.stroke();
        }
        const vLines = 14;
        for (let i = -vLines; i <= vLines; i++) {
            const spread = i / vLines;
            ctx.globalAlpha = 0.12;
            ctx.beginPath();
            ctx.moveTo(sunX + spread * width * 0.16, horizonY);
            ctx.lineTo(sunX + spread * width * 1.35, height);
            ctx.stroke();
        }

        // Flowing neon ribbons along horizon
        for (let band = 0; band < 2; band++) {
            ctx.strokeStyle = band === 0 ? primary : secondary;
            ctx.globalAlpha = band === 0 ? 0.36 : 0.28;
            ctx.lineWidth = band === 0 ? 2 : 1.4;
            ctx.beginPath();
            for (let x = 0; x <= width; x += 18) {
                const wave = Math.sin(x * 0.0055 + clock * (1.2 + band * 0.4) + band * 2.1) * (16 + band * 10)
                    + Math.cos(x * 0.011 - clock * 0.8) * 7;
                const y = horizonY - 10 + wave;
                if (x === 0) ctx.moveTo(x, y);
                else ctx.lineTo(x, y);
            }
            ctx.stroke();
        }
        ctx.globalAlpha = 1;
    }

    function drawFireflies(dt) {
        ctx.clearRect(0, 0, width, height);
        const primary = cssVar("--effect-color", "#a3e635");
        const secondary = cssVar("--accent-secondary", "#2dd4bf");
        const spriteA = glowSprite(34, primary);
        const spriteB = glowSprite(34, secondary);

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
            const speed = Math.hypot(bug.vx, bug.vy);
            if (speed > 36) {
                bug.vx = (bug.vx / speed) * 36;
                bug.vy = (bug.vy / speed) * 36;
            }
            bug.x += bug.vx * dt;
            bug.y += bug.vy * dt;
            if (bug.x < -20) bug.x = width + 20;
            if (bug.x > width + 20) bug.x = -20;
            if (bug.y < -20) bug.y = height + 20;
            if (bug.y > height + 20) bug.y = -20;

            const pulse = 0.22 + 0.68 * (0.5 + 0.5 * Math.sin(bug.phase));
            const size = bug.r * (5.5 + pulse * 3.5);
            ctx.globalAlpha = pulse;
            ctx.drawImage(bug.alt ? spriteB : spriteA, bug.x - size / 2, bug.y - size / 2, size, size);
        }
        ctx.globalAlpha = 1;
    }

    function frame(now) {
        if (!effectType || !ctx) return;
        const dt = Math.min(0.05, Math.max(0.001, (now - lastTime) / 1000));
        lastTime = now;

        if (effectType === "rain") drawRain(dt);
        else if (effectType === "matrix") drawMatrix(dt);
        else if (effectType === "snow") drawSnow(dt);
        else if (effectType === "waves") drawWaves(dt);
        else if (effectType === "fireflies") drawFireflies(dt);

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
    window.addEventListener("theme-changed", () => {
        glowCache = {};
    });
    window.addEventListener("resize", () => {
        if (canvas) resize();
    });
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) stop();
        else if (effectType) start();
    });
    window.addEventListener("pointermove", event => {
        pointer.x = event.clientX;
        pointer.y = event.clientY;
        pointer.active = true;
    }, {passive: true});
    window.addEventListener("pointerleave", () => {
        pointer.active = false;
    });
    reduced.addEventListener?.("change", () => {
        if (reduced.matches) destroyCanvas();
        else if (effectType) start();
    });

    // Hydrate if a custom effect theme was already applied before this script ran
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
