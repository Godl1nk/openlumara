# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:15 +08:00 harness:Antigravity
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 18:45 +08:00 harness:Claude
"""Starts, follows and stops Pi, and keeps its runs, its sessions and the chats they belong to."""

import asyncio
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import time
import uuid

from .extensions import ExtensionStore, PiCoderError
from .pi_model import PiModel
from .pi_run import PiRun, summary_of
from .projects import IMAGE_TYPES, Projects, is_within
from .undo import UndoStore

_SESSION_RE = re.compile(r"[A-Za-z0-9_-]{4,80}")
_CAPTURE_RE = re.compile(r"[a-f0-9]{10}_\d+\.\w+")
_MAX_RUNS = 50
_MAX_SESSIONS = 60
_PROJECT_CONTEXT_EXTENSION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "project_context.ts")
_WORK_ALONE_NOTE = (
    "Work autonomously end-to-end: plan, implement, verify/test, and fix issues in this single run "
    "before replying with a concise summary of what you built and verified."
)
_BROWSER_NOTE = (
    "Headless browser automation is available via the 'agent-browser' CLI in bash "
    "(open <url>, snapshot -i, click @e1, screenshot <file.png>, console, errors, close; "
    "run 'agent-browser skills get core' for full usage). Save screenshots inside the workspace "
    "so they render inline for the user, always run 'agent-browser close' when done, and stop any "
    "background server by its saved PID (kill $PID) rather than 'pkill -f'."
)


def find_program(name: str) -> str:
    """The path of a program on PATH or in the usual places npm installs to; "" when there is none."""
    home = os.path.expanduser("~")
    node_versions = sorted(glob.glob(os.path.join(home, ".nvm", "versions", "node", "*", "bin")),
                           key=lambda path: [int(number) for number in re.findall(r"\d+", path)], reverse=True)
    folders = [*node_versions, os.path.join(home, ".local", "bin"), os.path.join(home, ".npm-global", "bin"),
               "/usr/local/bin", "/usr/bin"]
    return shutil.which(name) or shutil.which(name, path=os.pathsep.join(folders)) or ""


async def stop_process(process):
    """Ends a program and everything it started, by force if it doesn't stop when asked."""
    for force in (False, True):
        if process.returncode is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
            else:
                process.terminate()
            await asyncio.wait_for(process.wait(), 1.5)
        except (OSError, TimeoutError, asyncio.CancelledError):
            pass


async def _lines(stream):
    """Lines of any length: one with a screenshot in it is megabytes long."""
    parts = []
    while chunk := await stream.read(65536):
        *ended, rest = chunk.split(b"\n")
        for line in ended:
            yield b"".join([*parts, line])
            parts = []
        parts.append(rest)
    yield b"".join(parts)


async def _git_changes(folder: str) -> str:
    if not os.path.isdir(os.path.join(folder, ".git")) or not shutil.which("git"):
        return ""
    outputs = []
    for command in (("status", "--short"), ("diff", "--stat")):
        process = await asyncio.create_subprocess_exec(
            "git", *command, cwd=folder, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        try:
            output, _ = await asyncio.wait_for(process.communicate(), 5)
        except TimeoutError:
            process.kill()
            return ""
        outputs.append(output.decode(errors="replace").strip())
    return "\n\n".join(filter(None, outputs))[:4000]


def _read_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def _write_json(path: str, data):
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False)
    os.replace(path + ".tmp", path)


