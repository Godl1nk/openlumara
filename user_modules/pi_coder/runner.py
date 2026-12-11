# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:05 +08:00 harness:Antigravity
"""Subprocess runner, workspace sandbox, and JSONL event tracker for Pi Coder."""

import asyncio
import hashlib
import json
import os
import re
import shutil
import signal
import time
import uuid
from dataclasses import dataclass, field


class PiCoderError(Exception):
    """Raised on validation, sandbox, configuration, or Pi execution failure."""


_SAFE_WORKSPACE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_SAFE_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{4,80}$")
_VALID_THINKING = {"off", "minimal", "low", "medium", "high", "xhigh"}
_MAX_RUN_HISTORY = 50
_MAX_TOOL_EVENTS = 120
_MAX_PREVIEW_CHARS = 1200


def _semver_key(path_segment: str):
    parts = re.findall(r"\d+", path_segment)
    return tuple(int(part) for part in parts) if parts else (0,)


def find_pi_binary(configured: str = "") -> tuple[str, list[str]]:
    """Return (pi_executable_path, extra_bin_dirs) or raise PiCoderError."""
    def _bin_dirs(path: str) -> list[str]:
        dirs = []
        for candidate_dir in (os.path.dirname(os.path.abspath(path)), os.path.dirname(os.path.realpath(path))):
            if candidate_dir and candidate_dir not in dirs:
                dirs.append(candidate_dir)
        return dirs

    explicit = (configured or "").strip()
    if explicit:
        expanded = os.path.expanduser(explicit)
        if os.path.isfile(expanded) and os.access(expanded, os.X_OK):
            return expanded, _bin_dirs(expanded)
        resolved = shutil.which(expanded)
        if resolved:
            return resolved, _bin_dirs(resolved)
        raise PiCoderError(f"Configured pi binary not found or not executable: {explicit}")

    direct = shutil.which("pi")
    if direct:
        return direct, _bin_dirs(direct)

    candidates = []
    home_dir = os.path.expanduser("~")
    nvm_root = os.path.join(home_dir, ".nvm", "versions", "node")
    if os.path.isdir(nvm_root):
        try:
            versions = sorted(os.listdir(nvm_root), key=_semver_key, reverse=True)
        except OSError:
            versions = []
        for version in versions:
            candidates.append(os.path.join(nvm_root, version, "bin", "pi"))

    candidates.extend([
        os.path.join(home_dir, ".local", "bin", "pi"),
        os.path.join(home_dir, ".npm-global", "bin", "pi"),
        "/usr/local/bin/pi",
        "/usr/bin/pi",
    ])
    for candidate in candidates:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate, _bin_dirs(candidate)

    raise PiCoderError(
        "Pi CLI ('pi') not found. Install it with: npm install -g @earendil-works/pi-coding-agent"
    )


def _is_within(root_real: str, target_real: str) -> bool:
    try:
        return os.path.commonpath([root_real, target_real]) == root_real
    except ValueError:
        return False


def _parse_allowed_paths(raw_value: str) -> list[str]:
    if not raw_value:
        return []
    entries = re.split(r"[\n,;]+", str(raw_value))
    roots = []
    for entry in entries:
        cleaned = os.path.expanduser(entry.strip())
        if cleaned and os.path.isdir(cleaned):
            roots.append(os.path.realpath(cleaned))
    return roots


def _summarize_tool_args(tool_name: str, args: dict) -> str:
    if not isinstance(args, dict):
        return ""
    if tool_name in ("read", "write", "edit"):
        path = args.get("path") or args.get("file_path") or ""
        return str(path)
    if tool_name in ("bash", "powershell"):
        command = str(args.get("command") or "").strip().replace("\n", " ")
        return command[:160] + ("..." if len(command) > 160 else "")
    if tool_name in ("grep", "find"):
        pattern = args.get("pattern") or args.get("query") or ""
        target = args.get("path") or ""
        return f"{pattern} {target}".strip()[:160]
    if tool_name == "ls":
        return str(args.get("path") or ".")
    text = json.dumps(args, ensure_ascii=False)
    return text[:160] + ("..." if len(text) > 160 else "")


