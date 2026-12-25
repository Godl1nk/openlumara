# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-22 22:24 +08:00 harness:Antigravity
"""Collect request timings and display inference-host telemetry in WebUI."""

import asyncio
import os
import time
from collections import deque
from contextlib import aclosing, contextmanager
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp

import channels.webui.api as webui
import core
from .hardware import number, private_ipv4
from .llama_swap import LlamaSwap

HARDWARE_CACHE_TTL_SECONDS = 3
VRAM_HOT_C = 95
COLLECTOR_ERRORS = {401: "token_rejected", 403: "peer_rejected", 404: "endpoint_missing"}
OUTPUT_EVENTS = ("content", "reasoning", "tool_call_delta")

current_sample = ContextVar("monitoring_current_sample", default=None)


def total(rows, field):
    values = [row[field] for row in rows if row.get(field) is not None]
    return sum(values) if values else None


def percentiles(values):
    if not values:
        return [None, None]
    ordered = sorted(values)
    result = []
    for fraction in (0.5, 0.95):
        position = (len(ordered) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        result.append(round(ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower), 1))
    return result


class RequestSample:
    def __init__(self, source, model):
        self.started = time.monotonic()
        self.row = {"time": time.time(), "source": source, "model": model, "status": "ok"}
        self.previous = None
        self.gaps = deque(maxlen=96)
        self.loading = False
        self.server_timed = False
        self.engine_read_at = None

    def read_metadata(self, usage=None, timings=None):
        usage = usage or {}
        timings = timings or {}
        fields = {
            "input": usage.get("prompt_tokens", timings.get("prompt_n")),
            "output": usage.get("completion_tokens", timings.get("predicted_n")),
            "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", timings.get("cache_n")),
            "prefill_rate": timings.get("prompt_per_second"),
            "decode_rate": timings.get("predicted_per_second"),
            "prefill_ms": timings.get("prompt_ms"),
            "decode_ms": timings.get("predicted_ms"),
        }
        self.row.update({name: value for name, fallback in fields.items() if (value := number(fallback)) is not None})

    def observe(self, token):
        event = token.get("type")
        if event == "error":
            self.row["status"] = "error"
        elif event == "model_load_progress":
            self.loading = True
        elif event == "timings":
            self.read_metadata(timings=token.get("content"))
        elif event == "token_usage":
            if isinstance(token.get("usage"), dict):
                self.read_metadata(usage=token["usage"])
            elif "input" not in self.row and (prompt_tokens := number(token.get("content"))) is not None:
                self.row["input"] = prompt_tokens
        elif event in OUTPUT_EVENTS:
            now = time.monotonic()
            self.loading = False
            if self.previous is None:
                self.row["ttft_ms"] = (now - self.started) * 1000
            elif now - self.previous >= 0.001:
                self.gaps.append((now - self.previous) * 1000)
            self.previous = now

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 09:10 +08:00 harness:Claude
    def engine_timings(self, engine):
        """Timings from a new engine log line, unless the server streams its own."""
        if self.server_timed or self.previous is None or not engine or not engine.get("decode_rate"):
            return None
        first_output = self.started + self.row["ttft_ms"] / 1000
        # An older line can belong to the request that ran before this one.
        if engine["at"] < first_output or engine["at"] == self.engine_read_at:
            return None
        self.engine_read_at = engine["at"]
        return {
            "predicted_n": engine["output"],
            "predicted_per_second": engine["decode_rate"],
            "predicted_ms": engine["output"] / engine["decode_rate"] * 1000,
        }

    def finish(self):
        self.finished = time.time()
        self.row["total_ms"] = (time.monotonic() - self.started) * 1000
        if "decode_rate" not in self.row and self.row.get("output", 0) > 1 and self.previous is not None:
            seconds = self.previous - self.started - self.row["ttft_ms"] / 1000
            if seconds > 0:
                self.row["decode_rate"] = (self.row["output"] - 1) / seconds
                self.row["decode_estimate"] = True