class PiCoderRunner:
    def __init__(self, data_dir: str, setting):
        self._setting = setting
        self.state_dir = os.path.join(os.path.abspath(data_dir), "pi_coder")
        self.agent_dir = os.path.join(self.state_dir, "agent")
        self.sessions_dir = os.path.join(self.state_dir, "sessions")
        self.captures_dir = os.path.join(self.state_dir, "captures")
        # left over from runs that were cut off
        for folder in glob.glob(os.path.join(glob.escape(self.agent_dir), "run_*")):
            shutil.rmtree(folder, ignore_errors=True)
        for folder in (self.agent_dir, self.sessions_dir, self.captures_dir):
            os.makedirs(folder, exist_ok=True)

        self.projects = Projects(os.path.join(os.path.abspath(data_dir), "pi_workspaces"), setting)
        self.extensions = ExtensionStore(
            os.path.join(self.state_dir, "extensions"), os.path.join(self.state_dir, "extension_settings"), stop_process)
        self.undo = UndoStore(os.path.join(self.state_dir, "undo"))
        self.on_finished = None  # called with every run that ends
        self._runs: dict[str, PiRun] = {}  # the ones going on now
        self._history: list[dict] = _read_json(self._path("runs"), [])  # newest first
        self._sessions: dict[str, dict] = _read_json(self._path("sessions"), {})
        self._bindings: dict[str, dict] = _read_json(self._path("chat_bindings"), {})  # chat id -> its session and project

    def _path(self, name: str) -> str:
        return os.path.join(self.state_dir, f"{name}.json")

    # ---- runs

    def _save_history(self, except_workspace: str = ""):
        self._history = self._history[:_MAX_RUNS]
        _write_json(self._path("runs"), self._history)
        kept = {*self._runs, *(entry["run_id"] for entry in self._history)}
        self.undo.keep_only(kept, except_workspace)
        for name in os.listdir(self.captures_dir):
            if name.split("_")[0] not in kept:
                os.remove(os.path.join(self.captures_dir, name))

    def get_run(self, run_id: str) -> dict:
        if run_id in self._runs:
            return self._runs[run_id].detail()
        entry = self._entry(run_id)
        return {**entry, "undo": self._undo_state(entry)}

    def _entry(self, run_id: str) -> dict:
        entry = next((entry for entry in self._history if entry["run_id"] == run_id), None)
        if entry is None:
            raise PiCoderError("Pi Coder run not found.")
        return entry

    def delete_run(self, run_id: str):
        if run_id in self._runs:
            raise PiCoderError("Cannot delete an active run. Stop it first.")
        self._history.remove(self._entry(run_id))
        self._save_history()

    def clear_runs(self) -> int:
        count = len(self._history)
        self._history = []
        self._save_history()
        return count

    def active_count(self) -> int:
        return len(self._runs)

    def is_working_in(self, project_path: str) -> bool:
        return any(run.workspace_path == project_path for run in self._runs.values())

    def _undo_state(self, entry: dict) -> str:
        """undo or redo: what can be done now; undone: went back together with an earlier run"""
        run_id = entry["run_id"]
        if entry.get("undone"):
            return "redo" if entry["undone"] == run_id and f"{run_id}.redo" in self.undo.saved else "undone"
        return "undo" if run_id in self.undo.saved else ""

    async def undo_run(self, run_id: str, redo: bool = False, preview: bool = False) -> dict:
        """Puts the project's files back to how they were before the run, so later runs are undone with it."""
        entry = self._entry(run_id)
        if self._undo_state(entry) != ("redo" if redo else "undo"):
            raise PiCoderError("This run can't be undone any more." if not redo else "This undo can't be taken back any more.")
        project = entry["workspace_path"]
        if self.is_working_in(project):
            raise PiCoderError("Pi is working in this project right now. Stop it or wait until it has finished.")
        together = [item for item in self._history if item["workspace_path"] == project and (
            item.get("undone") == run_id if redo else item["started_at"] >= entry["started_at"] and not item.get("undone"))]
        if preview:
            return {**await asyncio.to_thread(self.undo.preview, run_id, redo), "runs": len(together)}
        await asyncio.to_thread(self.undo.go_back, run_id, redo)
        for item in together:
            item["undone"] = "" if redo else run_id
        self._save_history()
        return {"run_id": run_id}

    def capture_file(self, name: str) -> str:
        path = os.path.join(self.captures_dir, name)
        if not _CAPTURE_RE.fullmatch(name) or os.path.splitext(name)[1] not in IMAGE_TYPES or not os.path.isfile(path):
            raise PiCoderError("Captured image not found.")
        return path

    # ---- sessions

    def _session_dir(self, project_path: str) -> str:
        return os.path.join(self.sessions_dir, hashlib.sha256(project_path.encode()).hexdigest()[:16])

    def list_sessions(self) -> list[dict]:
        return sorted(self._sessions.values(), key=lambda session: session["updated_at"], reverse=True)

    def _remember_session(self, run: PiRun):
        if not run.session_id:
            return
        before = self._sessions.get(run.session_id, {})
        ended = run.status != "running"
        self._sessions[run.session_id] = {
            "session_id": run.session_id,
            "workspace": run.workspace,
            "workspace_path": run.workspace_path,
            "last_task": run.task[:220],
            "runs": before.get("runs", 0) + ended,
            "turns": before.get("turns", 0) + run.turns * ended,
            "files_changed": list(dict.fromkeys([*before.get("files_changed", []), *run.files_changed]))[-40:],
            "updated_at": time.time(),
        }
        self._sessions = {session["session_id"]: session for session in self.list_sessions()[:_MAX_SESSIONS]}
        _write_json(self._path("sessions"), self._sessions)
        if run.chat_id:
            self._bind(run.chat_id, run.session_id, run.workspace, run.workspace_path)

    def delete_sessions(self, session_ids) -> int:
        in_use = {run.session_id for run in self._runs.values()}
        gone = [session_id for session_id in session_ids if session_id in self._sessions and session_id not in in_use]
        for session_id in gone:
            folder = self._session_dir(self._sessions.pop(session_id)["workspace_path"])
            for path in glob.glob(os.path.join(glob.escape(folder), f"*_{session_id}.jsonl")):
                os.remove(path)
        _write_json(self._path("sessions"), self._sessions)
        self._unbind_if(lambda binding: binding["session_id"] in gone)
        return len(gone)

    def clear_sessions(self) -> int:
        return self.delete_sessions(list(self._sessions))

    def delete_project(self, project: str) -> str:
        """Returns the folder that is gone."""
        path = self.projects.resolve(project)[1] if project else ""
        root = self.projects.root()
        if path == root or not is_within(root, path):
            raise PiCoderError("Only projects inside the Pi workspace root can be deleted.")
        if self.is_working_in(path):
            raise PiCoderError("Cannot delete a project while Pi is working in it.")
        shutil.rmtree(path)
        shutil.rmtree(self._session_dir(path), ignore_errors=True)
        self.delete_sessions([key for key, session in self._sessions.items() if session["workspace_path"] == path])
        self._unbind_if(lambda binding: binding["workspace_path"] == path)
        self._save_history(except_workspace=path)
        return path

    # ---- which session a chat goes on with

    def get_chat_binding(self, chat_id: str) -> dict | None:
        return self._bindings.get(chat_id)

    def _bind(self, chat_id: str, session_id: str, workspace: str, workspace_path: str) -> dict:
        self._bindings[chat_id] = {"session_id": session_id, "workspace": workspace, "workspace_path": workspace_path}
        _write_json(self._path("chat_bindings"), self._bindings)
        return self._bindings[chat_id]

    def bind_chat(self, chat_id: str, session_id: str = "", project: str = "") -> dict:
        project = project or self._sessions.get(session_id, {}).get("workspace_path", "")
        return self._bind(chat_id, self._checked_session(session_id), *self.projects.resolve(project, create=True))

    def _unbind_if(self, condition):
        kept = {chat_id: binding for chat_id, binding in self._bindings.items() if not condition(binding)}
        if len(kept) < len(self._bindings):
            self._bindings = kept
            _write_json(self._path("chat_bindings"), kept)

    def unbind_chat(self, chat_id: str):
        binding = self._bindings.get(chat_id)
        self._unbind_if(lambda other: other is binding)

    @staticmethod
    def _checked_session(session_id: str) -> str:
        if session_id and not _SESSION_RE.fullmatch(session_id):
            raise PiCoderError("That is not a Pi session id.")
        return session_id

    # ---- status

    def find_pi(self) -> str:
        configured = os.path.expanduser((self._setting("pi_binary") or "").strip())
        found = shutil.which(configured) if configured else find_program("pi")
        if not found:
            raise PiCoderError(f"Configured pi binary not found or not executable: {configured}" if configured else
                               "Pi CLI ('pi') not found. Install it with: npm install -g @earendil-works/pi-coding-agent")
        return os.path.abspath(found)

    def status(self, chat_id: str = "", with_detail: bool = True) -> dict:
        try:
            pi, pi_error = self.find_pi(), ""
        except PiCoderError as error:
            pi, pi_error = "", str(error)
        active = sorted(self._runs.values(), key=lambda run: (run.chat_id == chat_id, run.started_at), reverse=True)
        return {
            "pi_available": bool(pi),
            "pi_binary": pi,
            "pi_error": pi_error,
            "binding": self.get_chat_binding(chat_id),
            "active": [run.summary() for run in active],
            "active_detail": active[0].detail() if active and with_detail else None,
            "recent": [{**summary_of(entry), "undo": self._undo_state(entry)} for entry in self._history[:20]],
            "sessions": self.list_sessions()[:30],
            "workspaces": self.project_summaries(),
        }

    def project_summaries(self) -> list[dict]:
        """The projects with their run and session counts, the last used one first."""
        projects = {project["path"]: {**project, "running": 0, "runs": 0, "sessions": 0, "last_task": "",
                                      "last_activity": os.path.getmtime(project["path"])} for project in self.projects.list()}
        for run in (*(run.summary() for run in self._runs.values()), *self._history):
            if project := projects.get(run["workspace_path"]):
                project["runs"] += 1
                project["running"] += run["status"] == "running"
                project["last_task"] = project["last_task"] or run["task"][:160]
                # started_at while it runs: a ticking value would change the list on every poll
                project["last_activity"] = max(project["last_activity"], run["ended_at"] or run["started_at"])
        for session in self._sessions.values():
            if project := projects.get(session["workspace_path"]):
                project["sessions"] += 1
        return sorted(projects.values(), key=lambda item: (-item["running"], -item["last_activity"], item["name"].lower()))

    # ---- running Pi

    def _continue_from(self, chat_id: str, project: str, session_id: str, new_session: bool) -> tuple[str, str, str]:
        """Which project to work in and which session to go on with: (name, folder, session id)."""
        if new_session:
            return *self.projects.resolve(project, create=True), ""
        if self._checked_session(session_id):
            project = project or self._sessions.get(session_id, {}).get("workspace_path", "")
            return *self.projects.resolve(project, create=True), session_id
        binding = self.get_chat_binding(chat_id) or {"session_id": "", "workspace_path": ""}
        name, path = self.projects.resolve(project or binding["workspace_path"], create=True)
        return name, path, binding["session_id"] if path == binding["workspace_path"] else ""

    async def start(self, task: str, model: PiModel, *, project: str = "", session_id: str = "", new_session: bool = False,
                    chat_id: str = "", read_only: bool = False, allow_shell: bool = True) -> PiRun:
        """Pi runs once this returns; finish() then has to be awaited."""
        if not task.strip():
            raise PiCoderError("Tell Pi what to do first.")
        pi = self.find_pi()
        allow_shell = allow_shell and not read_only and bool(self._setting("allow_bash"))
        # extension code is not bound by Pi's tool list, so restricted runs never load it
        listed_extensions = self._setting("extensions") or ""
        extensions = await self.extensions.ensure(listed_extensions, pi) if allow_shell else []
        if self.active_count() >= self.max_runs():
            raise PiCoderError("Too many concurrent Pi Coder tasks running. Wait or cancel one first.")

        name, path, session_id = self._continue_from(chat_id, project, session_id, new_session)
        run = PiRun(
            run_id=uuid.uuid4().hex[:10], task=task.strip(), workspace=name, workspace_path=path, model=model.name,
            captures_dir=self.captures_dir, chat_id=chat_id, session_id=session_id,
            continued_session=session_id in self._sessions, read_only=read_only,
            extensions=[os.path.basename(folder) for folder in extensions],
        )
        self._runs[run.run_id] = run
        try:
            if not read_only:
                await asyncio.to_thread(self.undo.before_run, run.run_id, path)
            arguments, environment = self._command(run, model, pi, allow_shell, extensions, listed_extensions)
            run.process = await asyncio.create_subprocess_exec(
                pi, *arguments, cwd=path, env=environment, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=os.name == "posix")
        except BaseException:
            del self._runs[run.run_id]
            self._save_history()
            shutil.rmtree(self._run_dir(run), ignore_errors=True)
            raise
        if run.status == "cancelled":  # while it was starting
            await stop_process(run.process)
        return run

    def max_runs(self) -> int:
        return max(1, min(6, int(self._setting("max_concurrent_runs") or 2)))

    def _run_dir(self, run: PiRun) -> str:
        """Pi's own settings folder, a fresh one for every run on a model of OpenLumara."""
        return os.path.join(self.agent_dir, f"run_{run.run_id}")

    def _command(self, run: PiRun, model: PiModel, pi: str, allow_shell: bool, extensions: list, listed_extensions: str) -> tuple[list, dict]:
        browser = find_program("agent-browser") if allow_shell else ""
        folders = dict.fromkeys(os.path.dirname(program) for program in (pi, browser) if program)
        environment = {**os.environ, "PATH": os.pathsep.join([*folders, os.environ.get("PATH", "")]),
                       "PI_OFFLINE": "1", "PI_TELEMETRY": "0"}
        if extensions:
            tools = "+grep,+find,+ls"  # added to Pi's default tools; a plain list would hide the ones extensions add
        elif run.read_only:
            tools = "read,grep,find,ls"
        else:
            tools = "read,edit,write,grep,find,ls" + (",powershell" if os.name == "nt" else ",bash") * allow_shell
        session_dir = self._session_dir(run.workspace_path)
        os.makedirs(session_dir, exist_ok=True)
        arguments = [
            "--mode", "json", "-p", "--offline", "--no-extensions", "--no-skills", "--no-prompt-templates", "--no-themes",
            "--session-dir", session_dir, "--tools", tools, "--thinking", model.thinking, "--provider", model.provider,
        ]
        if model.name:
            arguments += ["--model", model.name]
        if run.session_id:
            arguments += ["--session-id", run.session_id]
        # first, so extensions that rebuild the prompt see the trimmed rule files
        root = self.projects.root()
        if is_within(root, run.workspace_path):
            environment["PI_CODER_WORKSPACE_ROOT"] = root
            arguments += ["--extension", _PROJECT_CONTEXT_EXTENSION]
        for folder in extensions:
            arguments += ["--extension", folder]

        notes = "\n".join(self._notes(run, bool(browser)))
        if model.config:
            run_dir = self._run_dir(run)
            os.makedirs(run_dir, mode=0o700)  # models.json holds the API key
            _write_json(os.path.join(run_dir, "models.json"), model.config)
            environment["PI_CODING_AGENT_DIR"] = run_dir
            if extensions:
                self.extensions.copy_settings(listed_extensions, run_dir)
                # an extension that replaces the system prompt drops appended text but keeps AGENTS.md
                with open(os.path.join(run_dir, "AGENTS.md"), "w", encoding="utf-8") as handle:
                    handle.write(notes)
                notes = ""
        if notes:
            arguments += ["--append-system-prompt", notes]
        return [*arguments, "--", run.task], environment

    def _notes(self, run: PiRun, has_browser: bool):
        if not run.read_only:
            yield _WORK_ALONE_NOTE
        if has_browser:
            yield _BROWSER_NOTE
        if run.extensions:
            yield (f"Pi extensions loaded in this run: {', '.join(run.extensions)}. "
                   "The user manages them in settings; 'pi list' does not show them.")
        undone = [f'"{entry["task"][:100]}"' for entry in self._history
                  if run.session_id and entry.get("undone") and entry["session_id"] == run.session_id]
        if undone:
            yield (f"The user undid all file changes of these earlier tasks in this session: {', '.join(undone[:5])}. "
                   "Read files again before relying on what you remember of them.")

    async def finish(self, run: PiRun) -> dict:
        """Follows a started run to its end; returns the answer for the chat."""
        stderr = b""

        async def follow_events():
            async for line in _lines(run.process.stdout):
                try:
                    event = json.loads(line)
                    run.handle(event)
                except Exception:  # a line we can't read must not end the run
                    continue
                if event["type"] == "session":
                    self._remember_session(run)

        async def follow_errors():
            nonlocal stderr
            while chunk := await run.process.stderr.read(16384):
                stderr = (stderr + chunk)[-3000:]

        seconds = int(self._setting("timeout_seconds") or 0)
        limit = max(60, min(7200, seconds)) if seconds > 0 else None
        following = asyncio.gather(follow_events(), follow_errors(), run.process.wait())
        try:
            await asyncio.wait_for(following, limit)
        except TimeoutError:
            run.status, run.error = "error", f"Pi Coder timed out after {limit}s."
        except asyncio.CancelledError:
            run.status = "cancelled"
            raise
        finally:
            await stop_process(run.process)
            await self._wrap_up(run, stderr.decode(errors="replace").strip())

        if run.status == "cancelled":
            raise PiCoderError(run.error)
        if run.status == "error":
            written = f"; files already written: {', '.join(run.files_changed[:12])}" if run.files_changed else ""
            raise PiCoderError(f"{run.error} (workspace: {run.workspace}, session_id: {run.session_id}, "
                               f"turns completed: {run.turns}{written})")
        return {name: getattr(run, name) for name in (
            "run_id", "session_id", "continued_session", "workspace", "workspace_path", "model", "elapsed_sec",
            "turns", "tool_count", "files_changed", "images", "git_diff",
        )} | {"summary": run.assistant_text[:12_000] or "(Pi completed with no text output.)"}

    async def _wrap_up(self, run: PiRun, stderr: str):
        if run.status == "cancelled":
            run.error = "Cancelled by user."
        elif run.status == "running":
            if run.process.returncode and not run.error:
                run.error = stderr or f"Pi exited with code {run.process.returncode}."
            run.status = "error" if run.error else "done"
        run.current_tool = ""
        run.ended_at = time.time()
        try:
            shutil.rmtree(self._run_dir(run), ignore_errors=True)
            if run.status != "cancelled":
                # git runs commands a project's own settings name, so only where Pi could have run them too
                if not run.read_only and self._setting("allow_bash"):
                    run.git_diff = await _git_changes(run.workspace_path)
                await asyncio.to_thread(self.undo.after_run, run.run_id)
        finally:
            del self._runs[run.run_id]
            self._history.insert(0, run.detail())
            self._save_history()
            self._remember_session(run)
            if self.on_finished:
                self.on_finished(run)

    async def cancel(self, run_id: str) -> bool:
        run = self._runs.get(run_id)
        if run is None or run.status != "running":
            return False
        run.status = "cancelled"
        if run.process:
            await stop_process(run.process)
        return True

    async def cancel_chat(self, chat_id: str) -> list[str]:
        return [run_id for run_id, run in list(self._runs.items()) if run.chat_id == chat_id and await self.cancel(run_id)]

    async def cancel_all(self):
        for run_id in list(self._runs):
            await self.cancel(run_id)
