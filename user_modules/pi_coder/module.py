# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:18 +08:00 harness:Antigravity
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:45 +08:00 harness:Claude
"""Hands coding work to the Pi Coding Agent CLI, from a chat or from the Pi page."""

import asyncio
import base64
import inspect
import io
import os
from importlib import reload
from urllib.parse import quote

from fastapi import Response
from fastapi.responses import FileResponse
from PIL import Image

import channels.webui.api as webui
import channels.webui.utils as webui_utils
import core

from . import extensions, pi_model, pi_run, projects, runner, task_queue, undo

# parts that take code from others go after them
for part in (extensions, projects, task_queue, undo, pi_model, pi_run, runner):
    reload(part)

PiCoderError = extensions.PiCoderError

# the original OpenLumara wraps every answer in JSON: let whole responses, such as files, through as they are
if not hasattr(webui_utils, "wrap_in_json"):
    webui_utils.wrap_in_json = webui_utils.api_result
    webui_utils.api_result = lambda answer=None, success=True: (
        answer if isinstance(answer, Response) else webui_utils.wrap_in_json(answer, success))


def page_route(name: str, method: str = "GET"):
    """An admin-only address for the page. The handler gets what was sent as one dict; a PiCoderError becomes the answer."""
    def register(handler):
        @webui.route(name, method=method, admin_only=True)
        async def answer(self, body=None, query=None):
            try:
                result = handler(self, {**(query or {}), **(body or {})})
                if inspect.isawaitable(result):
                    result = await result
                return result if isinstance(result, Response) else self.result(result)
            except (PiCoderError, OSError) as error:
                return self.result(str(error), success=False)
        return answer
    return register


class TemporaryFileResponse(FileResponse):
    """Deletes its file afterwards, also when the download was cancelled."""

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            os.remove(self.path)


def file_response(path: str, *, inline: bool = False, kind=FileResponse, **options) -> FileResponse:
    return kind(path, content_disposition_type="inline" if inline else "attachment",
                headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
                **{"filename": os.path.basename(path), **options})


