# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 14:07 +08:00 harness:Antigravity
"""Deep research in the background with cited reports."""

import asyncio
import inspect
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from importlib import reload
from urllib.parse import quote
from uuid import uuid4

from fastapi import Response

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import cite, deep, llm, reader, reports

for part in (reports, reader, llm, cite, deep):
    reload(part)
ResearchError = reports.ResearchError

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 12:40 +08:00 harness:Claude
# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
def page_route(name, method="GET"):
    """An admin-only address for the page. The handler gets what was sent as one dict; a ResearchError becomes the answer."""
    def register(handler):
        @webui.route(name, method=method, admin_only=True)
        async def answer(self, body=None, query=None):
            try:
                result = handler(self, {**(query or {}), **(body or {})})
                if inspect.isawaitable(result):
                    result = await result
                return result if isinstance(result, Response) else self.result(result)
            except ResearchError as error:
                return self.result(str(error), success=False)
        return answer
    return register


PLAN_EDITING_SECONDS = 900  # a plan left open for editing starts as it was after this


class Research(core.module.Module):
    """Researches a topic in the background into a report with checked sources, and shows the web pages behind each answer"""

    category = "web"
    dependencies = ["beautifulsoup4", "lxml", "ddgs", "PyMuPDF", "youtube-transcript-api"]
    settings = {
        "max_rounds": {"default": 4, "description": "The most rounds of searching and reading in a standard research. It stops earlier when nothing is missing"},
        "time_limit_minutes": {"default": 20, "description": "After this many minutes it stops reading and writes the report from what it has, which takes a few minutes more. A quick research gets half of this, a deep one twice as much"},
        "plan_review_seconds": {"default": 20, "description": "How long the chat shows the plan of a research before it starts by itself, so you can change it. 0 starts at once"},
        "extraction_concurrency": {"default": 2, "description": "How many pages the model reads at the same time. Use 1 or 2 with a single graphics card"},
        "searxng_url": {"default": "", "description": "Address of your own SearXNG search server. Leave empty to use free search engines"},
    }

    async def on_ready(self):
        self._jobs = {}
        self._worker = ThreadPoolExecutor(max_workers=3, thread_name_prefix="research")
        self.store = await self._run(reports.ResearchStore, core.get_data_path("research"), self._documents)

    async def on_shutdown(self):
        for entry in self._jobs.values():
            entry["task"].cancel()
        await asyncio.to_thread(self._worker.shutdown, cancel_futures=True)

    def _documents(self):
        library = getattr(self.manager.modules.get("documents"), "library", None)
        if not library:
            raise ResearchError("Turn on the Documents module first.")
        return library

    async def _run(self, operation, *args):
        return await asyncio.get_running_loop().run_in_executor(self._worker, partial(operation, *args))

    async def _result(self, operation, *args):
        try:
            return self.result(await self._run(operation, *args))
        except ResearchError as error:
            return self.result(str(error), success=False)

    async def on_system_prompt(self):
        return (
            "research: background multi-source research. "
            "Use research_deep for thorough multi-source reports, "
            "research_status/research_read/research_list for saved reports."
        )

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:10 +08:00 harness:Claude
    def _current_model(self):
        """the selected model with its settings; a run keeps it, even when another one is selected meanwhile"""
        api = self.manager.API
        name = core.config.get("model", "name")
        # the original OpenLumara has one endpoint for all models
        provider, entry = api.find_provider_for_model(name) if name and hasattr(api, "find_provider_for_model") else (None, None)
        url = (provider or {}).get("url") or core.config.get("api", "url")
        if not url or not name:
            raise ResearchError("No active LLM endpoint or model is configured.")
        if entry:
            effort, extra_fields = entry.get("thinking_effort"), entry.get("custom_fields")
        else:
            effort = core.config.get("model", "reasoning_effort", default="")
            extra_fields = core.config.get("api", "custom_fields", default={})
        effort = str(effort or "default").strip()
        context = api.get_max_context(name) if hasattr(api, "get_max_context") else core.config.get("api", "max_context", default=0)
        answer_limit = str((entry or {}).get("max_output_tokens") or "")
        return llm.Model(
            name=name, url=url.rstrip("/"), ssl=api._ssl_ctx,
            key=(provider.get("key") if provider else core.config.get("api", "key")) or "",
            context=max(8192, int(context or 0) or 32768),
            thinks=bool(core.config.get("model", "enable_thinking", default=True)) and not (entry and effort.lower() == "none"),
            effort=None if effort.lower() in ("default", "none") else int(effort) if effort.isdecimal() else effort,
            answer_limit=int(answer_limit) if answer_limit.isdecimal() else 0,
            extra_fields=extra_fields if isinstance(extra_fields, dict) else {})

    def _job_snapshot(self, job_id):
        entry = self._jobs.get(job_id)
        if not entry:
            job = self.store.get_job_state(job_id)
            if not job:
                raise ResearchError("Research job not found.")
            report = reports.report_card(self.store.get(job["report_id"])) if job["report_id"] else None
            return {**{key: job[key] for key in ("job_id", "topic", "status", "report_id", "error")}, "report": report}
        snapshot = {key: entry[key] for key in ("job_id", "topic", "depth", "status", "progress", "report_id", "report", "error")}
        snapshot["elapsed_sec"] = round(time.time() - entry["started_at"], 1)
        if plan := entry.get("plan"):
            snapshot["plan"] = {"parts": plan["parts"], "held": plan["held"],
                                "seconds_left": max(0, round(plan["starts_at"] - time.time()))}
        return snapshot

    @core.module.tool
    async def deep(self, topic: str, depth: str = "standard", category: str = "", continue_report_id: str = ""):
        """Start multi-round Deep Research in background (depth: quick|standard|deep; category sets report layout, leave empty for most topics: product (what to buy)|comparison (of options)|howto (instructions to follow, not how something works or happened)|factcheck (is claim true); continue_report_id: extend saved report)."""
        clean_topic = str(topic or "").strip()
        if not clean_topic:
            return self.result("Provide a research topic.", success=False)
        depth_name = str(depth or "").strip().lower()
        depth_name = depth_name if depth_name in deep.DEPTHS else "standard"
        plan = deep.DEPTHS[depth_name]
        if depth_name == "standard":
            plan = plan._replace(rounds=max(1, min(10, int(self.config.get("max_rounds") or plan.rounds))))
        minutes = max(1, min(240, float(self.config.get("time_limit_minutes") or 20))) * plan.time_share
        try:
            model = self._current_model()
            earlier = await self._run(self.store.get, continue_report_id) if continue_report_id else None
        except ResearchError as error:
            return self.result(str(error), success=False)

        job_id = uuid4().hex[:16]
        entry = {
            "job_id": job_id,
            "topic": deep.cut(clean_topic, 200),
            "depth": depth_name,
            "status": "running",
            "progress": {},
            "started_at": time.time(),
            "report_id": "",
            "report": None,
            "error": "",
        }
        researcher = deep.DeepResearcher(
            model, partial(reader.search_web, searxng_url=self.config.get("searxng_url") or ""), reader.read_page,
            clean_topic, plan, minutes, category=str(category or "").strip().lower(), earlier=earlier,
            reading_at_once=int(self.config.get("extraction_concurrency") or 2),
            on_progress=lambda progress: entry.update(progress=progress),
            review_plan=partial(self._review_plan, entry) if self._in_webui else None)
        await self._run(self.store.save_job_state, job_id, entry["topic"], "running")
        entry["task"] = asyncio.create_task(self._research(entry, researcher))
        self._jobs[job_id] = entry
        return self.result({
            "job_id": job_id,
            "topic": entry["topic"],
            "depth": depth_name,
            "status": "running",
            "note": "Runs in background, often 5-30 minutes. Card in chat shows progress, so don't wait or keep checking. Finished report is saved to Documents.",
        })

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 13:30 +08:00 harness:Claude
    @property
    def _in_webui(self):
        return bool(self.channel) and self.channel.name == "webui"

    async def _review_plan(self, entry, parts):
        """Show the plan on the chat card for a while. The research starts by itself when nobody answers."""
        seconds = max(0, min(600, int(self.config.get("plan_review_seconds", 20) or 0)))
        if not seconds:
            return parts
        answer = asyncio.get_running_loop().create_future()
        plan = entry["plan"] = {"parts": parts, "answer": answer, "starts_at": time.time() + seconds, "held": False}
        try:
            while not answer.done() and (left := plan["starts_at"] - time.time()) > 0:
                await asyncio.wait({answer}, timeout=min(1, left))
            return answer.result() if answer.done() else parts
        finally:
            del entry["plan"]

    @page_route("plan", method="POST")
    def _plan(self, sent):
        """{id, hold: true} while the user edits the plan, {id, parts} to start with it"""
        plan = self._jobs.get(sent.get("id"), {}).get("plan")
        if not plan or plan["answer"].done():
            raise ResearchError("This research has already started.")
        if sent.get("hold"):
            plan.update(held=True, starts_at=time.time() + PLAN_EDITING_SECONDS)
            return {"held": True}
        parts = deep.plan_parts(sent.get("parts"))
        if not parts:
            raise ResearchError("Write at least one question.")
        plan["answer"].set_result(parts)
        return {"started": True}

    async def _research(self, entry, researcher):
        try:
            output = await researcher.research()
            entry["report"] = await self._run(
                self.store.save, output["title"], output["summary"], output["markdown"], output["citations"], output["stats"])
            entry["report_id"] = entry["report"]["id"]
            entry["status"] = "done"
        except Exception as error:
            if not isinstance(error, ResearchError):
                core.log("research", f"run failed: {core.detail_error(error)}")
            entry["status"] = "error"
            entry["error"] = str(error)[:400]
        await self._run(self.store.save_job_state, entry["job_id"], entry["topic"], entry["status"], entry["report_id"], entry["error"])
        self._alert_phone(entry)

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 21:20 +08:00 harness:Claude
    def _alert_phone(self, entry):
        phone_alerts = self.manager.modules.get("phone_alerts")
        if phone_alerts is None:
            return
        done = entry["status"] == "done"
        phone_alerts.send_alert(
            "jobs",
            "Research report ready" if done else "Research stopped with an error",
            entry["report"]["title"] if done else f"{entry['topic']}: {entry['error']}",
            f"/#research/{entry['report_id']}" if done else "/",
            entry["job_id"],
        )

    @core.module.tool
    async def status(self, job_id: str):
        """Check status, progress, or saved report_id of a deep research job."""
        return await self._result(self._job_snapshot, job_id)

    @core.module.tool
    async def save(self, title: str, summary: str, report_markdown: str, citations: str = ""):
        """Save cited Deep Research report and post clickable chat card. citations: JSON [{title, url}] or newline 'Title | URL'."""
        return await self._result(self.store.save, title, summary, report_markdown, citations)

    @core.module.tool
    async def list(self, query: str = ""):
        """List saved Deep Research reports."""
        return await self._result(self.store.list, query)

    @core.module.tool
    async def read(self, report_id: str):
        """Read full Markdown and citations of a saved Deep Research report."""
        return await self._result(self.store.get, report_id)

    @page_route("job")
    def _job(self, sent):
        return self._run(self._job_snapshot, sent.get("id"))

    @page_route("cancel", method="POST")
    async def _cancel(self, sent):
        entry = self._jobs.get(sent.get("id"))
        if not entry or entry["status"] != "running":
            raise ResearchError("This research is not running anymore.")
        entry["task"].cancel()
        entry.update(status="cancelled", error="Cancelled by user.")
        await self._run(self.store.save_job_state, entry["job_id"], entry["topic"], "cancelled", "", entry["error"])
        return True

    @page_route("open")
    def _open(self, sent):
        return self._run(self.store.get, sent.get("id"))

    @page_route("save_doc", method="POST")
    def _save_doc(self, sent):
        return self._run(self.store.save_to_documents, sent.get("id"))

    @page_route("download")
    async def _download(self, sent):
        name, content = await self._run(self.store.export_markdown, sent.get("id"))
        return Response(content, media_type="text/markdown; charset=utf-8", headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": "attachment; filename*=utf-8''" + quote(name, safe=""),
        })