def _extract_result_text(result_obj) -> str:
    if not isinstance(result_obj, dict):
        return str(result_obj or "")
    blocks = result_obj.get("content")
    if isinstance(blocks, list):
        parts = []
        for block in blocks:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text") or ""))
        return "\n".join(part for part in parts if part)
    if isinstance(blocks, str):
        return blocks
    return ""


def _extract_message_text(message_obj) -> str:
    if not isinstance(message_obj, dict):
        return ""
    content = message_obj.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text") or ""))
        return "".join(parts)
    return ""


@dataclass
class PiRunState:
    run_id: str
    task: str
    workspace_name: str
    workspace_path: str
    model: str
    provider: str
    read_only: bool
    status: str = "running"
    session_id: str = ""
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    turns: int = 0
    current_tool: str = ""
    tool_events: list = field(default_factory=list)
    files_changed: list = field(default_factory=list)
    assistant_text: str = ""
    live_text: str = ""
    usage: dict = field(default_factory=dict)
    git_diff: str = ""
    error: str = ""
    stderr_tail: str = ""
    exit_code: int | None = None

    def elapsed_sec(self) -> float:
        end_time = self.ended_at if self.ended_at is not None else time.time()
        return round(max(0.0, end_time - self.started_at), 1)

    def summary_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "status": self.status,
            "task": self.task[:240],
            "workspace": self.workspace_name,
            "workspace_path": self.workspace_path,
            "model": self.model,
            "provider": self.provider,
            "session_id": self.session_id,
            "read_only": self.read_only,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "elapsed_sec": self.elapsed_sec(),
            "turns": self.turns,
            "current_tool": self.current_tool,
            "tool_count": len(self.tool_events),
            "files_changed": list(self.files_changed),
            "error": self.error,
        }

    def detail_dict(self) -> dict:
        payload = self.summary_dict()
        payload.update({
            "task": self.task,
            "tool_events": list(self.tool_events),
            "assistant_text": self.assistant_text or self.live_text,
            "live_text": self.live_text,
            "usage": dict(self.usage),
            "git_diff": self.git_diff,
            "stderr_tail": self.stderr_tail,
            "exit_code": self.exit_code,
        })
        return payload