def small_jpeg(path: str) -> str:
    """A picture as a data URL, small enough for the chat model to look at."""
    with Image.open(path) as original:
        picture = original.convert("RGBA")
    picture.thumbnail((1280, 1280))
    background = Image.new("RGB", picture.size, "white")
    background.paste(picture, mask=picture)
    output = io.BytesIO()
    background.save(output, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(output.getvalue()).decode()


class PiCoder(core.module.Module):
    """Delegate coding, debugging, refactoring, and project builds to the Pi coding agent."""

    category = "development"
    dependencies = ["pillow"]
    settings = {
        "workspace_root": {
            "default": "",
            "description": "Base sandbox folder for Pi workspaces (blank = data/pi_workspaces).",
        },
        "allowed_paths": {
            "default": "",
            "description": "Optional comma or newline separated host directories Pi is additionally permitted to access.",
        },
        "allow_bash": {
            "default": True,
            "description": "Allow Pi to run shell commands inside workspaces (disable for file-edit-only mode).",
        },
        "enable_vision": {
            "default": True,
            "description": "Advertise image input support in Pi models.json so Pi can inspect screenshots via vision models.",
        },
        "pi_binary": {
            "default": "",
            "description": "Optional path to the 'pi' executable (blank = auto-discover in PATH and ~/.nvm).",
        },
        "provider_override": {
            "default": "",
            "description": "Optional native Pi provider (e.g. anthropic, openai). Blank inherits OpenLumara's active endpoint.",
        },
        "model_override": {
            "default": "",
            "description": "Optional model ID override for Pi. Blank inherits OpenLumara's active model.",
        },
        "thinking_level": {
            "default": "auto",
            "description": "Pi thinking level: auto (follow OpenLumara active model effort/thinking), off, minimal, low, medium, high, xhigh, max.",
        },
        "timeout_seconds": {
            "default": 1800,
            "description": "Maximum seconds per Pi Coder run (0 = no limit, or 60–7200).",
        },
        "max_concurrent_runs": {
            "default": 2,
            "description": "Maximum simultaneous Pi Coder runs (1–6).",
        },
        "extensions": {
            "default": "",
            "type": "long_text",
            "description": "Easier to manage on the Pi page, under Extensions. One per line: git:github.com/owner/repo or npm:package, with # in front to switch one off. Their code runs on this server with Pi's full access. Skipped in read-only and no-shell runs.",
        },
        "enable_webui_extension": {
            "default": True,
            "description": "Show the live Pi Coder drawer, live bar, and run cards in the WebUI.",
        },
    }

    async def on_ready(self):
        if hasattr(self, "runner"):  # called again after the settings were saved
            return
        self.runner = runner.PiCoderRunner(core.get_data_path(""), lambda name: self.config.get(name))
        self.runner.on_finished = self._run_finished
        self.queue = task_queue.TaskQueue(os.path.join(self.runner.state_dir, "queue.json"))
        self._start_lock = asyncio.Lock()
        self._jobs = set()  # the event loop itself only keeps weak references to tasks

    async def on_shutdown(self):
        self.queue.hold_all("The server was restarted.")
        await self.runner.cancel_all()

    async def on_chat_clear(self, chat):
        self.runner.unbind_chat(self._chat_id(chat))

    def _in_background(self, coroutine):
        job = asyncio.create_task(coroutine)
        self._jobs.add(job)
        job.add_done_callback(self._jobs.discard)

    @staticmethod
    def _chat_id(chat) -> str:
        return str(chat.get("id") or "") if chat is not None and not chat.temporary else ""

    @staticmethod
    async def _latest_user_prompt(chat) -> str:
        index = await chat.messages.get_last_message_with_role("user") if chat is not None else None
        if index is None or index < 0:
            return ""
        content = (await chat.messages.get(index)).get("content") or ""
        if isinstance(content, list):
            content = "\n".join(block["text"] for block in content if block.get("type") == "text")
        return content.strip()

    async def on_system_prompt(self, chat=None):
        base = (
            "pi_coder: autonomous coding agent/IDE (plans, edits, git, bash, tests, agent-browser visual verify). "
            "For ANY coding/app/website/game/SVG/Three.js/Canvas/HTML/script/debug/refactor request, call pi_coder_run in ONE call—do NOT plan, split into stages, or touch workspace via shell/read_file/analyst/documents. "
            "ALWAYS omit task (default forwards user's raw prompt verbatim to Pi; NEVER reword or append notes/commentary). Only set task if user explicitly asked you to plan or latest message lacks prior-turn context. "
            "Pi Coder's chat card (Inspect/Files) already exposes workspace files for download; reply directly with Pi's result without re-reading or repackaging files. Same-chat calls auto-continue; pick a fresh short workspace for new projects. "
            f"Pi extensions active: {self._extension_names()} (loaded in every run except read-only/no-shell; `pi list` never shows them). "
            "Only user can add them: Pi page > Extensions (link: #pi/~extensions); `pi install` inside a run is deleted when run ends."
        )
        binding = self.runner.get_chat_binding(self._chat_id(chat))
        if binding:
            base += f"\nBound pi_coder: workspace={binding['workspace']}, session_id={binding['session_id'] or 'new'}."
        return base

    # ---- tools

    def _model(self, name: str = "", effort: str = "") -> pi_model.PiModel:
        """effort: one of the model's own thinking options, or nothing for the one picked in its settings."""
        name = name or self.config.get("model_override") or self._active_model()
        provider = (self.config.get("provider_override") or "").strip()
        if not provider:
            return pi_model.pi_model(self.manager.API, name, effort, bool(self.config.get("enable_vision")))
        return pi_model.PiModel(provider, name, effort if effort in pi_model.THINKING_LEVELS else "off")

    def _active_model(self) -> str:
        return self.manager.API.get_model() or ""

    def _setting_effort(self) -> str:
        level = (self.config.get("thinking_level") or "auto").strip().lower()
        return {"auto": "", "off": "none"}.get(level, level)

    async def _screenshots(self, output: dict) -> list[str]:
        """The run's last two screenshots, for the chat model to check the result itself."""
        # the original OpenLumara would send the model their raw data as text
        if not self.config.get("enable_vision") or not hasattr(core.chat.Chat, "set_ephemeral_tool_images"):
            return []
        encoded = []
        for image in [image for image in output["images"] if image["kind"] == "workspace"][-2:]:
            try:
                path = self.runner.projects.file(image["workspace"], image["path"])
                encoded.append(await asyncio.to_thread(small_jpeg, path))
            except (PiCoderError, OSError, ValueError):
                pass  # the run itself went fine
        return encoded

    @core.module.tool(bypass_timeout=True)
    async def run(
        self,
        workspace: str = "",
        task: str = "",
        session_id: str = "",
        new_session: bool = False,
        read_only: bool = False,
        chat=None,
    ):
        """Autonomous coding agent/IDE. Omit task (default forwards user's raw prompt verbatim to Pi; never reword or append notes/commentary). Only set task if user explicitly asked you to plan or prior-turn context is needed. Auto-continues chat session unless new_session=true."""
        try:
            run = await self.runner.start(
                task or await self._latest_user_prompt(chat), self._model(effort=self._setting_effort()),
                project=workspace, session_id=session_id, new_session=new_session,
                chat_id=self._chat_id(chat), read_only=read_only)
            output = await self.runner.finish(run)
        except (PiCoderError, OSError) as error:
            return self.result(str(error), success=False)
        screenshots = await self._screenshots(output)
        return self.result({**output, "_images": screenshots} if screenshots else output)

    @core.module.tool
    async def sessions(self, chat=None):
        """List current chat's bound Pi session, resumable Pi sessions, active runs, and workspaces."""
        status = self.runner.status(self._chat_id(chat), with_detail=False)

        def only(items, *names):
            return [{name: item[name] for name in names} for item in items]
        return self.result({
            "binding": status["binding"],
            "active": only(status["active"], "run_id", "workspace", "task", "current_tool", "elapsed_sec"),
            "sessions": only(status["sessions"], "session_id", "workspace", "last_task", "files_changed"),
            "workspaces": only(status["workspaces"], "name", "path"),
        })

    @core.module.tool
    async def attach(self, session_id: str = "", workspace: str = "", detach: bool = False, chat=None):
        """Bind existing Pi session or workspace to current chat (so follow-ups continue it), or detach=true for fresh session."""
        return self._bind(self._chat_id(chat), session_id, workspace, detach)

    def _bind(self, chat_id: str, session_id: str, workspace: str, detach: bool):
        if not chat_id:
            return self.result("Open a saved chat first.", success=False)
        try:
            if detach:
                self.runner.unbind_chat(chat_id)
            return self.result({"binding": None if detach else self.runner.bind_chat(chat_id, session_id, workspace)})
        except (PiCoderError, OSError) as error:
            return self.result(str(error), success=False)

    @core.module.tool
    async def read_file(self, workspace: str, path: str, max_chars: int = 12000):
        """Read text file inside allowed Pi workspace."""
        try:
            limit = max(500, min(50_000, max_chars))
            with open(self.runner.projects.file(workspace, path), encoding="utf-8", errors="replace") as handle:
                content = handle.read(limit + 1)
        except (PiCoderError, OSError) as error:
            return self.result(str(error), success=False)
        return self.result({"content": content[:limit], "truncated": len(content) > limit})

    @core.module.tool
    async def cancel(self, run_id: str):
        """Cancel active Pi Coder run by run_id."""
        if not await self.runner.cancel(run_id):
            return self.result("No active Pi Coder run matched that run_id.", success=False)
        return self.result({"run_id": run_id, "status": "cancelled"})

    @core.module.command("pi", help="Show Pi Coder status, bound session, and workspaces", send_to_ai=False)
    async def _cmd_pi(self, args: str = "", chat=None):
        status = self.runner.status(self._chat_id(chat), with_detail=False)
        binding = status["binding"] or {"workspace": "none (fresh)", "session_id": ""}
        listed = ", ".join(f"{row['source']} ({'invalid' if not row['valid'] else 'on' if row['enabled'] else 'off'})"
                           for row in self.runner.extensions.describe(self.config.get("extensions") or ""))
        return "\n".join([
            f"Pi binary: {status['pi_binary'] or status['pi_error']}",
            f"agent-browser: {runner.find_program('agent-browser') or 'not installed'}",
            f"Extensions: {listed or 'none'}",
            f"Chat Pi session: {binding['workspace']} {binding['session_id'][:12]}",
            f"Active runs: {len(status['active'])} | Sessions: {len(status['sessions'])}",
            *(f"  - {project['name']} ({project['scope']}): {project['path']}" for project in status["workspaces"][:10]),
        ])

    # ---- extensions

    def _extension_names(self) -> str:
        try:
            folders = extensions.active_folders(self.config.get("extensions") or "")
        except PiCoderError:
            return "none (invalid entry in settings)"
        return ", ".join(os.path.basename(folder) for folder in folders.values()) or "none"

    def _extensions_state(self) -> dict:
        raw = self.config.get("extensions") or ""
        store = self.runner.extensions
        return {"items": store.describe(raw), "raw": raw, "job": store.job, "error": store.job_error,
                "shell_allowed": bool(self.config.get("allow_bash"))}

    @page_route("extensions")
    def _route_extensions(self, sent):
        return self._extensions_state()

    @page_route("extension_search")
    async def _route_extension_search(self, sent):
        return await extensions.search_packages(sent["q"].strip()[:100])

    @page_route("extension_settings")
    def _route_extension_settings(self, sent):
        return self.runner.extensions.read_settings(self.config.get("extensions") or "", sent["source"])

    @page_route("extension_change", "POST")
    def _route_extension_change(self, sent):
        """Installs, updates and removals go on in the background; the screen polls `extensions` for the outcome."""
        action, source = sent["action"], sent["source"]
        raw = self.config.get("extensions") or ""
        store = self.runner.extensions
        if action == "install":
            source = extensions.normalize_source(source)
        elif source not in extensions.read_entries(raw):
            raise PiCoderError("That extension is no longer in the list.")
        if store.job:
            raise PiCoderError("Another extension change is still running. Wait for it to finish.")
        if action in ("on", "off"):
            self.config.set("extensions", extensions.write_entry(raw, source, action == "on"))
        elif action == "settings":
            store.write_settings(raw, source, sent["content"])
        elif action in ("install", "update", "remove"):
            if self.runner.active_count():
                raise PiCoderError("Pi is working right now. Try again when it has finished.")
            pi = self.runner.find_pi()
            store.job, store.job_error = {"action": action, "source": source}, ""
            self._in_background(self._change_extension(action, source, pi))
        else:
            raise PiCoderError("Unknown extension action.")
        return self._extensions_state()

    async def _change_extension(self, action: str, source: str, pi: str):
        store = self.runner.extensions
        try:
            if action == "install":
                await store.install(self.config.get("extensions") or "", source, pi)
            elif action == "update":
                await store.update(source, pi)
            else:
                await store.remove(source, pi)
            if action != "update":
                keep = True if action == "install" else None
                self.config.set("extensions", extensions.write_entry(self.config.get("extensions") or "", source, keep))
        except PiCoderError as error:
            store.job_error = str(error)
        except Exception as error:
            store.job_error = f"Could not {action} the extension: {core.detail_error(error)}"
        finally:
            store.job = None

    # ---- runs from the page

    @page_route("status")
    def _route_status(self, sent):
        status = self.runner.status(sent.get("chat_id", ""), with_detail=sent.get("detail") != "0")
        return {**status, "queue": self.queue.projects}

    @page_route("run")
    def _route_run(self, sent):
        return self.runner.get_run(sent["id"])

    @page_route("models")
    async def _route_models(self, sent):
        """Models a run from the page can use, each with its thinking menu; "current" is what auto follows."""
        models = await self._chat_models()
        options = {name: pi_model.provider_and_options(self.manager.API, name)[1] for name in models}
        return {
            "models": models,
            "thinking": {name: {"current": str(options[name].get("thinking_effort") or "default"),
                                "options": pi_model.thinking_options(options[name])} for name in models},
            "active": self._active_model(),
            "model_override": self.config.get("model_override") or "",
            "provider_override": self.config.get("provider_override") or "",
            "allow_bash": bool(self.config.get("allow_bash")),
        }

    async def _chat_models(self) -> list[str]:
        """The models the chat offers."""
        if not hasattr(self.manager.API, "model_choices"):  # the original OpenLumara
            return await self.manager.API.list_models()
        choices = await self.manager.API.model_choices()
        return list(dict.fromkeys(choice["id"] for choice in choices if choice.get("enabled") and not choice.get("is_image")))

    @page_route("start", "POST")
    async def _route_start(self, sent):
        """Starts Pi without a chat. While Pi is busy, the task waits in line."""
        if not sent["task"].strip():
            raise PiCoderError("Tell Pi what to do first.")
        project = self.runner.projects.resolve(sent["workspace"], create=True)[1]
        async with self._start_lock:
            busy = self.runner.is_working_in(project) or self.runner.active_count() >= self.runner.max_runs()
            if busy or project in self.queue.ready():
                self.queue.add(project, {name: sent.get(name) for name in (
                    "workspace", "task", "session_id", "read_only", "thinking", "model", "allow_bash")})
                return {"queued": True}
            return {"run_id": await self._start_direct(project, sent)}

    async def _start_direct(self, project: str, task: dict) -> str:
        model, effort = task.get("model") or "", task.get("thinking") or ""
        effort = "" if effort == "auto" else effort
        if self.config.get("provider_override"):
            model = effort = ""
        if model and model not in await self._chat_models():
            raise PiCoderError(f"Model '{model}' is not an enabled OpenLumara model.")
        session_id = task.get("session_id") or ""
        if session_id == "latest":
            session_id = next((session["session_id"] for session in self.runner.list_sessions()
                               if session["workspace_path"] == project), "")
        run = await self.runner.start(
            task["task"], self._model(model, effort), project=project, session_id=session_id, new_session=not session_id,
            read_only=bool(task.get("read_only")), allow_shell=task.get("allow_bash") is not False)
        self._in_background(self._follow_direct(run))
        return run.run_id

    async def _follow_direct(self, run):
        try:
            await self.runner.finish(run)
        except PiCoderError:
            pass  # the page shows it with the run
        self._alert_phone(run)

    def _alert_phone(self, run):
        phone_alerts = self.manager.modules.get("phone_alerts")
        if phone_alerts is None or run.status == "cancelled":
            return
        done = run.status == "done"
        if done and run.workspace_path in self.queue.ready():
            return  # the next task starts now: one alert, when all are done
        phone_alerts.send_alert(
            "jobs",
            f"Pi finished: {run.workspace}" if done else f"Pi stopped with an error: {run.workspace}",
            run.error or run.assistant_text or run.task,
            f"/#pi/{quote(run.workspace, safe='')}",
            run.run_id,
        )

    def _run_finished(self, run):
        if run.status != "done":
            self.queue.hold(run.workspace_path, "You stopped Pi." if run.status == "cancelled" else "The last task failed.")
        self._in_background(self._start_waiting())

    async def _start_waiting(self):
        """The next task of every project Pi isn't working in, as far as the limit of runs at once allows."""
        async with self._start_lock:
            for project in self.queue.ready():
                if self.runner.is_working_in(project):
                    continue
                if self.runner.active_count() >= self.runner.max_runs():
                    return
                task = self.queue.projects[project]["tasks"][0]
                try:
                    await self._start_direct(project, task)
                    self.queue.remove(project, task["id"])
                except (PiCoderError, OSError) as error:
                    self.queue.hold(project, str(error))

    @page_route("queue", "POST")
    async def _route_queue(self, sent):
        if sent.get("remove"):
            if not self.queue.remove(sent["project"], sent["remove"]):
                raise PiCoderError("That task has already started.")
        else:
            self.queue.hold(sent["project"], "")
            await self._start_waiting()
        return self.queue.projects

    @page_route("cancel", "POST")
    async def _route_cancel(self, sent):
        """One run, or every run of a chat."""
        if not sent.get("id"):
            return {"cancelled_ids": await self.runner.cancel_chat(sent["chat_id"])}
        chat_id = self.runner.get_run(sent["id"])["chat_id"]
        if not await self.runner.cancel(sent["id"]):
            raise PiCoderError("Run is no longer active.")
        if chat_id:
            chat = await self.manager.channels["webui"].chats.get(chat_id)
            if hasattr(chat, "cancel_active_turn"):  # not in the original OpenLumara
                await chat.cancel_active_turn()
        return {"cancelled_ids": [sent["id"]]}

    @page_route("undo", "POST")
    async def _route_undo(self, sent):
        return await self.runner.undo_run(sent["id"], redo=bool(sent.get("redo")), preview=bool(sent.get("preview")))

    @page_route("delete_run", "POST")
    def _route_delete_run(self, sent):
        if sent.get("clear_all"):
            return {"deleted_count": self.runner.clear_runs()}
        self.runner.delete_run(sent["id"])
        return {"deleted_count": 1}

    @page_route("delete_session", "POST")
    def _route_delete_session(self, sent):
        if sent.get("clear_all"):
            return {"deleted_count": self.runner.clear_sessions()}
        if not self.runner.delete_sessions([sent["session_id"]]):
            raise PiCoderError("This session is in use right now, or already gone.")
        return {"deleted_count": 1}

    @webui.route("bind", method="POST", admin_only=True)
    async def _route_bind(self, body=None, query=None):
        return self._bind(body.get("chat_id") or "", body.get("session_id") or "", body.get("workspace") or "", bool(body.get("detach")))

    # ---- projects and their files

    @page_route("create_workspace", "POST")
    def _route_create_workspace(self, sent):
        return self.runner.projects.create(sent["name"])

    @page_route("delete_workspace", "POST")
    def _route_delete_workspace(self, sent):
        self.queue.forget(self.runner.delete_project(sent["workspace"]))
        return {"deleted": True}

    @page_route("files")
    async def _route_files(self, sent):
        return await asyncio.to_thread(self.runner.projects.files, sent["workspace"])

    @page_route("file")
    def _route_file(self, sent):
        path = self.runner.projects.file(sent["workspace"], sent["path"])
        shown = {"workspace": sent["workspace"], "path": sent["path"], "size": os.path.getsize(path), "modified": os.path.getmtime(path)}
        if os.path.splitext(path.lower())[1] in projects.IMAGE_TYPES:
            return {**shown, "is_image": True}
        with open(path, "rb") as handle:
            content = handle.read(65536)
        return {**shown, "is_image": False, "content": content.decode(errors="replace"), "truncated": shown["size"] > len(content)}

    @page_route("image")
    def _route_image(self, sent):
        path = self.runner.capture_file(sent["capture"]) if sent.get("capture") else \
            self.runner.projects.file(sent["workspace"], sent["path"])
        media_type = projects.IMAGE_TYPES.get(os.path.splitext(path.lower())[1])
        if media_type is None:
            raise PiCoderError("This file is not a picture.")
        return file_response(path, inline=True, media_type=media_type)

    @page_route("download")
    def _route_download(self, sent):
        return file_response(self.runner.projects.file(sent["workspace"], sent["path"]))

    @page_route("download_zip")
    async def _route_download_zip(self, sent):
        name, path = await asyncio.to_thread(self.runner.projects.zip, sent["workspace"])
        return file_response(path, filename=f"{name}.zip", kind=TemporaryFileResponse)

    @page_route("delete_files", "POST")
    def _route_delete_files(self, sent):
        return self.runner.projects.delete_entries(sent["workspace"], sent["paths"])

    @page_route("move_file", "POST")
    def _route_move_file(self, sent):
        return self.runner.projects.move_entry(sent["workspace"], sent["path"], sent["new_path"])

    @page_route("create_file", "POST")
    def _route_create_file(self, sent):
        return self.runner.projects.create_entry(sent["workspace"], sent["path"], bool(sent.get("folder")))

    @page_route("upload_file", "POST")
    def _route_upload_file(self, sent):
        return self.runner.projects.upload(sent["workspace"], sent["path"], sent["content"], bool(sent.get("overwrite")))
