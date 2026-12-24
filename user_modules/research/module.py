# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 14:07 +08:00 harness:Antigravity
"""Autonomous IterResearch deep research engine + SSRF-hardened web/PDF/YouTube reader."""

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from urllib.parse import quote
from uuid import uuid4

import aiohttp
from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import deep, engine

engine = reload(engine)
deep = reload(deep)

DEPTH_PRESETS = {
    "quick": {"max_rounds": 2, "min_rounds": 1, "max_urls_per_round": 2, "max_time": 120},
    "standard": {"max_rounds": 4, "min_rounds": 2, "max_urls_per_round": 3, "max_time": 240},
    "deep": {"max_rounds": 6, "min_rounds": 3, "max_urls_per_round": 4, "max_time": 420},
}

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


class Research(core.module.Module):
    """Autonomous multi-round Deep Research engine plus smart web/PDF/YouTube reader."""

    category = "web"
    dependencies = ["beautifulsoup4", "ddgs"]
    settings = {
        "max_rounds": {"default": 4, "description": "Default maximum search/synthesis rounds for standard depth."},
        "max_time_sec": {"default": 240, "description": "Default time budget in seconds for a deep research run."},
        "extraction_concurrency": {"default": 2, "description": "Concurrent page extractions (keep 1-2 for single local GPUs)."},
        "searxng_url": {"default": "", "description": "Optional SearXNG base URL (leave blank to use DDGS automatically)."},
    }

    async def on_ready(self):
        if getattr(self, "_worker", None):
            return
        self._worker = ThreadPoolExecutor(max_workers=3, thread_name_prefix="research")
        self._jobs = {}
        try:
            self.store = await self._run(engine.ResearchStore, core.get_data_path(""))
        except BaseException:
            await self.on_shutdown()
            raise

    async def on_shutdown(self):
        for entry in list(getattr(self, "_jobs", {}).values()):
            researcher = entry.get("researcher")
            if researcher:
                researcher.cancel()
            task = entry.get("task")
            if task and not task.done():
                task.cancel()
        worker = getattr(self, "_worker", None)
        self._worker = None
        if worker:
            await asyncio.to_thread(worker.shutdown, cancel_futures=True)

    async def _run(self, operation, *args, **kwargs):
        if not getattr(self, "_worker", None):
            raise engine.ResearchError("Research module is unavailable.")
        return await asyncio.get_running_loop().run_in_executor(
            self._worker, partial(operation, *args, **kwargs)
        )

    async def _result(self, operation, *args, **kwargs):
        try:
            return self.result(await self._run(operation, *args, **kwargs))
        except engine.ResearchError as error:
            return self.result(str(error), success=False)

    async def on_system_prompt(self):
        return (
            "research: background multi-source web research & URL/PDF/YouTube reader. "
            "Use research_deep for thorough multi-source reports, research_fetch to read a URL/PDF/video, "
            "research_status/research_read/research_list for saved reports."
        )

    def _resolve_llm_target(self):
        api = self.manager.API
        target_model = core.config.get("model", "name")
        api_url = core.config.get("api", "url") or ""
        api_key = core.config.get("api", "key") or ""
        ssl_ctx = api._ssl_ctx
        # the original OpenLumara has one endpoint for all models
        if target_model and hasattr(api, "find_provider_for_model"):
            provider, _ = api.find_provider_for_model(target_model)
            if provider:
                api_url = provider.get("url") or api_url
                api_key = provider.get("key") or ""
        if not api_url or not target_model:
            raise engine.ResearchError("No active LLM endpoint or model is configured.")
        return api_url.rstrip("/"), api_key, target_model, ssl_ctx

    async def _llm_complete(self, messages, temperature=0.3, max_tokens=2048, timeout=90, fast=True):
        api_url, api_key, model_name, ssl_ctx = self._resolve_llm_target()
        headers = {"Content-Type": "application/json", "X-OpenLumara": "true"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": False,
            "temperature": temperature,
            "max_completion_tokens": max_tokens,
        }
        # Disable chain-of-thought on intermediate loop steps for local GPU speed
        if fast:
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        client_timeout = aiohttp.ClientTimeout(total=timeout, connect=15)
        url = f"{api_url}/chat/completions"
        async with aiohttp.ClientSession(timeout=client_timeout) as session:
            kwargs = {"json": payload, "headers": headers}
            if ssl_ctx is not None:
                kwargs["ssl"] = ssl_ctx
            async with session.post(url, **kwargs) as resp:
                if resp.status == 400 and "chat_template_kwargs" in payload:
                    payload.pop("chat_template_kwargs", None)
                    async with session.post(url, json=payload, headers=headers, **({"ssl": ssl_ctx} if ssl_ctx else {})) as retry:
                        if retry.status != 200:
                            detail = (await retry.text())[:240].strip()
                            raise engine.ResearchError(f"LLM request failed (HTTP {retry.status}): {detail}")
                        data = await retry.json()
                elif resp.status != 200:
                    detail = (await resp.text())[:240].strip()
                    raise engine.ResearchError(f"LLM request failed (HTTP {resp.status}): {detail}")
                else:
                    data = await resp.json()

        choices = data.get("choices") or []
        if not choices:
            return ""
        msg = choices[0].get("message") or {}
        return str(msg.get("content") or "")

    async def _search_web(self, query):
        searxng_url = self.config.get("searxng_url", "")
        return await self._run(engine.search_web_urls, query, 6, searxng_url)

    def _job_snapshot(self, job_id):
        entry = self._jobs.get(job_id)
        if entry:
            snapshot = {
                "job_id": job_id,
                "topic": entry["topic"],
                "depth": entry["depth"],
                "status": entry["status"],
                "progress": entry["progress"],
                "report_id": entry.get("report_id", ""),
                "report": entry.get("report_meta"),
                "error": entry.get("error", ""),
                "elapsed_sec": round(time.time() - entry["started_at"], 1),
            }
            return snapshot
        persisted = self.store.get_job_state(job_id)
        if not persisted:
            return None
        report_meta = None
        if persisted.get("report_id"):
            try:
                full = self.store.get(persisted["report_id"])
                report_meta = {
                    "id": full["id"],
                    "title": full["title"],
                    "summary": full["summary"],
                    "citation_count": len(full["citations"]),
                    "stats": full.get("stats", {}),
                    "link": full["link"],
                }
            except engine.ResearchError:
                pass
        return {
            "job_id": job_id,
            "topic": persisted["topic"],
            "status": persisted["status"],
            "progress": {},
            "report_id": persisted.get("report_id", ""),
            "report": report_meta,
            "error": persisted.get("error", ""),
        }

    @core.module.tool
    async def deep(self, topic: str, depth: str = "standard", category: str = "", continue_report_id: str = ""):
        """Start autonomous multi-round Deep Research (depth: quick|standard|deep; category: optional product|comparison|howto|factcheck)."""
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            return self.result("Provide a research topic.", success=False)
        depth_key = (depth or "standard").strip().lower()
        preset = dict(DEPTH_PRESETS.get(depth_key, DEPTH_PRESETS["standard"]))
        if depth_key == "standard":
            preset["max_rounds"] = int(self.config.get("max_rounds", preset["max_rounds"]) or 4)
            preset["max_time"] = int(self.config.get("max_time_sec", preset["max_time"]) or 240)

        prior_report = ""
        prior_urls = set()
        if continue_report_id:
            try:
                prev = await self._run(self.store.get, continue_report_id)
                prior_report = prev["markdown"]
                prior_urls = {c["url"] for c in prev.get("citations", []) if c.get("url")}
            except engine.ResearchError as error:
                return self.result(str(error), success=False)

        job_id = uuid4().hex[:16]
        entry = {
            "job_id": job_id,
            "topic": clean_topic[:200],
            "depth": depth_key if depth_key in DEPTH_PRESETS else "standard",
            "status": "running",
            "progress": {"phase": "planning", "round": 0, "max_rounds": preset["max_rounds"], "total_sources": 0, "message": "Starting deep research…"},
            "started_at": time.time(),
            "report_id": "",
            "report_meta": None,
            "error": "",
            "researcher": None,
            "task": None,
        }
        self._jobs[job_id] = entry
        await self._run(self.store.save_job_state, job_id, entry["topic"], "running")

        def on_progress(event):
            entry["progress"] = event

        researcher = deep.DeepResearcher(
            llm_caller=self._llm_complete,
            search_caller=self._search_web,
            fetch_caller=engine.fetch_source,
            max_rounds=preset["max_rounds"],
            min_rounds=preset["min_rounds"],
            max_time=preset["max_time"],
            max_urls_per_round=preset["max_urls_per_round"],
            extraction_concurrency=int(self.config.get("extraction_concurrency", 2) or 2),
            category=category,
            progress_callback=on_progress,
        )
        entry["researcher"] = researcher

        async def _execute():
            try:
                output = await researcher.research(clean_topic, prior_report=prior_report, prior_urls=prior_urls)
                saved = await self._run(
                    self.store.save,
                    output["title"],
                    output["summary"],
                    output["markdown"],
                    output["citations"],
                    output["stats"],
                    publish=True,
                )
                entry["report_id"] = saved["id"]
                entry["report_meta"] = saved
                entry["status"] = "done"
                await self._run(self.store.save_job_state, job_id, entry["topic"], "done", saved["id"])
            except asyncio.CancelledError:
                entry["status"] = "cancelled"
                entry["error"] = "Cancelled."
                await self._run(self.store.save_job_state, job_id, entry["topic"], "cancelled", "", "Cancelled.")
            except Exception as error:
                entry["status"] = "error"
                entry["error"] = str(error)[:400]
                await self._run(self.store.save_job_state, job_id, entry["topic"], "error", "", str(error))
            self._alert_phone(entry)

        entry["task"] = asyncio.create_task(_execute())
        return self.result({
            "job_id": job_id,
            "topic": entry["topic"],
            "depth": entry["depth"],
            "status": "running",
            "note": "Deep research started in background; live progress card is displayed in chat. Finished report is saved to Documents.",
        })

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:20 +08:00 harness:Claude
    def _alert_phone(self, entry):
        phone_alerts = self.manager.modules.get("phone_alerts")
        if phone_alerts is None or entry["status"] not in ("done", "error"):
            return
        done = entry["status"] == "done"
        phone_alerts.send_alert(
            "jobs",
            "Research report ready" if done else "Research stopped with an error",
            entry["report_meta"]["title"] if done else f"{entry['topic']}: {entry['error']}",
            f"/#research/{entry['report_id']}" if done else "/",
            entry["job_id"],
        )

    @core.module.tool
    async def status(self, job_id: str):
        """Check status, progress, or saved report_id of a deep research job."""
        snap = await self._run(self._job_snapshot, job_id)
        if not snap:
            return self.result("Research job not found.", success=False)
        return self.result(snap)

    @core.module.tool
    async def fetch(self, url: str, max_chars: int = 8000):
        """Fetch clean Markdown from public web page (preserves tables/code/lists), remote PDF, or YouTube transcript."""
        return await self._result(engine.fetch_source, url, max_chars)

    @core.module.tool
    async def save(self, title: str, summary: str, report_markdown: str, citations: str = ""):
        """Save cited Deep Research report and post clickable chat card. citations: JSON [{title, url}] or newline 'Title | URL'."""
        channel = getattr(self, "channel", None)
        publish = getattr(channel, "name", None) == "webui"
        return await self._result(self.store.save, title, summary, report_markdown, citations, None, publish)

    @core.module.tool
    async def list(self, query: str = ""):
        """List saved Deep Research reports."""
        return await self._result(self.store.list, query)

    @core.module.tool
    async def read(self, report_id: str):
        """Read full Markdown and citations of a saved Deep Research report."""
        return await self._result(self.store.get, report_id)

    @webui.route("job", admin_only=True)
    async def _route_job(self, body=None, query=None):
        query = query or {}
        snap = await self._run(self._job_snapshot, query.get("id", ""))
        if not snap:
            return self.result("Research job not found.", success=False)
        return self.result(snap)

    @webui.route("cancel", method="POST", admin_only=True)
    async def _route_cancel(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        job_id = str(body.get("id") or "").strip()
        entry = self._jobs.get(job_id)
        if not entry or entry["status"] != "running":
            return self.result("No active research job with that ID.", success=False)
        if entry.get("researcher"):
            entry["researcher"].cancel()
        if entry.get("task") and not entry["task"].done():
            entry["task"].cancel()
        entry["status"] = "cancelled"
        entry["error"] = "Cancelled by user."
        await self._run(self.store.save_job_state, job_id, entry["topic"], "cancelled", "", "Cancelled by user.")
        return self.result({"job_id": job_id, "status": "cancelled"})

    @webui.route("open", admin_only=True)
    async def _route_open(self, body=None, query=None):
        query = query or {}
        return await self._result(self.store.get, query.get("id"))

    @webui.route("save_doc", method="POST", admin_only=True)
    async def _route_save_doc(self, body=None, query=None):
        body = body if isinstance(body, dict) else {}
        return await self._result(self.store.save_to_documents, body.get("id"))

    @webui.route("download", admin_only=True)
    async def _route_download(self, body=None, query=None):
        query = query or {}
        try:
            name, content = await self._run(self.store.export_markdown, query.get("id"))
        except engine.ResearchError as error:
            return self.result(str(error), success=False)
        return Response(content, media_type="text/markdown; charset=utf-8", headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })
