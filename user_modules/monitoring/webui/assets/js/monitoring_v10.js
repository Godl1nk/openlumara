// -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-22 22:30 +08:00 harness:Antigravity
(() => {
    const endpoint = "/api/ext/monitoring/snapshot";
    const route = "#monitoring";
    const integer = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
    const decimal = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });
    const valid = value => Number.isFinite(value);
    const format = (value, suffix = "", formatter = decimal) => valid(value) ? formatter.format(value) + suffix : "N/A";
    const duration = value => valid(value) && value >= 1000 ? format(value / 1000, " s") : format(value, " ms", integer);

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:45 +08:00 harness:Claude
    // the light mode colours in our styles follow this; first in line, so nothing reads the old one
    window.addEventListener("theme-changed", ({ detail }) => {
        document.documentElement.dataset.themeMode = detail.mode;
    }, true);

    const VIEWS = [
        { id: "overview", key: "1", label: "Overview" },
        { id: "gpu", key: "2", label: "GPU" },
        { id: "cpu", key: "3", label: "CPU" },
        { id: "system", key: "4", label: "System" },
        { id: "requests", key: "5", label: "Requests" },
    ];

    const COLLECTOR_STATUS = {
        online: "Collector online",
        unavailable: "Collector unreachable",
        unconfigured: "Collector URL not set",
        unauthenticated: "Collector token not set",
        invalid_configuration: "Check Collector URL and WireGuard setting",
        token_rejected: "Collector rejected the token",
        peer_rejected: "Collector rejected the source address",
        endpoint_missing: "Collector /stats endpoint missing",
        timed_out: "Collector timed out over the network",
    };

    async function fetchSnapshot(query = "") {
        const response = await fetch(query ? endpoint + "?" + query : endpoint, {
            cache: "no-store", headers: { "X-OpenLumara": "1" },
        });
        if (response.status === 404) throw new Error("Monitoring endpoint missing. Restart OpenLumara after updating the module.");
        if (response.status === 401) throw new Error("Sign in to OpenLumara to view monitoring data.");
        if (response.status === 403) throw new Error("Monitoring requires WebUI admin access.");
        if (!response.ok) throw new Error(`Monitoring server returned HTTP ${response.status}.`);
        const result = await response.json();
        if (!result.success) throw new Error("Monitoring is unavailable");
        return result.data;
    }

    function poll(delay, update, allowed = () => true) {
        let timer;
        let running = false;
        let rerun = false;
        async function tick() {
            clearTimeout(timer);
            if (document.hidden || !allowed()) return;
            if (running) {
                rerun = true;
                return;
            }
            running = true;
            try {
                await update();
            } finally {
                running = false;
                if (rerun) {
                    rerun = false;
                    tick();
                } else if (!document.hidden && allowed()) {
                    timer = setTimeout(tick, delay());
                }
            }
        }
        document.addEventListener("visibilitychange", tick);
        tick();
        return tick;
    }

    function chip(element) {
        const ttft = element.querySelector('[data-chip="ttft"]');
        const gpu = element.querySelector('[data-chip="gpu"]');
        const alert = element.querySelector('[data-chip="alert"]');
        const refresh = poll(() => 15000, async () => {
            try {
                const data = await fetchSnapshot("summary=1");
                ttft.textContent = duration(data.last.ttft_ms);
                gpu.textContent = "GPU " + format(data.gpu_temp, "°", integer);
                gpu.dataset.severity = data.thermal;
                alert.hidden = !data.alerts.length;
                element.title = data.alerts.join(" · ") || "Open monitoring";
            } catch {
                ttft.textContent = "—";
                gpu.textContent = "GPU —";
                gpu.dataset.severity = "";
                alert.hidden = true;
                element.title = "Monitoring is unavailable";
            }
        }, () => location.hash !== route);
        window.addEventListener("hashchange", refresh);
    }

    const get = id => document.getElementById("monitor-" + id);
    const setText = (node, value) => {
        if (node && node.textContent !== String(value)) node.textContent = value;
    };
    const put = (id, value) => setText(get(id), value);
    const create = (tag, value) => {
        const node = document.createElement(tag);
        if (value !== undefined) node.textContent = value;
        return node;
    };

    // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-23 16:20 +08:00 harness:Claude
    // changes only what differs: swapping everything in on each update blinks while a phone scrolls
    function patch(current, next) {
        if (current.nodeName !== next.nodeName) {
            current.replaceWith(next);
            return;
        }
        if (current.nodeType === Node.TEXT_NODE) {
            if (current.data !== next.data) current.data = next.data;
            return;
        }
        for (const { name } of [...current.attributes]) {
            if (!next.hasAttribute(name)) current.removeAttribute(name);
        }
        for (const { name, value } of next.attributes) {
            if (current.getAttribute(name) !== value) current.setAttribute(name, value);
        }
        fill(current, ...next.childNodes);
    }

    function fill(container, ...nodes) {
        nodes.forEach((node, index) => {
            const current = container.childNodes[index];
            if (current) patch(current, node);
            else container.append(node);
        });
        while (container.childNodes.length > nodes.length) container.lastChild.remove();
    }

    function fillEmpty(container, message) {
        const note = create("p", message);
        note.className = "monitor-empty";
        fill(container, note);
    }

    function formatUptime(seconds) {
        if (!valid(seconds)) return "N/A";
        const days = Math.floor(seconds / 86400);
        const hours = Math.floor((seconds % 86400) / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const parts = [];
        if (days) parts.push(days + "d");
        if (hours || days) parts.push(hours + "h");
        parts.push(minutes + "m");
        return parts.join(" ");
    }

    function formatContext(tokens) {
        if (!valid(tokens) || tokens <= 0) return "";
        return tokens >= 1024 ? Math.round(tokens / 1024) + "K" : integer.format(tokens);
    }

    function throughput(value) {
        if (!valid(value)) return "N/A";
        if (value >= 2 ** 20) return format(value / 2 ** 20, " MiB/s");
        if (value >= 1024) return format(value / 1024, " KiB/s");
        return format(value, " B/s", integer);
    }

    function progress(label, value, severity = "") {
        const bar = create("progress");
        bar.max = 100;
        bar.value = valid(value) ? Math.max(0, Math.min(100, value)) : 0;
        bar.setAttribute("aria-label", label);
        if (severity) bar.dataset.severity = severity;
        return bar;
    }

    function sparkline(values, { width = 240, height = 36, minSlots = 24, maxVal = null, severity = "" } = {}) {
        const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        svg.setAttribute("class", "monitor-spark");
        svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
        svg.setAttribute("preserveAspectRatio", "none");
        if (severity) svg.dataset.severity = severity;
        const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
        svg.append(path);
        fillSparkPath(path, values, { width, height, minSlots, maxVal });
        return svg;
    }

    function fillSparkPath(path, values, { width = 240, height = 36, minSlots = 24, maxVal = null } = {}) {
        if (!path) return;
        const series = (values || []).filter(valid).slice(-36);
        if (!series.length) {
            path.setAttribute("d", "");
            return;
        }
        const ceiling = Math.max(1, maxVal || 0, ...series);
        const slots = Math.max(series.length, minSlots);
        const step = width / slots;
        const gap = Math.min(2, step * 0.25);
        const inset = width - step * series.length;
        const baseline = height - 2;
        const usable = height - 5;
        const bars = series.map((value, index) => {
            const left = inset + step * index;
            const barHeight = Math.max(2, usable * value / ceiling);
            const top = baseline - barHeight;
            const right = Math.max(left + 1, left + step - gap);
            return `M${left.toFixed(1)} ${baseline}V${top.toFixed(1)}H${right.toFixed(1)}V${baseline}Z`;
        });
        path.setAttribute("d", bars.join(""));
    }

    function plotSvg(id, values, options = {}) {
        const svg = get(id + "-plot");
        if (!svg) return;
        const box = svg.viewBox.baseVal;
        fillSparkPath(svg.querySelector("path"), values, {
            width: box.width || 240,
            height: box.height || 36,
            ...options,
        });
    }

    function tuiBox(legendText, primaryText, subText) {
        const box = create("fieldset");
        box.className = "monitor-box";
        box.append(create("legend", legendText), create("strong", primaryText), create("small", subText));
        return box;
    }

    function meter(label, used, total, unavailable = "N/A") {
        const row = create("div");
        const head = create("div");
        head.className = "monitor-meter-head";
        const percent = valid(used) && valid(total) && total > 0 ? Math.min(100, used * 100 / total) : null;
        const value = valid(percent)
            ? `${format(used / 1024, "")} / ${format(total / 1024, " GiB")} (${format(percent, "%", integer)})`
            : unavailable;
        head.append(create("span", label), create("strong", value));
        row.append(head);
        if (valid(percent)) {
            const severity = percent >= 95 ? "hot" : percent >= 85 ? "warm" : "";
            row.append(progress(label, percent, severity));
        }
        return row;
    }

    function metricRow(label, value, severity = "") {
        const row = create("div");
        const val = create("dd", value);
        if (severity) val.dataset.severity = severity;
        row.append(create("dt", label), val);
        return row;
    }

    function tempSeverity(temperature, thresholds) {
        if (!valid(temperature)) return "";
        if (temperature >= thresholds.hot) return "hot";
        if (temperature >= thresholds.warm) return "warm";
        return "";
    }

    function renderGpus(hardware, history, thresholds) {
        const gpus = hardware.gpus || [];
        const container = get("gpus");
        if (!gpus.length) {
            put("gpu-summary", "No GPU data");
            fillEmpty(container, "GPU telemetry unavailable.");
            return;
        }
        const totalUsed = gpus.reduce((sum, gpu) => sum + (gpu.used_mib || 0), 0);
        const totalVram = gpus.reduce((sum, gpu) => sum + (gpu.total_mib || 0), 0);
        const totalPower = gpus.reduce((sum, gpu) => sum + (gpu.power_w || 0), 0);
        const powerKnown = gpus.some(gpu => valid(gpu.power_w));
        put("gpu-summary", [
            `${gpus.length} ${gpus.length === 1 ? "device" : "devices"}`,
            totalVram > 0 ? `VRAM ${format(totalUsed / 1024, "")} / ${format(totalVram / 1024, " GiB")}` : null,
            powerKnown ? `${format(totalPower, " W", integer)} total` : null,
        ].filter(Boolean).join(" · "));

        const groups = gpus.map((gpu, index) => {
            const group = create("div");
            group.className = "monitor-gpu-group";

            const header = create("div");
            header.className = "monitor-gpu-header";
            const pcieLabel = valid(gpu.pcie_gen) && valid(gpu.pcie_width)
                ? `PCIe Gen${integer.format(gpu.pcie_gen)} x${integer.format(gpu.pcie_width)}`
                : "";
            const headerMeta = [
                pcieLabel,
                valid(gpu.clock_mhz) ? format(gpu.clock_mhz, " MHz", integer) : "",
                valid(gpu.fan_pct) ? "Fan " + format(gpu.fan_pct, "%", integer) : "",
            ].filter(Boolean).join(" · ");
            header.append(create("strong", `GPU ${index} · ${gpu.name}`), create("span", headerMeta));

            const grid = create("div");
            grid.className = "monitor-tui-grid monitor-tui-5";

            const loadSeries = history.map(point => point.gpus?.[index]?.utilization);
            const loadBox = tuiBox("GPU load", format(gpu.utilization, " %", integer), gpu.name);
            loadBox.append(progress(`GPU ${index} load`, gpu.utilization));
            if (loadSeries.some(valid)) loadBox.append(sparkline(loadSeries, { maxVal: 100 }));

            const vramPct = valid(gpu.used_mib) && valid(gpu.total_mib) && gpu.total_mib > 0
                ? Math.min(100, gpu.used_mib * 100 / gpu.total_mib) : null;
            const vramSeverity = valid(vramPct) ? (vramPct >= 95 ? "hot" : vramPct >= 85 ? "warm" : "") : "";
            const vramSub = [
                valid(vramPct) ? `${format(vramPct, "%", integer)} used` : "unavailable",
                valid(gpu.vram_temperature) ? `VRAM ${format(gpu.vram_temperature, " °C", integer)}` : null,
            ].filter(Boolean).join(" · ");
            const vramBox = tuiBox(
                "VRAM",
                valid(vramPct) ? `${format(gpu.used_mib / 1024, "")} / ${format(gpu.total_mib / 1024, " GiB")}` : "N/A",
                vramSub,
            );
            if (valid(gpu.vram_temperature)) {
                const vramThermal = tempSeverity(gpu.vram_temperature, { warm: 85, hot: 95 });
                if (vramThermal) vramBox.querySelector("small").dataset.severity = vramThermal;
            }
            vramBox.append(progress(`GPU ${index} VRAM`, vramPct, vramSeverity));

            const thermal = tempSeverity(gpu.temperature, thresholds);
            const tempPct = valid(gpu.temperature) ? Math.min(100, gpu.temperature) : 0;
            const tempBox = tuiBox(
                "GPU temp",
                format(gpu.temperature, " °C", integer),
                valid(gpu.fan_pct) ? `Fan ${format(gpu.fan_pct, "%", integer)}` : `warn ${thresholds.warm}° / hot ${thresholds.hot}°`,
            );
            if (thermal) tempBox.querySelector("strong").dataset.severity = thermal;
            tempBox.append(progress(`GPU ${index} temperature`, tempPct, thermal));

            const powerPct = valid(gpu.power_w) && valid(gpu.power_limit_w) && gpu.power_limit_w > 0
                ? Math.min(100, gpu.power_w * 100 / gpu.power_limit_w) : null;
            const powerSeries = history.map(point => point.gpus?.[index]?.power_w);
            const powerBox = tuiBox(
                "Power",
                format(gpu.power_w, " W", integer),
                valid(gpu.power_limit_w) ? `of ${format(gpu.power_limit_w, " W", integer)} limit` : "limit N/A",
            );
            if (valid(powerPct)) powerBox.append(progress(`GPU ${index} power`, powerPct));
            if (powerSeries.some(valid)) powerBox.append(sparkline(powerSeries, { maxVal: gpu.power_limit_w || null }));

            const pcieBox = tuiBox(
                "PCIe & clock",
                pcieLabel || format(gpu.clock_mhz, " MHz", integer),
                pcieLabel ? `${format(gpu.clock_mhz, " MHz", integer)} graphics` : "graphics clock",
            );
            const kv = create("div");
            kv.className = "monitor-kv-mini";
            kv.append(create("span", "Fan"), create("span", format(gpu.fan_pct, "%", integer)));
            pcieBox.append(kv);

            grid.append(loadBox, vramBox, tempBox, powerBox, pcieBox);
            group.append(header, grid);
            return group;
        });
        fill(container, ...groups);
    }

    function renderCpu(hardware, history) {
        const cores = hardware.cores || [];
        const sensors = hardware.cpu_sensors || [];
        const cpuThresholds = { warm: 75, hot: 88 };
        const threads = cores.reduce((sum, core) => sum + (core.threads || 0), 0);
        const topology = cores.length ? `${cores.length} cores · ${threads} threads` : "Topology unavailable";

        const loadParts = [hardware.load_1m, hardware.load_5m, hardware.load_15m].filter(valid);
        const loadText = loadParts.length ? loadParts.map(val => val.toFixed(2)).join(" ") : "N/A";
        put("cpu-summary", [
            hardware.cpu_model || null,
            topology,
            loadParts.length ? "load " + loadText : null,
        ].filter(Boolean).join(" · "));

        put("cpu-total", format(hardware.cpu, " %"));
        put("cpu-topology", topology);
        const cpuBar = get("cpu-bar");
        cpuBar.value = valid(hardware.cpu) ? Math.min(100, hardware.cpu) : 0;
        cpuBar.dataset.severity = valid(hardware.cpu) && hardware.cpu >= 90 ? "warm" : "";
        plotSvg("cpu", history.map(point => point.cpu), { maxVal: 100 });

        const coreTemps = cores.map(core => core.temperature).filter(valid);
        const pkgSensor = sensors.find(sensor => /package|tctl|tdie/i.test(sensor.name)) || sensors[0];
        const pkgTemp = pkgSensor ? pkgSensor.temperature : (coreTemps.length ? Math.max(...coreTemps) : null);
        const pkgSeverity = tempSeverity(pkgTemp, cpuThresholds);
        put("cpu-pkg-temp", format(pkgTemp, " °C", integer));
        get("cpu-pkg-temp").dataset.severity = pkgSeverity;
        put("cpu-model", hardware.cpu_model || "CPU model N/A");
        const tempBar = get("cpu-temp-bar");
        tempBar.value = valid(pkgTemp) ? Math.min(100, pkgTemp) : 0;
        tempBar.dataset.severity = pkgSeverity;
        fill(get("cpu-sensors"), ...sensors.map(sensor => {
            const tag = create("span", `${sensor.name} · ${format(sensor.temperature, " °C", integer)}`);
            tag.dataset.severity = tempSeverity(sensor.temperature, cpuThresholds);
            return tag;
        }));

        const clocks = cores.map(core => core.clock_mhz).filter(valid);
        const clockRange = clocks.length
            ? (Math.round(Math.min(...clocks)) === Math.round(Math.max(...clocks))
                ? format(clocks[0], " MHz", integer)
                : `${format(Math.min(...clocks), "", integer)}–${format(Math.max(...clocks), " MHz", integer)}`)
            : "N/A";
        put("cpu-clock-range", clockRange);
        put("cpu-loadavg", "Load avg " + loadText);
        put("host-uptime", formatUptime(hardware.host_uptime_s));
        put("cpu-temp-range", coreTemps.length
            ? `${format(Math.min(...coreTemps), "", integer)}–${format(Math.max(...coreTemps), " °C", integer)}`
            : "N/A");

        put("cores-legend", cores.length
            ? `All CPU cores · ${cores.length} physical · ${threads} threads`
            : "All CPU cores");

        const coreGrid = get("cores");
        if (!cores.length) {
            fillEmpty(coreGrid, "Per-core telemetry unavailable.");
            return;
        }
        fill(coreGrid, ...cores.map(core => {
            const cell = create("div");
            cell.className = "monitor-core-cell";

            const top = create("div");
            top.className = "monitor-core-top";
            const nameWrap = create("span");
            const label = create("span", core.name);
            label.className = "monitor-core-name";
            nameWrap.append(label);
            if (valid(core.threads)) {
                const threadTag = create("span", `${integer.format(core.threads)}T`);
                threadTag.className = "monitor-core-threads";
                nameWrap.append(threadTag);
            }
            const tempNode = create("span", format(core.temperature, "°C", integer));
            tempNode.className = "monitor-core-temp";
            tempNode.dataset.severity = tempSeverity(core.temperature, cpuThresholds);
            top.append(nameWrap, tempNode);

            const utilSeverity = valid(core.utilization) && core.utilization >= 90 ? "warm" : "";
            const bar = progress(`${core.name} utilization`, core.utilization, utilSeverity);

            const bottom = create("div");
            bottom.className = "monitor-core-bottom";
            const utilNode = create("span", format(core.utilization, "%"));
            utilNode.className = "monitor-core-util";
            const clockNode = create("span", format(core.clock_mhz, " MHz", integer));
            clockNode.className = "monitor-core-clock";
            bottom.append(utilNode, clockNode);

            cell.append(top, bar, bottom);
            return cell;
        }));
    }

    function renderSystem(hardware, history) {
        const ramThresholds = { warm: 55, hot: 70 };
        const ramSensors = hardware.ram_sensors || [];
        const sensorTemps = ramSensors.map(sensor => sensor.temperature).filter(valid);
        const peakRamTemp = valid(hardware.ram_temp_c)
            ? hardware.ram_temp_c
            : (sensorTemps.length ? Math.max(...sensorTemps) : null);
        const ramTempSeverity = tempSeverity(peakRamTemp, ramThresholds);

        const ramSummary = valid(hardware.ram_used_mib) && valid(hardware.ram_total_mib)
            ? `RAM ${format(hardware.ram_used_mib / 1024, "")} / ${format(hardware.ram_total_mib / 1024, " GiB")}`
            : null;
        const ramTempSummary = valid(peakRamTemp) ? `RAM ${format(peakRamTemp, " °C", integer)}` : null;
        const rootSummary = valid(hardware.root_used_mib) && valid(hardware.root_total_mib)
            ? `Root ${format(hardware.root_used_mib / 1024, "")} / ${format(hardware.root_total_mib / 1024, " GiB")}`
            : null;
        const netLinks = hardware.network || [];
        put("system-summary", [
            ramSummary,
            ramTempSummary,
            rootSummary,
            netLinks.length ? `${netLinks.length} interfaces` : null,
        ].filter(Boolean).join(" · ") || "—");

        put("memory-legend", hardware.ram_spec ? `Memory · ${hardware.ram_spec}` : "Memory");

        fill(
            get("memory"),
            meter("System RAM", hardware.ram_used_mib, hardware.ram_total_mib),
            meter("Swap", hardware.swap_used_mib, hardware.swap_total_mib, hardware.swap_total_mib === 0 ? "Disabled" : "N/A"),
        );

        const ramTempLabel = valid(peakRamTemp)
            ? (sensorTemps.length > 1 && Math.round(Math.min(...sensorTemps)) !== Math.round(Math.max(...sensorTemps))
                ? `${format(Math.min(...sensorTemps), "", integer)}–${format(Math.max(...sensorTemps), " °C", integer)}`
                : format(peakRamTemp, " °C", integer))
            : "N/A";
        const ramTempEl = get("ram-temp");
        if (ramTempEl) {
            setText(ramTempEl, ramTempLabel);
            ramTempEl.dataset.severity = ramTempSeverity;
        }
        const ramTempBar = get("ram-temp-bar");
        if (ramTempBar) {
            ramTempBar.value = valid(peakRamTemp) ? Math.min(85, peakRamTemp) : 0;
            ramTempBar.dataset.severity = ramTempSeverity;
            ramTempBar.hidden = !valid(peakRamTemp);
        }
        const sensorBox = get("ram-sensors");
        if (sensorBox) {
            if (ramSensors.length) {
                fill(sensorBox, ...ramSensors.map(sensor => {
                    const tag = create("span", `${sensor.name} · ${format(sensor.temperature, " °C", integer)}`);
                    tag.dataset.severity = tempSeverity(sensor.temperature, ramThresholds);
                    return tag;
                }));
            } else {
                const hint = create("span", "No DIMM thermal sensor exposed");
                hint.className = "monitor-sensor-muted";
                fill(sensorBox, hint);
            }
        }

        const availMib = valid(hardware.ram_available_mib)
            ? hardware.ram_available_mib
            : (valid(hardware.ram_total_mib) && valid(hardware.ram_used_mib)
                ? Math.max(0, hardware.ram_total_mib - hardware.ram_used_mib)
                : null);
        const detailRows = [];
        if (valid(availMib)) {
            detailRows.push(metricRow("Available", `${format(availMib / 1024, " GiB")}`));
        }
        if (valid(hardware.ram_cached_mib) || valid(hardware.ram_buffers_mib)) {
            const cacheParts = [
                valid(hardware.ram_cached_mib) ? `${format(hardware.ram_cached_mib / 1024, " GiB")} cache` : null,
                valid(hardware.ram_buffers_mib) ? `${format(hardware.ram_buffers_mib / 1024, " GiB")} buf` : null,
            ].filter(Boolean);
            detailRows.push(metricRow("Cached / Buffers", cacheParts.join(" · ")));
        }
        if (valid(hardware.ram_free_mib) || valid(hardware.ram_shared_mib)) {
            const freeParts = [
                valid(hardware.ram_free_mib) ? `${format(hardware.ram_free_mib / 1024, " GiB")} free` : null,
                valid(hardware.ram_shared_mib) ? `${format(hardware.ram_shared_mib / 1024, " GiB")} shmem` : null,
            ].filter(Boolean);
            detailRows.push(metricRow("Free / Shared", freeParts.join(" · ")));
        }
        if (valid(hardware.ram_ecc_ce) || valid(hardware.ram_ecc_ue)) {
            const ce = hardware.ram_ecc_ce || 0;
            const ue = hardware.ram_ecc_ue || 0;
            const eccSev = ue > 0 ? "hot" : ce > 0 ? "warm" : "";
            detailRows.push(metricRow("ECC errors", `${integer.format(ce)} CE · ${integer.format(ue)} UE`, eccSev));
        }
        fill(get("ram-details"), ...detailRows);
        plotSvg("ram", history.map(point => point.ram_pct), { maxVal: 100 });

        // -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-14 10:10 +08:00 harness:Antigravity
        const mounts = hardware.mounts || [];
        const storageMeters = mounts.length
            ? mounts.map(item => meter(item.name === "/" ? "Root /" : item.name, item.used_mib, item.total_mib))
            : [meter("Root /", hardware.root_used_mib, hardware.root_total_mib)];
        fill(get("storage"), ...storageMeters);

        const disks = hardware.disks || [];
        fill(get("disks"), ...(disks.length ? disks.map(disk => {
            const row = create("div");
            row.className = "monitor-disk-item";
            const top = create("div");
            top.className = "monitor-disk-top";
            const dt = create("dt");
            dt.append(create("span", disk.name));
            if (valid(disk.temperature)) {
                const tempSpan = create("span", ` · ${format(disk.temperature, "°C", integer)}`);
                if (disk.temperature >= 70) tempSpan.dataset.severity = "hot";
                else if (disk.temperature >= 55) tempSpan.dataset.severity = "warm";
                dt.append(tempSpan);
            }
            const dd = create("dd", `R ${throughput(disk.read_bps)} · W ${throughput(disk.write_bps)}`);
            top.append(dt, dd);
            row.append(top);
            const metaParts = [
                disk.model || null,
                valid(disk.size_mib) ? format(disk.size_mib / 1024, " GiB") : null,
                disk.mount || null,
            ].filter(Boolean);
            if (metaParts.length) {
                const meta = create("small", metaParts.join(" · "));
                meta.className = "monitor-disk-meta";
                row.append(meta);
            }
            return row;
        }) : [metricRow("Block devices", "N/A")]));
        plotSvg("disk", history.map(point => (point.disk_read_bps || 0) + (point.disk_write_bps || 0)));

        fill(get("network"), ...(netLinks.length ? netLinks.map(link =>
            metricRow(link.name, `RX ${throughput(link.receive_bps)} · TX ${throughput(link.transmit_bps)}`)
        ) : [metricRow("Interfaces", "N/A")]));
        plotSvg("net", history.map(point => (point.net_rx_bps || 0) + (point.net_tx_bps || 0)));
    }

    let visibleRows = "";
    let expanded = null;
    function renderRequests(rows, windowMinutes) {
        const signature = JSON.stringify(rows) + ":" + windowMinutes;
        if (visibleRows === signature) return;
        visibleRows = signature;
        const body = get("requests");
        const focusKey = body.contains(document.activeElement) ? document.activeElement.dataset.request : null;
        const fragment = document.createDocumentFragment();
        let restoreFocus;
        rows.forEach(data => {
            const key = String(data.time);
            const row = create("tr");
            const details = create("tr");
            details.className = "monitor-request-details";
            details.hidden = expanded !== key;
            const description = create("td");
            description.colSpan = 8;
            description.textContent = [
                data.model || "Unknown model",
                "TTFT " + duration(data.ttft_ms),
                "Prefill " + duration(data.prefill_ms),
                "Decode " + duration(data.decode_ms),
                "Total " + duration(data.total_ms),
            ].join("  ·  ");
            details.append(description);

            const timeCell = create("td");
            const button = create("button", new Date(data.time * 1000).toLocaleTimeString());
            button.type = "button";
            button.dataset.request = key;
            button.setAttribute("aria-expanded", String(!details.hidden));
            button.addEventListener("click", () => {
                expanded = details.hidden ? key : null;
                visibleRows = "";
                renderRequests(rows, windowMinutes);
                get("requests").querySelectorAll("button").forEach(item => {
                    if (item.dataset.request === key) item.focus({ preventScroll: true });
                });
            });
            if (key === focusKey) restoreFocus = button;
            timeCell.append(button);
            row.append(timeCell);

            const statusLabel = { ok: "Done", error: "Error", cancelled: "Cancel" }[data.status] || data.status;
            const statusCell = create("td", statusLabel);
            statusCell.dataset.status = data.status;
            row.append(statusCell);

            row.append(create("td", data.source || "—"));
            for (const value of [
                format(data.input, "", integer),
                format(data.cached, "", integer),
                format(data.output, "", integer),
                format(data.decode_rate, data.decode_estimate ? " est." : ""),
                duration(data.total_ms),
            ]) {
                const cell = create("td", value);
                cell.className = "num";
                row.append(cell);
            }
            fragment.append(row, details);
        });
        if (!rows.length) {
            const row = create("tr");
            const cell = create("td", `No requests in the last ${windowMinutes} minutes.`);
            cell.colSpan = 8;
            row.append(cell);
            fragment.append(row);
        }
        body.replaceChildren(fragment);
        restoreFocus?.focus({ preventScroll: true });
    }

    function renderModelState(data) {
        const last = data.last || {};
        let state = "idle";
        if (data.connection === "Loading / swapping") state = "loading";
        else if (data.active > 0 || data.engine?.live) state = "active";
        else if (data.connection === "Disconnected" || last.status === "error") state = "error";

        const labels = { idle: "Idle", loading: "Loading", active: "Generating", error: "Error" };
        document.querySelectorAll(".monitor-state-states [data-state]").forEach(node => {
            const active = node.dataset.state === state;
            node.dataset.active = String(active);
            setText(node, active ? `[${labels[node.dataset.state]}]` : labels[node.dataset.state]);
        });

        const bar = get("state-bar");
        const maxCtx = data.max_context;
        const usedTokens = valid(last.input) ? last.input + (valid(last.output) ? last.output : 0) : null;
        if (valid(usedTokens) && valid(maxCtx) && maxCtx > 0) {
            const percent = Math.min(100, usedTokens * 100 / maxCtx);
            bar.value = percent;
            bar.dataset.severity = percent >= 90 ? "hot" : percent >= 75 ? "warm" : "";
            put("context-text", `Context ${integer.format(usedTokens)} / ${integer.format(maxCtx)} tok · ${integer.format(percent)}%`);
        } else {
            bar.value = state === "active" ? 100 : state === "loading" ? 50 : 0;
            bar.dataset.severity = state === "error" ? "hot" : state === "loading" ? "warm" : "";
            put("context-text", data.active > 0 ? `${integer.format(data.active)} active request` : data.engine?.live ? "Serving another client" : "Idle");
        }
    }

    function render(data) {
        const last = data.last || {};
        const hardware = data.hardware || { status: "unavailable", gpus: [] };
        const history = data.history || [];
        const thresholds = data.gpu_thresholds || { warm: 75, hot: 85 };

        put("backend", data.backend || "—");
        put("model", data.model || "N/A");
        put("context-cap", formatContext(data.max_context));
        // -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 09:10 +08:00 harness:Claude
        const engine = data.engine;
        const live = engine?.live;
        const loadedModels = (engine?.models || []).map(entry => entry.model);
        const connectionLabel = data.active > 0 && data.connection === "Connected"
            ? `Generating · ${integer.format(data.active)} active`
            : data.connection === "Standby" ? (engine ? "Ready · no model loaded" : "Ready")
            : data.connection === "Connected" && loadedModels.length ? `Connected · ${loadedModels.join(", ")} loaded`
            : data.connection;
        put("connection", connectionLabel);
        get("connection").dataset.status = ["Connected", "Standby"].includes(data.connection) ? "ok" : "warning";
        put("uptime", "Monitor up " + formatUptime(data.uptime));

        renderModelState(data);

        const collectorText = COLLECTOR_STATUS[hardware.status] || "Collector unavailable";
        put("collector", collectorText);
        get("collector").dataset.status = hardware.status === "online" ? "ok" : "warning";
        get("connect").hidden = hardware.status === "online";
        put("footer-collector", collectorText);

        const alertText = data.alerts.length ? data.alerts.join(" · ") : "None";
        put("alerts", alertText);
        get("alerts").dataset.severity = data.alerts.length ? "warm" : "";
        const inlineAlerts = get("alerts-inline");
        setText(inlineAlerts, data.alerts.length ? "Alert: " + alertText : "");
        inlineAlerts.dataset.severity = data.alerts.length ? "warm" : "";

        put("inference-meta", `${data.window_minutes || 15}m window · ${format(data.rpm)} rpm · ${format(data.error_rate, "%")} err`);
        if (valid(live?.decode_rate)) {
            put("decode", format(live.decode_rate, " tok/s"));
            put("decode-sub", `live · ${live.phase} · ${format(live.output, " tok", integer)}`);
        } else if (valid(last.decode_rate)) {
            put("decode", format(last.decode_rate, " tok/s") + (last.decode_estimate ? " est." : ""));
            put("decode-sub", "last request");
        } else {
            put("decode", format(engine?.last?.decode_rate, " tok/s"));
            put("decode-sub", engine?.last ? "last request · another client" : "last request");
        }
        put("prefill", valid(live?.read) ? format(100 * live.read / live.prompt, "%", integer) : format(last.prefill_rate, " tok/s"));
        put("prefill-sub", valid(live?.read)
            ? `live · read ${integer.format(live.read)} of ${integer.format(live.prompt)} tok`
            : "prompt · last request");
        put("cache-sub", "reused / new tokens" + (valid(engine?.last?.expert_cache) ? ` · expert cache ${format(engine.last.expert_cache, "%")}` : ""));
        plotSvg("decode", data.requests.map(row => row.decode_rate).reverse());
        plotSvg("prefill", data.requests.map(row => row.prefill_rate).reverse());

        put("ttft", data.ttft.map(duration).join(" / "));
        get("ttft").dataset.severity = data.ttft[1] >= 5000 ? "hot" : data.ttft[1] >= 2000 ? "warm" : "";
        put("gap-sub", "stream gap " + data.chunk_gap.map(duration).join(" / "));
        put("last", valid(last.total_ms)
            ? `${duration(last.total_ms)} · ${format(last.input, " in", integer)} / ${format(last.output, " out", integer)}`
            : "N/A");
        put("cache", valid(last.cached)
            ? format(last.cached, " cached", integer) +
              (valid(last.input) ? " / " + format(Math.max(0, last.input - last.cached), " new", integer) : "")
            : "N/A");
        put("load-mini", `${integer.format(data.active || 0)} active · ${format(data.rpm)} rpm`);

        renderGpus(hardware, history, thresholds);
        renderCpu(hardware, history);
        renderSystem(hardware, history);

        put("active", format(data.active, "", integer));
        put("rpm", format(data.rpm));
        put("errors", format(data.error_rate, "%"));
        fill(get("channels"), ...Object.entries(data.channels || {}).map(([name, source]) =>
            create("p", `${name} · ${format(source.requests, " req", integer)} · ${format(source.input, " in", integer)} / ${format(source.output, " out", integer)}`),
        ));
        put("count", data.request_count > data.requests.length
            ? `${data.requests.length} of ${data.request_count} requests`
            : format(data.request_count, " requests", integer));
        renderRequests(data.requests || [], data.window_minutes || 15);
    }

    function dashboard(pane) {
        const main = pane.querySelector(".monitor-main");
        const pause = get("pause");
        const refreshBtn = get("refresh");
        const mode = get("mode");
        const notice = get("notice");
        let paused = false;
        let generating = false;
        let windowMinutes = "15";
        let scrolledAt = -Infinity;
        pane.addEventListener("scroll", () => { scrolledAt = performance.now(); }, { passive: true });

        // a line that wraps differently would move the page under your finger
        async function scrollSettled() {
            while (performance.now() - scrolledAt < 200) await new Promise(resolve => setTimeout(resolve, 100));
        }

        function setView(viewId) {
            const target = VIEWS.find(item => item.id === viewId) || VIEWS[0];
            main.dataset.view = target.id;
            put("view-title", target.label);
            pane.querySelectorAll(".monitor-tabs button").forEach(button => {
                const item = VIEWS.find(entry => entry.id === button.dataset.tab);
                const active = item && item.id === target.id;
                button.setAttribute("aria-pressed", String(active));
                if (item) button.textContent = active ? `[${item.key} ${item.label}]` : `${item.key} ${item.label}`;
            });
        }

        async function fetchAndRender(force = false) {
            try {
                const data = await fetchSnapshot("minutes=" + windowMinutes);
                await scrollSettled();
                if ((!force && paused) || pane.hidden) return;
                render(data);
                generating = data.active > 0 || Boolean(data.engine?.live);
                notice.hidden = true;
            } catch (error) {
                if ((!force && paused) || pane.hidden) return;
                notice.textContent = error instanceof TypeError ? "Could not reach Monitoring. Retrying." : error.message;
                put("connection", "Unavailable");
                get("connection").dataset.status = "warning";
                notice.hidden = false;
            }
        }

        function setWindow(minutes) {
            windowMinutes = minutes;
            pane.querySelectorAll(".monitor-window-group button").forEach(button => {
                const active = button.dataset.window === minutes;
                button.setAttribute("aria-pressed", String(active));
                button.textContent = active ? `[${button.dataset.window}m]` : `${button.dataset.window}m`;
            });
            if (paused) fetchAndRender(true);
            else refresh();
        }

        function togglePause() {
            paused = !paused;
            pause.textContent = paused ? "Resume" : "Pause";
            pause.setAttribute("aria-pressed", String(paused));
            mode.textContent = paused ? "[FROZEN]" : "[LIVE]";
            mode.dataset.status = paused ? "warning" : "ok";
            refresh();
        }

        function cycleView() {
            const index = VIEWS.findIndex(item => item.id === (main.dataset.view || "overview"));
            setView(VIEWS[(index + 1) % VIEWS.length].id);
        }

        const refresh = poll(() => (generating ? 1000 : 5000), () => fetchAndRender(false), () => !paused && !pane.hidden);

        pane.querySelectorAll(".monitor-tabs button").forEach(button =>
            button.addEventListener("click", () => setView(button.dataset.tab)),
        );
        pane.querySelectorAll(".monitor-window-group button").forEach(button =>
            button.addEventListener("click", () => setWindow(button.dataset.window)),
        );
        pause.addEventListener("click", togglePause);
        refreshBtn.addEventListener("click", () => (paused ? fetchAndRender(true) : refresh()));
        pane.querySelectorAll(".monitor-keybinds button").forEach(button => {
            button.addEventListener("click", () => {
                if (button.dataset.action === "cycle") cycleView();
                else if (button.dataset.action === "pause") togglePause();
                else if (button.dataset.action === "refresh") (paused ? fetchAndRender(true) : refresh());
                else if (button.dataset.action === "chat") location.hash = "#";
            });
        });

        document.addEventListener("keydown", event => {
            if (pane.hidden || event.ctrlKey || event.metaKey || event.altKey) return;
            const tag = event.target?.tagName;
            if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || event.target?.isContentEditable) return;
            const viewMatch = VIEWS.find(item => item.key === event.key);
            if (viewMatch) {
                event.preventDefault();
                setView(viewMatch.id);
            } else if (event.key === " ") {
                event.preventDefault();
                togglePause();
            } else if (event.key === "r" || event.key === "R") {
                event.preventDefault();
                if (paused) fetchAndRender(true);
                else refresh();
            } else if (event.key === "Escape") {
                event.preventDefault();
                location.hash = "#";
            }
        });

        return refresh;
    }

    function collectorTokenForm() {
        const form = create("form");
        form.className = "monitor-token-form";
        form.innerHTML = '<label>Collector token<input type="password" autocomplete="new-password" spellcheck="false" required></label><button type="submit">Save token</button><p role="status"></p>';
        const input = form.querySelector("input");
        const submit = form.querySelector('button[type="submit"]');
        const message = form.querySelector('[role="status"]');
        form.addEventListener("submit", async event => {
            event.preventDefault();
            submit.disabled = true;
            message.textContent = "";
            try {
                const response = await fetch("/api/ext/monitoring/collector-token", {
                    method: "POST",
                    headers: { "X-OpenLumara": "1", "Content-Type": "application/json" },
                    body: JSON.stringify({ token: input.value.trim() }),
                });
                if (!response.ok) {
                    const messages = {
                        401: "Sign in again, then save the token.",
                        403: "Token saving requires WebUI admin access.",
                        404: "Token endpoint missing. Update the Monitoring module on the server and restart OpenLumara.",
                    };
                    const result = await response.json().catch(() => ({}));
                    throw new Error(messages[response.status] || result.message || `Could not save the collector token (HTTP ${response.status}).`);
                }
                input.value = "";
                message.textContent = "Collector token saved.";
            } catch (error) {
                message.textContent = error instanceof TypeError ? "Could not reach OpenLumara." : error.message;
            } finally {
                submit.disabled = false;
            }
        });
        return form;
    }

    function attachCollectorSettings() {
        const modals = document.getElementById("modals");
        if (!modals) return;
        function mount() {
            const panel = modals.querySelector(".module-drilldown");
            if (!panel || panel.querySelector(".monitor-token-form")) return;
            if (panel.querySelector(".section-title")?.textContent.trim().toLowerCase() !== "monitoring") return;
            const label = Array.from(panel.querySelectorAll(".setting-parent label"))
                .find(field => field.textContent.trim().toLowerCase() === "collector url");
            const field = label?.closest(".setting-parent");
            if (field) field.after(collectorTokenForm());
        }
        const observer = new MutationObserver(mount);
        observer.observe(modals, { childList: true, characterData: true, subtree: true });
        mount();
    }

    function dashboardLink(className, content) {
        const link = create("a");
        link.className = className;
        link.href = route;
        link.setAttribute("aria-label", "Open monitoring");
        link.title = "Monitoring";
        link.innerHTML = content;
        return link;
    }

    function setupPage(wrapper) {
        const pane = create("section");
        pane.className = "monitor-page";
        pane.hidden = true;
        pane.setAttribute("aria-label", "Monitoring");
        wrapper.append(pane);
        let loading;
        let refresh;
        let opener;

        wrapper.addEventListener("click", event => {
            const link = event.target.closest(".monitor-nav, .monitor-chip");
            if (link) {
                opener = link;
                if (link.classList.contains("monitor-nav") && location.hash === route) {
                    event.preventDefault();
                    location.hash = "#";
                }
                return;
            }
            const tab = event.target.closest(".sidebar-tab[data-tab]:not(.monitor-nav)");
            if (tab && location.hash === route) {
                const ui = window.Alpine?.store("ui");
                const alreadyOpen = tab.classList.contains("active") && !ui?.sidebarCollapsed && !ui?.isMobile;
                location.hash = "#";
                if (alreadyOpen) event.stopImmediatePropagation();
            }
        }, true);

        async function update() {
            const open = location.hash === route;
            const wasOpen = !pane.hidden;
            wrapper.classList.toggle("monitor-open", open);
            pane.hidden = !open;
            const nav = wrapper.querySelector(".monitor-nav");
            if (open) nav?.setAttribute("aria-current", "page");
            else nav?.removeAttribute("aria-current");
            if (!open) {
                if (wasOpen) opener?.focus({ preventScroll: true });
                return;
            }
            const ui = window.Alpine?.store("ui");
            if (ui?.isMobile) ui.showSidebar = false;
            if (!refresh) {
                if (!loading) {
                    const status = create("p", "Loading monitoring…");
                    status.className = "monitor-main";
                    status.setAttribute("role", "status");
                    pane.replaceChildren(status);
                    loading = fetch("/ext-assets/monitoring/dashboard.html", { cache: "no-store" })
                        .then(response => {
                            if (!response.ok) throw new Error("Monitoring page unavailable");
                            return response.text();
                        })
                        .then(html => new DOMParser().parseFromString(html, "text/html").querySelector(".monitor-main"))
                        .then(main => {
                            if (!main) throw new Error("Monitoring page unavailable");
                            pane.replaceChildren(main);
                            refresh = dashboard(pane);
                        })
                        .catch(() => {
                            status.textContent = "Could not open Monitoring. ";
                            const back = create("a", "Back to chat");
                            back.href = "#";
                            status.append(back);
                        })
                        .finally(() => { loading = null; });
                }
                await loading;
            } else {
                refresh();
            }
            if (!pane.hidden && !wasOpen) pane.querySelector(".monitor-close")?.focus({ preventScroll: true });
        }
        window.addEventListener("hashchange", update);
        update();
    }

    function findTerminalTab(root = document) {
        const direct = root.querySelector(
            '.sidebar-tab[data-tab="shell/terminal"], .sidebar-tab[data-tab$="/terminal"], .sidebar-tab[data-tab*="terminal" i]',
        );
        if (direct) return direct;
        return Array.from(root.querySelectorAll(".sidebar-tab")).find(item => {
            const label = (item.getAttribute("title") || item.getAttribute("aria-label") || "").trim().toLowerCase();
            return label === "terminal" || label.includes("terminal");
        }) || null;
    }

    function mountSidebarNav() {
        const icon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12h4l2.5-7 4 14 2.5-7H21"/></svg>';
        function place() {
            const terminal = findTerminalTab();
            const tabList = document.querySelector(".sidebar-tab-list");
            const footer = document.querySelector(".sidebar-tabbar-footer");
            const tabbar = document.querySelector(".sidebar-tabbar");
            if (!terminal && !tabList && !footer && !tabbar) return false;

            let nav = document.querySelector(".monitor-nav");
            if (!nav) {
                nav = dashboardLink("sidebar-tab ext monitor-nav", icon);
                nav.dataset.tab = "monitoring";
            }
            if (terminal) {
                if (terminal.nextElementSibling !== nav) terminal.after(nav);
                return true;
            }
            if (tabList) {
                if (nav.parentElement !== tabList) tabList.append(nav);
                return false;
            }
            if (footer) {
                if (nav.parentElement !== footer) footer.prepend(nav);
                return false;
            }
            if (tabbar && nav.parentElement !== tabbar) tabbar.append(nav);
            return false;
        }

        if (place()) return;
        const target = document.getElementById("sidebar") || document.body;
        const observer = new MutationObserver(() => {
            if (place()) observer.disconnect();
        });
        observer.observe(target, { childList: true, subtree: true });
        document.addEventListener("alpine:initialized", () => {
            if (place()) observer.disconnect();
        }, { once: true });
    }

    function init() {
        if (document.body.hasAttribute("data-monitor-page")) {
            window.location.replace("/" + route);
            return;
        }
        if (window.ADMIN_SETTINGS_DISABLED) return;
        const wrapper = document.getElementById("main-wrapper");
        if (!wrapper) return;
        attachCollectorSettings();
        mountSidebarNav();

        const rate = document.getElementById("tok-rate");
        if (rate) {
            const element = dashboardLink("monitor-chip",
                '<span>TTFT <strong data-chip="ttft">—</strong></span><span data-chip="gpu">GPU —</span><span class="monitor-dot" data-chip="alert" hidden></span>');
            rate.after(element);
            chip(element);
        }
        setupPage(wrapper);
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, { once: true });
    else init();
})();