class Monitoring(core.module.Module):
    """Show inference speed, recent requests, and hardware on the inference host."""

    category = "utilities"
    settings = {
        "collector_url": {
            "default": "",
            "type": "url",
            "description": "Inference host /stats URL, for example http://10.0.0.2:8765/stats.",
        },
        "collector_token": {"default": "", "description": "The token that the collector was started with."},
        "collector_wireguard": {
            "default": False,
            "description": "Allow HTTP to a private IPv4 address already routed through WireGuard. Enable only when that route uses WireGuard.",
        },
        "llama_swap_logs": {
            "default": True,
            "description": "When the API server is llama-swap, read its loaded models and engine log for live speed. Uses the API key of that provider.",
        },
        "gpu_warm": {"default": 75, "description": "GPU temperature warning in °C."},
        "gpu_hot": {"default": 85, "description": "GPU temperature alert in °C."},
    }

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 19:10 +08:00 harness:Claude
    async def on_ready(self):
        # runs again after a settings change, which keeps the measurements
        if not hasattr(self, "requests"):
            self.requests = deque(maxlen=1024)
            self.active = set()
            self.started = time.monotonic()
            self.hardware_lock = asyncio.Lock()
            self.hardware = None
            self.hardware_history = deque(maxlen=36)
            self.sampled = 0
            self.collector_settings = None
            self.llama_swap = LlamaSwap()
        self._attach_observer()

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:20 +08:00 harness:Claude
    async def on_background(self):
        """Phone alert when a GPU overheats, then quiet until it has cooled down."""
        alerted = False
        while True:
            await asyncio.sleep(60)
            phone_alerts = self.manager.modules.get("phone_alerts")
            if phone_alerts is None or not phone_alerts.wants("heat"):
                continue
            hot = self.config.get("gpu_hot")
            readings = [
                (f"{gpu['name']}{part}", gpu.get(field), limit)
                for gpu in (await self._read_hardware())["gpus"]
                for part, field, limit in (("", "temperature", hot), (" memory", "vram_temperature", VRAM_HOT_C))
                if gpu.get(field) is not None
            ]
            too_hot = [f"{name}: {temperature:g} °C" for name, temperature, limit in readings if temperature >= limit]
            if too_hot and not alerted:
                phone_alerts.send_alert("heat", "GPU is too hot", ", ".join(too_hot), "/#monitoring", "gpu-heat", always=True)
                alerted = True
            elif readings and all(temperature < limit - 5 for _, temperature, limit in readings):
                alerted = False

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 09:10 +08:00 harness:Claude
    def _watch_llama_swap(self, model):
        """Follow the engine log of the server behind this model. Returns None when that is turned off."""
        if not self.config.get("llama_swap_logs"):
            self.llama_swap.close()
            return None
        provider = self._provider(model)
        self.llama_swap.watch(provider.get("url"), provider.get("key"), self.manager.API._ssl_ctx)
        return self.llama_swap

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 11:20 +08:00 harness:Claude
    def _provider(self, model):
        """The server behind this model. The original OpenLumara has one for all models, under `api`."""
        find = getattr(self.manager.API, "find_provider_for_model", None)
        return (find(model)[0] if find else None) or core.config.get("api", default={})

    def _attach_observer(self):
        api = self.manager.API
        send, stream, request = api.send, api.send_stream, api._request

        async def observed_send(*args, **kwargs):
            with self._measure(kwargs.get("model")) as record:
                token = current_sample.set(record)
                try:
                    return await send(*args, **kwargs)
                finally:
                    current_sample.reset(token)

        async def observed_stream(*args, **kwargs):
            async with aclosing(stream(*args, **kwargs)) as events:
                with self._measure(kwargs.get("model")) as record:
                    llama_swap = self._watch_llama_swap(record.row["model"])
                    server = llama_swap and llama_swap.root
                    async for token in events:
                        record.observe(token)
                        if token.get("type") == "timings" and token.get("content"):
                            record.server_timed = True
                        yield token
                        if not server or server != llama_swap.root or token.get("type") not in OUTPUT_EVENTS:
                            continue
                        if timings := record.engine_timings(llama_swap.current()):
                            engine_token = {"type": "timings", "content": timings}
                            record.observe(engine_token)
                            yield engine_token

        async def observed_request(*args, **kwargs):
            response = await request(*args, **kwargs)
            record = current_sample.get()
            if record is not None and isinstance(response, dict):
                record.read_metadata(response.get("usage"), response.get("timings"))
            return response

        self.observers = {
            "send": (send, observed_send),
            "send_stream": (stream, observed_stream),
            "_request": (request, observed_request),
        }
        for name, (_, observer) in self.observers.items():
            setattr(api, name, observer)

    @webui.route("snapshot", method="GET", admin_only=True)
    async def _route_snapshot(self, body=None, query=None):
        return await self._snapshot(query or {})

    async def on_shutdown(self):
        self.llama_swap.close()
        api = self.manager.API
        for name, (original, observer) in self.observers.items():
            if getattr(api, name) is observer:
                setattr(api, name, original)

    @contextmanager
    def _measure(self, model):
        record = RequestSample(getattr(self.channel, "name", "internal"), model or self.manager.API.get_model())
        self.active.add(record)
        try:
            yield record
        except (asyncio.CancelledError, GeneratorExit):
            record.row["status"] = "cancelled"
            raise
        except Exception:
            record.row["status"] = "error"
            raise
        finally:
            record.finish()
            self.active.discard(record)
            self.requests.append(record)

    def _record_hardware_history(self, sample):
        ram_used, ram_total = sample.get("ram_used_mib"), sample.get("ram_total_mib")
        self.hardware_history.append({
            "cpu": sample.get("cpu"),
            "ram_pct": round(100 * ram_used / ram_total, 1) if ram_used is not None and ram_total else None,
            "disk_read_bps": total(sample.get("disks", []), "read_bps"),
            "disk_write_bps": total(sample.get("disks", []), "write_bps"),
            "net_rx_bps": total(sample.get("network", []), "receive_bps"),
            "net_tx_bps": total(sample.get("network", []), "transmit_bps"),
            "gpus": [{"utilization": gpu.get("utilization"), "power_w": gpu.get("power_w")} for gpu in sample["gpus"]],
        })

    def _collector_token(self):
        if token := self.config.get("collector_token").strip():
            return token
        # where the token was kept before it became a setting
        saved = Path(core.get_data_path("monitoring-collector.token"))
        return saved.read_text(encoding="ascii").strip() if saved.is_file() else os.environ.get("OPENLUMARA_MONITOR_TOKEN", "").strip()

    async def _read_hardware(self):
        url = self.config.get("collector_url").strip()
        token = self._collector_token()
        if not url:
            return {"status": "unconfigured", "gpus": []}
        if not token:
            return {"status": "unauthenticated", "gpus": []}
        settings = (url, token, self.config.get("collector_wireguard"))
        async with self.hardware_lock:
            if self.collector_settings != settings or time.monotonic() - self.sampled >= HARDWARE_CACHE_TTL_SECONDS:
                self.collector_settings = settings
                self.hardware = await self._ask_collector(*settings)
                self.sampled = time.monotonic()
                if self.hardware["status"] == "online":
                    self._record_hardware_history(self.hardware)
            return self.hardware

    async def _ask_collector(self, url, token, wireguard):
        def failed(status):
            return {"status": status, "gpus": []}

        # the token never travels in the clear over a public network
        target = urlsplit(url)
        private = target.hostname in ("127.0.0.1", "::1", "localhost") or (wireguard and private_ipv4(target.hostname))
        if not target.hostname or target.scheme != "https" and not (target.scheme == "http" and private):
            return failed("invalid_configuration")
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.get(url, headers={"Authorization": f"Bearer {token}"}, allow_redirects=False) as response:
                    if response.status != 200:
                        return failed(COLLECTOR_ERRORS.get(response.status, "unavailable"))
                    return {"gpus": [], **await response.json(), "status": "online"}
        except asyncio.TimeoutError:
            return failed("timed_out")
        except (aiohttp.ClientError, ValueError, TypeError):
            return failed("unavailable")

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 09:10 +08:00 harness:Claude
    async def _read_llama_swap(self, model):
        llama_swap = self._watch_llama_swap(model)
        if llama_swap is None:
            return None
        await llama_swap.read_models()
        if llama_swap.status not in ("online", "unreachable"):
            return None
        return {
            "status": llama_swap.status,
            "models": llama_swap.models,
            "live": llama_swap.current(),
            "last": llama_swap.last,
        }

    def _connection(self, engine):
        loading = any(record.loading for record in self.active)
        if loading or engine and any(entry["state"] == "starting" for entry in engine["models"]):
            return "Loading / swapping"
        if engine:
            if engine["status"] == "unreachable":
                return "Disconnected"
            return "Connected" if engine["models"] else "Standby"
        # OpenLumara connects on the first request, so no connection yet is not a failure.
        return "Connected" if self.manager.API.connected else "Standby"

    async def _snapshot(self, query):
        minutes = {"5": 5, "60": 60}.get(query.get("minutes"), 15)
        hardware = await self._read_hardware()
        cutoff = time.time() - 3600
        while self.requests and self.requests[0].finished < cutoff:
            self.requests.popleft()
        last = self.requests[-1].row if self.requests else {}
        temperatures = [gpu["temperature"] for gpu in hardware["gpus"] if gpu.get("temperature") is not None]
        temp = max(temperatures, default=None)
        warm, hot = self.config.get("gpu_warm"), self.config.get("gpu_hot")
        thermal = "hot" if temp is not None and temp >= hot else "warm" if temp is not None and temp >= warm else ""
        alerts = []
        if thermal:
            alerts.append(f"GPU temperature {temp:g} °C")
        for index, gpu in enumerate(hardware["gpus"]):
            if gpu.get("used_mib") is not None and gpu.get("total_mib") and gpu["used_mib"] / gpu["total_mib"] >= 0.95:
                alerts.append(f"GPU {index} VRAM ≥ 95%")
            vram_temp = gpu.get("vram_temperature")
            if vram_temp is not None and vram_temp >= VRAM_HOT_C:
                alerts.append(f"GPU {index} VRAM {vram_temp:g} °C")
        ram_temp = hardware.get("ram_temp_c")
        if ram_temp is not None and ram_temp >= 70:
            alerts.append(f"RAM temperature {ram_temp:g} °C")
        ram_used, ram_total = hardware.get("ram_used_mib"), hardware.get("ram_total_mib")
        if ram_used is not None and ram_total and ram_used / ram_total >= 0.95:
            alerts.append("System RAM ≥ 95%")
        if (hardware.get("ram_ecc_ue") or 0) > 0:
            alerts.append(f"RAM ECC uncorrectable ({int(hardware['ram_ecc_ue'])})")
        if last.get("ttft_ms", 0) >= 5000:
            alerts.append("Last request TTFT ≥ 5 s")
        summary = {"last": last, "gpu_temp": temp, "thermal": thermal, "alerts": alerts}
        if query.get("summary") == "1":
            return summary

        api = self.manager.API
        model = api.get_model()
        engine = await self._read_llama_swap(model)
        backend = self._provider(model).get("name") or ("llama.cpp router" if api._router_origin else "OpenAI-compatible")
        window_start = time.time() - minutes * 60
        records = [record for record in self.requests if record.finished >= window_start]
        rows = [record.row for record in records]
        ttft = [row["ttft_ms"] for row in rows if "ttft_ms" in row]
        gaps = [gap for record in records for gap in record.gaps]
        channels = {}
        for row in rows:
            source = channels.setdefault(row["source"], {"requests": 0, "input": 0, "output": 0})
            source["requests"] += 1
            for field in ("input", "output"):
                source[field] += row.get(field, 0)
        return {
            **summary,
            "hardware": hardware,
            "history": list(self.hardware_history),
            "backend": backend,
            "model": model,
            "max_context": api.get_max_context(model) if hasattr(api, "get_max_context") else core.config.get("api", "max_context"),
            "window_minutes": minutes,
            "gpu_thresholds": {"warm": warm, "hot": hot},
            "connection": self._connection(engine),
            "engine": engine,
            "uptime": int(time.monotonic() - self.started),
            "active": len(self.active),
            "requests": list(reversed(rows[-150:])),
            "request_count": len(rows),
            "rpm": len(rows) / minutes,
            "channels": channels,
            "error_rate": sum(row["status"] == "error" for row in rows) / len(rows) * 100 if rows else None,
            "ttft": percentiles(ttft),
            "chunk_gap": percentiles(gaps),
        }