class PiCoderRunner:
    """Manages Pi CLI subprocesses, workspace sandboxing, and live run state."""

    def __init__(self, data_dir: str):
        self.data_dir = os.path.abspath(data_dir)
        self.state_dir = os.path.join(self.data_dir, "pi_coder")
        self.agent_dir = os.path.join(self.state_dir, "agent")
        self.sessions_dir = os.path.join(self.state_dir, "sessions")
        self.default_workspace_root = os.path.join(self.data_dir, "pi_workspaces")
        self.history_path = os.path.join(self.state_dir, "runs.json")

        os.makedirs(self.agent_dir, exist_ok=True)
        os.makedirs(self.sessions_dir, exist_ok=True)
        os.makedirs(self.default_workspace_root, exist_ok=True)

        self._runs: dict[str, PiRunState] = {}
        self._processes: dict[str, asyncio.subprocess.Process] = {}
        self._history: list[dict] = self._load_history()

    def _load_history(self) -> list[dict]:
        if not os.path.isfile(self.history_path):
            return []
        try:
            with open(self.history_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_history(self, run_state: PiRunState):
        entry = run_state.detail_dict()
        self._history = [item for item in self._history if item.get("run_id") != run_state.run_id]
        self._history.insert(0, entry)
        self._history = self._history[:_MAX_RUN_HISTORY]
        try:
            temp_path = self.history_path + ".tmp"
            with open(temp_path, "w", encoding="utf-8") as handle:
                json.dump(self._history, handle, ensure_ascii=False, indent=2)
            os.replace(temp_path, self.history_path)
        except OSError:
            pass

    def workspace_root(self, configured_root: str = "") -> str:
        chosen = os.path.expanduser(configured_root.strip()) if configured_root else self.default_workspace_root
        os.makedirs(chosen, exist_ok=True)
        return os.path.realpath(chosen)

    def resolve_workspace(
        self,
        workspace: str,
        configured_root: str = "",
        allowed_paths_raw: str = "",
        create_if_named: bool = True,
    ) -> tuple[str, str]:
        """Resolve workspace name or allowed host path -> (display_name, real_path)."""
        root_real = self.workspace_root(configured_root)
        allowed_roots = _parse_allowed_paths(allowed_paths_raw)
        requested = (workspace or "").strip()

        if not requested:
            target = os.path.join(root_real, "default")
            if create_if_named:
                os.makedirs(target, exist_ok=True)
            return "default", os.path.realpath(target)

        if os.path.isabs(requested) or requested.startswith("~"):
            expanded = os.path.expanduser(requested)
            target_real = os.path.realpath(expanded)
            permitted = [_root for _root in [root_real, *allowed_roots] if _is_within(_root, target_real)]
            if not permitted:
                raise PiCoderError(
                    f"Workspace path '{requested}' is outside the Pi workspace root and allowed_paths."
                )
            if not os.path.isdir(target_real):
                if create_if_named and _is_within(root_real, target_real):
                    os.makedirs(target_real, exist_ok=True)
                else:
                    raise PiCoderError(f"Allowed workspace directory does not exist: {requested}")
            display = os.path.basename(target_real) or target_real
            return display, target_real

        if not _SAFE_WORKSPACE_RE.match(requested):
            raise PiCoderError(
                "Workspace name must be 1-64 chars (letters, digits, '.', '_', '-') or an absolute path inside allowed_paths."
            )

        target = os.path.join(root_real, requested)
        target_real = os.path.realpath(target)
        if not _is_within(root_real, target_real):
            raise PiCoderError(f"Workspace '{requested}' escapes workspace root.")
        if create_if_named:
            os.makedirs(target_real, exist_ok=True)
        elif not os.path.isdir(target_real):
            raise PiCoderError(f"Workspace '{requested}' does not exist.")
        return requested, target_real

    def resolve_workspace_file(
        self,
        workspace: str,
        rel_path: str,
        configured_root: str = "",
        allowed_paths_raw: str = "",
    ) -> str:
        _, ws_real = self.resolve_workspace(
            workspace,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=False,
        )
        raw_path = (rel_path or "").strip()
        if not raw_path:
            raise PiCoderError("File path is required.")
        if os.path.isabs(raw_path):
            candidate = os.path.realpath(raw_path)
        else:
            candidate = os.path.realpath(os.path.join(ws_real, raw_path.lstrip("/\\")))
        if not _is_within(ws_real, candidate):
            raise PiCoderError("Requested file escapes the workspace boundary.")
        if not os.path.isfile(candidate):
            raise PiCoderError(f"File not found: {raw_path}")
        return candidate

    def list_workspaces(self, configured_root: str = "", allowed_paths_raw: str = "") -> list[dict]:
        root_real = self.workspace_root(configured_root)
        items = []
        try:
            entries = sorted(os.listdir(root_real))
        except OSError:
            entries = []
        for entry in entries:
            full_path = os.path.join(root_real, entry)
            if os.path.isdir(full_path) and not entry.startswith("."):
                items.append({"name": entry, "path": os.path.realpath(full_path), "scope": "sandbox"})
        for allowed in _parse_allowed_paths(allowed_paths_raw):
            items.append({
                "name": os.path.basename(allowed) or allowed,
                "path": allowed,
                "scope": "allowed",
            })
        return items

    def _session_dir_for(self, workspace_path: str) -> str:
        digest = hashlib.sha256(workspace_path.encode("utf-8")).hexdigest()[:16]
        session_dir = os.path.join(self.sessions_dir, digest)
        os.makedirs(session_dir, exist_ok=True)
        return session_dir

    def write_isolated_models_json(
        self,
        api_url: str,
        api_key: str,
        model_id: str,
        context_window: int,
        use_developer_role: bool,
        enable_reasoning: bool,
    ) -> str:
        base_url = api_url.rstrip("/")
        if base_url.endswith("/chat/completions"):
            base_url = base_url[: -len("/chat/completions")]

        ctx = max(8192, int(context_window or 131072))
        max_tokens = min(16384, max(4096, ctx // 4))
        resolved_key = api_key if api_key else "openlumara-local"

        payload = {
            "providers": {
                "openlumara": {
                    "baseUrl": base_url,
                    "api": "openai-completions",
                    "apiKey": resolved_key,
                    "headers": {"X-OpenLumara": "true"},
                    "compat": {
                        "supportsStore": False,
                        "supportsDeveloperRole": bool(use_developer_role),
                        "supportsUsageInStreaming": True,
                        "maxTokensField": "max_tokens",
                    },
                    "models": [
                        {
                            "id": model_id,
                            "name": model_id,
                            "reasoning": bool(enable_reasoning),
                            "input": ["text"],
                            "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
                            "contextWindow": ctx,
                            "maxTokens": max_tokens,
                        }
                    ],
                }
            }
        }
        models_file = os.path.join(self.agent_dir, "models.json")
        temp_file = models_file + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        os.replace(temp_file, models_file)
        return models_file

    def active_count(self) -> int:
        return sum(1 for state in self._runs.values() if state.status == "running")

    def status_snapshot(self, configured_pi: str = "", configured_root: str = "", allowed_paths_raw: str = "") -> dict:
        pi_ok = True
        pi_path = ""
        pi_error = ""
        try:
            pi_path, _ = find_pi_binary(configured_pi)
        except PiCoderError as error:
            pi_ok = False
            pi_error = str(error)

        active = [state.summary_dict() for state in self._runs.values() if state.status == "running"]
        active.sort(key=lambda item: item["started_at"], reverse=True)

        recent = []
        seen = {item["run_id"] for item in active}
        for entry in self._history:
            run_id = entry.get("run_id")
            if run_id and run_id not in seen:
                seen.add(run_id)
                recent.append({
                    "run_id": run_id,
                    "status": entry.get("status", "done"),
                    "task": str(entry.get("task", ""))[:240],
                    "workspace": entry.get("workspace", ""),
                    "model": entry.get("model", ""),
                    "session_id": entry.get("session_id", ""),
                    "started_at": entry.get("started_at", 0),
                    "elapsed_sec": entry.get("elapsed_sec", 0),
                    "turns": entry.get("turns", 0),
                    "tool_count": entry.get("tool_count", len(entry.get("tool_events", []))),
                    "files_changed": entry.get("files_changed", []),
                    "error": entry.get("error", ""),
                })
        return {
            "pi_available": pi_ok,
            "pi_binary": pi_path,
            "pi_error": pi_error,
            "active": active,
            "recent": recent[:20],
            "workspaces": self.list_workspaces(configured_root, allowed_paths_raw),
        }

    def get_run(self, run_id: str) -> dict | None:
        live = self._runs.get(run_id)
        if live is not None:
            return live.detail_dict()
        for entry in self._history:
            if entry.get("run_id") == run_id:
                return entry
        return None

    async def _terminate_process(self, proc: asyncio.subprocess.Process):
        if proc.returncode is not None:
            return
        try:
            if os.name == "posix":
                os.killpg(proc.pid, signal.SIGTERM)
            else:
                proc.terminate()
        except ProcessLookupError:
            return
        except OSError:
            try:
                proc.terminate()
            except OSError:
                return
        try:
            await asyncio.wait_for(proc.wait(), timeout=2.5)
        except asyncio.TimeoutError:
            try:
                if os.name == "posix":
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
            except OSError:
                pass

    async def cancel_run(self, run_id: str) -> bool:
        proc = self._processes.get(run_id)
        state = self._runs.get(run_id)
        if not proc or not state or state.status != "running":
            return False
        state.status = "cancelled"
        state.error = "Cancelled by user."
        state.current_tool = ""
        await self._terminate_process(proc)
        return True

    async def shutdown_all(self):
        for run_id in list(self._processes.keys()):
            await self.cancel_run(run_id)

    async def _capture_git_diff(self, workspace_path: str) -> str:
        if not os.path.isdir(os.path.join(workspace_path, ".git")):
            return ""
        git_bin = shutil.which("git")
        if not git_bin:
            return ""
        try:
            proc = await asyncio.create_subprocess_exec(
                git_bin,
                "status",
                "--short",
                cwd=workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
            status_text = stdout.decode("utf-8", errors="replace").strip()
            if not status_text:
                return ""
            diff_proc = await asyncio.create_subprocess_exec(
                git_bin,
                "diff",
                "--stat",
                cwd=workspace_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            diff_out, _ = await asyncio.wait_for(diff_proc.communicate(), timeout=5)
            diff_text = diff_out.decode("utf-8", errors="replace").strip()
            combined = f"{status_text}\n\n{diff_text}".strip() if diff_text else status_text
            return combined[:4000]
        except Exception:
            return ""

    def _apply_jsonl_event(self, state: PiRunState, event: dict, active_tools: dict, stream_blocks: dict):
        event_type = event.get("type")
        if event_type == "session":
            session_id = str(event.get("id") or "").strip()
            if session_id:
                state.session_id = session_id
            return

        if event_type == "turn_start":
            state.turns += 1
            return

        if event_type == "message_update":
            usage = event.get("usage")
            if isinstance(usage, dict) and usage.get("totalTokens"):
                state.usage = usage
            sub = event.get("assistantMessageEvent")
            if isinstance(sub, dict):
                sub_type = sub.get("type")
                idx = sub.get("contentIndex", 0)
                if sub_type == "thinking_delta":
                    if not state.current_tool or state.current_tool == "thinking":
                        state.current_tool = "thinking"
                elif sub_type == "text_delta":
                    if state.current_tool == "thinking":
                        state.current_tool = ""
                    stream_blocks[idx] = stream_blocks.get(idx, "") + str(sub.get("delta") or "")
                    state.live_text = "".join(stream_blocks[key] for key in sorted(stream_blocks))
                elif sub_type == "text_end":
                    if state.current_tool == "thinking":
                        state.current_tool = ""
                    stream_blocks[idx] = str(sub.get("content") or "")
                    state.live_text = "".join(stream_blocks[key] for key in sorted(stream_blocks))
                elif sub_type == "error":
                    err_obj = sub.get("error")
                    if isinstance(err_obj, dict):
                        state.error = str(err_obj.get("errorMessage") or err_obj.get("message") or err_obj)
                    elif err_obj:
                        state.error = str(err_obj)
            return

        if event_type == "message_end":
            message = event.get("message")
            if isinstance(message, dict) and message.get("role") == "assistant":
                usage = message.get("usage")
                if isinstance(usage, dict) and usage.get("totalTokens"):
                    state.usage = usage
                text = _extract_message_text(message).strip()
                if text:
                    state.assistant_text = text
                    state.live_text = text
                if message.get("stopReason") == "error" and message.get("errorMessage"):
                    state.error = str(message["errorMessage"])
            return

        if event_type == "tool_execution_start":
            call_id = str(event.get("toolCallId") or uuid.uuid4().hex[:8])
            tool_name = str(event.get("toolName") or "tool")
            args = event.get("args") if isinstance(event.get("args"), dict) else {}
            summary = _summarize_tool_args(tool_name, args)
            state.current_tool = f"{tool_name}: {summary}" if summary else tool_name
            record = {
                "id": call_id,
                "tool": tool_name,
                "summary": summary,
                "status": "running",
                "is_error": False,
                "duration_ms": None,
                "output_preview": "",
            }
            active_tools[call_id] = record
            state.tool_events.append(record)
            if len(state.tool_events) > _MAX_TOOL_EVENTS:
                state.tool_events = state.tool_events[-_MAX_TOOL_EVENTS:]
            if tool_name in ("write", "edit"):
                changed_path = str(args.get("path") or args.get("file_path") or "").strip()
                if changed_path:
                    if os.path.isabs(changed_path):
                        real_changed = os.path.realpath(changed_path)
                        if _is_within(state.workspace_path, real_changed):
                            changed_path = os.path.relpath(real_changed, state.workspace_path).replace(os.sep, "/")
                    if changed_path not in state.files_changed:
                        state.files_changed.append(changed_path)
            return

        if event_type == "tool_execution_update":
            call_id = str(event.get("toolCallId") or "")
            record = active_tools.get(call_id)
            if record is not None:
                preview = _extract_result_text(event.get("partialResult"))
                if preview:
                    record["output_preview"] = preview[-_MAX_PREVIEW_CHARS:]
            return

        if event_type == "tool_execution_end":
            call_id = str(event.get("toolCallId") or "")
            is_error = bool(event.get("isError"))
            duration_ms = event.get("durationMs")
            preview = _extract_result_text(event.get("result"))
            record = active_tools.get(call_id)
            if record is not None:
                record["status"] = "error" if is_error else "done"
                record["is_error"] = is_error
                if isinstance(duration_ms, (int, float)):
                    record["duration_ms"] = int(round(duration_ms))
                if preview:
                    record["output_preview"] = preview[:_MAX_PREVIEW_CHARS]
            state.current_tool = ""

    async def run_task(
        self,
        *,
        task: str,
        workspace: str = "",
        session_id: str = "",
        read_only: bool = False,
        configured_pi: str = "",
        configured_root: str = "",
        allowed_paths_raw: str = "",
        allow_bash: bool = True,
        provider_override: str = "",
        model_override: str = "",
        thinking_level: str = "off",
        timeout_seconds: int = 300,
        max_concurrent: int = 2,
        llm_target: dict | None = None,
    ) -> dict:
        prompt = (task or "").strip()
        if not prompt:
            raise PiCoderError("Task description is required.")

        if self.active_count() >= max(1, int(max_concurrent or 2)):
            raise PiCoderError("Too many concurrent Pi Coder tasks running. Wait or cancel one first.")

        cleaned_session = (session_id or "").strip()
        if cleaned_session and not _SAFE_SESSION_RE.match(cleaned_session):
            raise PiCoderError("Invalid session_id format.")

        pi_bin, pi_bin_dirs = find_pi_binary(configured_pi)
        ws_name, ws_path = self.resolve_workspace(
            workspace,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=True,
        )

        thinking = (thinking_level or "off").strip().lower()
        if thinking not in _VALID_THINKING:
            thinking = "off"

        env = os.environ.copy()
        path_parts = env.get("PATH", "").split(os.pathsep) if env.get("PATH") else []
        for extra_dir in reversed(pi_bin_dirs):
            if extra_dir and extra_dir not in path_parts:
                path_parts.insert(0, extra_dir)
        env["PATH"] = os.pathsep.join(path_parts)
        env["PI_OFFLINE"] = "1"
        env["PI_TELEMETRY"] = "0"

        provider_name = (provider_override or "").strip()
        model_name = (model_override or "").strip()

        if not provider_name:
            if not llm_target or not llm_target.get("api_url") or not (model_name or llm_target.get("model")):
                raise PiCoderError("No active OpenLumara model/endpoint configured, and no provider_override set.")
            provider_name = "openlumara"
            model_name = model_name or llm_target["model"]
            self.write_isolated_models_json(
                api_url=llm_target["api_url"],
                api_key=llm_target.get("api_key") or "",
                model_id=model_name,
                context_window=int(llm_target.get("context_window") or 131072),
                use_developer_role=bool(llm_target.get("use_developer_role", False)),
                enable_reasoning=(thinking != "off"),
            )
            env["PI_CODING_AGENT_DIR"] = self.agent_dir
        else:
            # User explicitly chose a built-in/native Pi provider (e.g. anthropic/openai/google)
            if not model_name and llm_target:
                model_name = llm_target.get("model") or ""

        if read_only:
            tools_list = "read,grep,find,ls"
        elif allow_bash:
            shell_tool = "powershell" if os.name == "nt" else "bash"
            tools_list = f"read,edit,write,grep,find,ls,{shell_tool}"
        else:
            tools_list = "read,edit,write,grep,find,ls"

        session_dir = self._session_dir_for(ws_path)
        cmd_args = [
            "--mode", "json",
            "-p",
            "--offline",
            "--no-extensions",
            "--no-skills",
            "--no-prompt-templates",
            "--no-themes",
            "--session-dir", session_dir,
            "--tools", tools_list,
            "--thinking", thinking,
        ]
        if provider_name and model_name:
            cmd_args.extend(["--provider", provider_name, "--model", model_name])
        elif model_name:
            cmd_args.extend(["--model", model_name])
        if cleaned_session:
            cmd_args.extend(["--session-id", cleaned_session])

        cmd_args.extend(["--", prompt])

        run_id = uuid.uuid4().hex[:10]
        state = PiRunState(
            run_id=run_id,
            task=prompt,
            workspace_name=ws_name,
            workspace_path=ws_path,
            model=model_name,
            provider=provider_name,
            read_only=bool(read_only),
            session_id=cleaned_session,
        )
        self._runs[run_id] = state

        spawn_kwargs = {
            "cwd": ws_path,
            "env": env,
            "stdout": asyncio.subprocess.PIPE,
            "stderr": asyncio.subprocess.PIPE,
        }
        if os.name == "posix":
            spawn_kwargs["start_new_session"] = True

        proc = await asyncio.create_subprocess_exec(pi_bin, *cmd_args, **spawn_kwargs)
        self._processes[run_id] = proc

        active_tools = {}
        stream_blocks = {}
        stderr_chunks = []

        async def _drain_stdout():
            buffer = bytearray()
            assert proc.stdout is not None
            while True:
                chunk = await proc.stdout.read(65536)
                if not chunk:
                    break
                buffer.extend(chunk)
                while True:
                    newline_pos = buffer.find(b"\n")
                    if newline_pos == -1:
                        break
                    raw_line = bytes(buffer[:newline_pos]).rstrip(b"\r")
                    del buffer[: newline_pos + 1]
                    if not raw_line:
                        continue
                    try:
                        parsed = json.loads(raw_line.decode("utf-8", errors="replace"))
                    except json.JSONDecodeError:
                        continue
                    if isinstance(parsed, dict):
                        self._apply_jsonl_event(state, parsed, active_tools, stream_blocks)
            if buffer:
                try:
                    parsed = json.loads(bytes(buffer).decode("utf-8", errors="replace"))
                    if isinstance(parsed, dict):
                        self._apply_jsonl_event(state, parsed, active_tools, stream_blocks)
                except json.JSONDecodeError:
                    pass

        async def _drain_stderr():
            assert proc.stderr is not None
            while True:
                chunk = await proc.stderr.read(16384)
                if not chunk:
                    break
                stderr_chunks.append(chunk.decode("utf-8", errors="replace"))
                if sum(len(part) for part in stderr_chunks) > 8192:
                    joined = "".join(stderr_chunks)[-6000:]
                    stderr_chunks[:] = [joined]

        timeout = max(30, min(1800, int(timeout_seconds or 300)))
        try:
            await asyncio.wait_for(
                asyncio.gather(_drain_stdout(), _drain_stderr(), proc.wait()),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            state.status = "error"
            state.error = f"Pi Coder timed out after {timeout}s."
            await self._terminate_process(proc)
        except asyncio.CancelledError:
            state.status = "cancelled"
            state.error = "Task cancelled."
            await self._terminate_process(proc)
            raise
        finally:
            self._processes.pop(run_id, None)
            state.current_tool = ""
            state.ended_at = time.time()
            state.exit_code = proc.returncode
            state.stderr_tail = "".join(stderr_chunks).strip()[-3000:]

            if state.status == "running":
                if state.error or (proc.returncode is not None and proc.returncode != 0):
                    state.status = "error"
                    if not state.error:
                        state.error = state.stderr_tail or f"Pi exited with code {proc.returncode}."
                else:
                    state.status = "done"

            state.git_diff = await self._capture_git_diff(ws_path)
            self._save_history(state)
            self._runs.pop(run_id, None)

        if state.status == "cancelled":
            raise PiCoderError(state.error or "Pi Coder run was cancelled.")
        if state.status == "error":
            raise PiCoderError(state.error or "Pi Coder failed.")

        final_summary = (state.assistant_text or state.live_text or "").strip()
        if len(final_summary) > 12000:
            final_summary = final_summary[:12000] + "\n...[truncated]"

        return {
            "run_id": state.run_id,
            "session_id": state.session_id,
            "workspace": state.workspace_name,
            "workspace_path": state.workspace_path,
            "model": state.model,
            "elapsed_sec": state.elapsed_sec(),
            "turns": state.turns,
            "tool_count": len(state.tool_events),
            "files_changed": state.files_changed,
            "git_diff": state.git_diff,
            "summary": final_summary or "(Pi completed with no text output.)",
        }
