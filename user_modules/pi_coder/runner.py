# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-11 13:15 +08:00 harness:Antigravity
"""Subprocess runner, workspace sandbox, chat-session bindings, and JSONL stream tracker for Pi Coder."""

import asyncio
import base64
import hashlib
import io
import json
import mimetypes
import os
import re
import shutil
import signal
import time
import uuid
import zipfile
from dataclasses import dataclass, field


class PiCoderError(Exception):
    """Raised on validation, sandbox, configuration, or Pi execution failure."""


_SAFE_WORKSPACE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_SAFE_SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{4,80}$")
_SAFE_CAPTURE_RE = re.compile(r"^[a-f0-9]{8,16}_\d+\.(png|jpg|jpeg|webp|gif)$")
_SAFE_RUN_ID_RE = re.compile(r"^[a-f0-9]{10}$")
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
_IMAGE_PATH_RE = re.compile(r"""(?:^|[\s"'=:(])((?:[A-Za-z0-9_./~-]+\.(?:png|jpe?g|webp|gif)))""", re.IGNORECASE)
_VALID_THINKING = {"off", "minimal", "low", "medium", "high", "xhigh", "max"}
_IGNORED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache", ".mypy_cache", "dist", "build"}
_MAX_RUN_HISTORY = 50
_MAX_SESSION_HISTORY = 60
_MAX_TOOL_EVENTS = 140
_MAX_PREVIEW_CHARS = 2400
_MAX_THINKING_CHARS = 4000
_MAX_CAPTURES_PER_RUN = 8
_MAX_CAPTURE_BYTES = 5 * 1024 * 1024
# -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
_MAX_UPLOAD_BYTES = 25 * 1024 * 1024
_MAX_FILE_OPS = 500
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 18:40 +08:00 harness:Claude
_EXTENSION_GIT_RE = re.compile(
    r"^(?:git:(?:https://)?|https://)([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)/([\w./-]+?)(?:\.git)?(?:@[\w./-]+)?$", re.ASCII
)
_EXTENSION_NPM_RE = re.compile(r"^npm:((?:@[a-z0-9][\w.-]*/)?[a-z0-9][\w.-]*)(?:@[\w.^~-]+)?$", re.ASCII)
_EXTENSION_INSTALL_TIMEOUT = 180
_PROJECT_CONTEXT_EXTENSION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "project_context.ts")


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 18:40 +08:00 harness:Claude
def parse_extensions(raw: str) -> dict[str, str]:
    """Map each listed extension source to its folder inside the extension store."""
    folders = {}
    for source in filter(None, (line.strip() for line in re.split(r"[\n,]", raw or ""))):
        git_match = _EXTENSION_GIT_RE.match(source)
        npm_match = _EXTENSION_NPM_RE.match(source)
        if git_match:
            folder = os.path.join("git", *git_match.groups())
        elif npm_match:
            folder = os.path.join("npm", "node_modules", npm_match.group(1))
        else:
            folder = ""
        if not folder or ".." in source:
            raise PiCoderError(f"Extension '{source}' is not valid. Use git:github.com/owner/repo or npm:package.")
        folders[source] = folder
    return folders


def is_raster_image_path(path: str) -> bool:
    _, ext = os.path.splitext(str(path or "").lower())
    return ext in _IMAGE_EXTS


def _extract_image_blocks(result_obj) -> list[tuple[str, str]]:
    """Return list of (mime_type, base64_data) from Pi tool result content blocks."""
    if not isinstance(result_obj, dict):
        return []
    blocks = result_obj.get("content")
    if not isinstance(blocks, list):
        return []
    found = []
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "image" and block.get("data"):
            mime = str(block.get("mimeType") or "image/png").lower()
            found.append((mime, str(block["data"])))
    return found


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


def find_agent_browser_binary(preferred_dirs: list[str] | None = None) -> tuple[str, str]:
    """Return (agent_browser_path, bin_dir) or ('', '') when not installed."""
    for directory in preferred_dirs or []:
        if not directory:
            continue
        candidate = os.path.join(directory, "agent-browser")
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate, directory

    direct = shutil.which("agent-browser")
    if direct:
        return direct, os.path.dirname(os.path.abspath(direct))

    candidates = []
    home_dir = os.path.expanduser("~")
    nvm_root = os.path.join(home_dir, ".nvm", "versions", "node")
    if os.path.isdir(nvm_root):
        try:
            versions = sorted(os.listdir(nvm_root), key=_semver_key, reverse=True)
        except OSError:
            versions = []
        for version in versions:
            candidates.append(os.path.join(nvm_root, version, "bin", "agent-browser"))

    candidates.extend([
        os.path.join(home_dir, ".local", "bin", "agent-browser"),
        "/usr/local/bin/agent-browser",
        "/usr/bin/agent-browser",
    ])
    for candidate in candidates:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate, os.path.dirname(os.path.abspath(candidate))
    return "", ""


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


def _normalize_workspace_relpath(workspace_path: str, raw_path: str) -> str:
    cleaned = str(raw_path or "").strip()
    if not cleaned:
        return ""
    if os.path.isabs(cleaned):
        real_path = os.path.realpath(cleaned)
        if _is_within(workspace_path, real_path):
            return os.path.relpath(real_path, workspace_path).replace(os.sep, "/")
    return cleaned


def _summarize_tool_args(tool_name: str, args: dict, workspace_path: str = "") -> str:
    if not isinstance(args, dict):
        return ""
    if tool_name in ("read", "write", "edit"):
        path = args.get("path") or args.get("file_path") or ""
        return _normalize_workspace_relpath(workspace_path, path) if workspace_path else str(path)
    if tool_name in ("bash", "powershell"):
        command = str(args.get("command") or "").strip().replace("\n", " ")
        return command[:180] + ("..." if len(command) > 180 else "")
    if tool_name in ("grep", "find"):
        pattern = args.get("pattern") or args.get("query") or ""
        target = args.get("path") or ""
        return f"{pattern} {target}".strip()[:180]
    if tool_name == "ls":
        return str(args.get("path") or ".")
    text = json.dumps(args, ensure_ascii=False)
    return text[:180] + ("..." if len(text) > 180 else "")


def _extract_tool_patch(tool_name: str, args: dict) -> dict | None:
    """Extract compact edit diff or write preview for live coding view."""
    if not isinstance(args, dict):
        return None
    if tool_name == "edit":
        edits = args.get("edits")
        if isinstance(edits, list) and edits:
            old_parts = []
            new_parts = []
            for block in edits[:6]:
                if isinstance(block, dict):
                    old_val = str(block.get("oldText") or block.get("old_string") or block.get("old") or "")
                    new_val = str(block.get("newText") or block.get("new_string") or block.get("new") or "")
                    if old_val:
                        old_parts.append(old_val)
                    if new_val:
                        new_parts.append(new_val)
            if old_parts or new_parts:
                return {
                    "kind": "edit",
                    "old": "\n---\n".join(old_parts)[:1400],
                    "new": "\n---\n".join(new_parts)[:1400],
                }
        old_text = str(args.get("oldText") or args.get("old_string") or args.get("old") or "")
        new_text = str(args.get("newText") or args.get("new_string") or args.get("new") or "")
        if old_text or new_text:
            return {
                "kind": "edit",
                "old": old_text[:1400],
                "new": new_text[:1400],
            }
    elif tool_name == "write":
        content = str(args.get("content") or "")
        if content:
            return {
                "kind": "write",
                "content": content[:2200],
                "truncated": len(content) > 2200,
            }
    return None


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


def _atomic_write_json(path: str, data):
    temp_path = path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
    os.replace(temp_path, path)


@dataclass
class PiRunState:
    run_id: str
    task: str
    workspace_name: str
    workspace_path: str
    model: str
    provider: str
    read_only: bool
    thinking_level: str = ""
    extensions: list = field(default_factory=list)
    chat_id: str = ""
    continued_session: bool = False
    status: str = "running"
    session_id: str = ""
    started_at: float = field(default_factory=time.time)
    ended_at: float | None = None
    turns: int = 0
    current_tool: str = ""
    last_line: str = ""
    tool_events: list = field(default_factory=list)
    stream_log: list = field(default_factory=list)
    files_changed: list = field(default_factory=list)
    images: list = field(default_factory=list)
    thinking_text: str = ""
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
            "chat_id": self.chat_id,
            "status": self.status,
            "task": self.task[:240],
            "workspace": self.workspace_name,
            "workspace_path": self.workspace_path,
            "model": self.model,
            "provider": self.provider,
            "thinking": self.thinking_level,
            "session_id": self.session_id,
            "continued_session": self.continued_session,
            "read_only": self.read_only,
            "extensions": list(self.extensions),
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "elapsed_sec": self.elapsed_sec(),
            "turns": self.turns,
            "current_tool": self.current_tool,
            "last_line": self.last_line,
            "tool_count": len(self.tool_events),
            "files_changed": list(self.files_changed),
            "images": list(self.images),
            "error": self.error,
        }

    def detail_dict(self) -> dict:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
        payload = self.summary_dict()
        clean_tools = [{k: v for k, v in item.items() if k != "_args"} for item in self.tool_events]
        clean_stream = [
            ({k: v for k, v in item.items() if k != "_args"} if isinstance(item, dict) else item)
            for item in self.stream_log
        ]
        thinking_preview = self.thinking_text[-8000:] if len(self.thinking_text) > 8000 else self.thinking_text
        raw_output = self.assistant_text or self.live_text or ""
        if len(raw_output) > 16000:
            output_preview = "…[earlier output omitted in live preview]\n\n" + raw_output[-16000:]
        else:
            output_preview = raw_output
        payload.update({
            "task": self.task,
            "tool_events": clean_tools,
            "stream_log": clean_stream,
            "thinking_text": thinking_preview,
            "assistant_text": output_preview,
            "live_text": "",
            "usage": dict(self.usage),
            "git_diff": self.git_diff,
            "stderr_tail": self.stderr_tail,
            "exit_code": self.exit_code,
        })
        return payload


class PiCoderRunner:
    """Manages Pi CLI subprocesses, workspace sandboxing, chat-session bindings, and live run state."""

    def __init__(self, data_dir: str):
        self.data_dir = os.path.abspath(data_dir)
        self.state_dir = os.path.join(self.data_dir, "pi_coder")
        self.agent_dir = os.path.join(self.state_dir, "agent")
        self.sessions_dir = os.path.join(self.state_dir, "sessions")
        self.captures_dir = os.path.join(self.state_dir, "captures")
        self.extensions_dir = os.path.join(self.state_dir, "extensions")
        self.default_workspace_root = os.path.join(self.data_dir, "pi_workspaces")
        self.history_path = os.path.join(self.state_dir, "runs.json")
        self.sessions_index_path = os.path.join(self.state_dir, "sessions.json")
        self.bindings_path = os.path.join(self.state_dir, "chat_bindings.json")

        os.makedirs(self.agent_dir, exist_ok=True)
        os.makedirs(self.sessions_dir, exist_ok=True)
        os.makedirs(self.captures_dir, exist_ok=True)
        os.makedirs(self.default_workspace_root, exist_ok=True)

        self._runs: dict[str, PiRunState] = {}
        self._processes: dict[str, asyncio.subprocess.Process] = {}
        self._extension_lock = asyncio.Lock()
        self._bin_probe_cache: dict[str, tuple[float, bool, str, str, str]] = {}
        self._cleanup_stale_run_dirs()
        self._history: list[dict] = self._load_json(self.history_path, [])
        self._sessions: dict[str, dict] = self._load_json(self.sessions_index_path, {})
        self._bindings: dict[str, dict] = self._load_json(self.bindings_path, {})

        # Backfill sessions index from existing run history on upgrade.
        if not self._sessions and self._history:
            for item in reversed(self._history):
                sid = str(item.get("session_id") or "").strip()
                if sid:
                    self._sessions[sid] = {
                        "session_id": sid,
                        "workspace": item.get("workspace", "default"),
                        "workspace_path": item.get("workspace_path", ""),
                        "model": item.get("model", ""),
                        "last_task": str(item.get("task", ""))[:220],
                        "runs": 1,
                        "turns": int(item.get("turns") or 0),
                        "files_changed": list(item.get("files_changed") or [])[:30],
                        "updated_at": float(item.get("ended_at") or item.get("started_at") or time.time()),
                    }
            self._persist_sessions()

    def _cleanup_stale_run_dirs(self):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-18 18:32 +08:00 harness:Antigravity
        if not os.path.isdir(self.agent_dir):
            return
        try:
            for entry in os.listdir(self.agent_dir):
                if not entry.startswith("run_"):
                    continue
                candidate = os.path.join(self.agent_dir, entry)
                if os.path.isdir(candidate):
                    shutil.rmtree(candidate, ignore_errors=True)
        except OSError:
            pass

    def _load_json(self, path: str, default):
        if not os.path.isfile(path):
            return default
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return data if isinstance(data, type(default)) else default
        except (OSError, json.JSONDecodeError):
            return default

    def _persist_history(self):
        try:
            _atomic_write_json(self.history_path, self._history[:_MAX_RUN_HISTORY])
        except OSError:
            pass

    def _persist_sessions(self):
        ordered = sorted(self._sessions.values(), key=lambda item: item.get("updated_at", 0), reverse=True)
        trimmed = {item["session_id"]: item for item in ordered[:_MAX_SESSION_HISTORY]}
        self._sessions = trimmed
        try:
            _atomic_write_json(self.sessions_index_path, self._sessions)
        except OSError:
            pass

    def _persist_bindings(self):
        try:
            _atomic_write_json(self.bindings_path, self._bindings)
        except OSError:
            pass

    def _record_session_and_binding(self, state: PiRunState):
        sid = (state.session_id or "").strip()
        if not sid:
            return
        prev = self._sessions.get(sid) or {}
        merged_files = list(prev.get("files_changed") or [])
        for file_path in state.files_changed:
            if file_path not in merged_files:
                merged_files.append(file_path)
        self._sessions[sid] = {
            "session_id": sid,
            "workspace": state.workspace_name,
            "workspace_path": state.workspace_path,
            "model": state.model,
            "last_task": state.task[:220],
            "runs": int(prev.get("runs") or 0) + (1 if state.ended_at else 0),
            "turns": int(prev.get("turns") or 0) + (state.turns if state.ended_at else 0),
            "files_changed": merged_files[-40:],
            "updated_at": time.time(),
        }
        self._persist_sessions()
        if state.chat_id:
            self._bindings[state.chat_id] = {
                "session_id": sid,
                "workspace": state.workspace_name,
                "workspace_path": state.workspace_path,
                "updated_at": time.time(),
            }
            self._persist_bindings()

    def _save_history(self, run_state: PiRunState):
        entry = run_state.detail_dict()
        self._history = [item for item in self._history if item.get("run_id") != run_state.run_id]
        self._history.insert(0, entry)
        self._history = self._history[:_MAX_RUN_HISTORY]
        self._persist_history()
        self._record_session_and_binding(run_state)

    def get_chat_binding(self, chat_id: str) -> dict | None:
        cleaned = str(chat_id or "").strip()
        if not cleaned:
            return None
        binding = self._bindings.get(cleaned)
        return dict(binding) if isinstance(binding, dict) else None

    def bind_chat(
        self,
        chat_id: str,
        *,
        session_id: str = "",
        workspace: str = "",
        configured_root: str = "",
        allowed_paths_raw: str = "",
    ) -> dict:
        cleaned_chat = str(chat_id or "").strip()
        if not cleaned_chat:
            raise PiCoderError("No active chat ID available to bind.")

        cleaned_sid = (session_id or "").strip()
        ws_input = (workspace or "").strip()

        if cleaned_sid:
            if not _SAFE_SESSION_RE.match(cleaned_sid):
                raise PiCoderError("Invalid session_id format.")
            known = self._sessions.get(cleaned_sid)
            if known and not ws_input:
                ws_input = known.get("workspace_path") or known.get("workspace") or ""

        ws_name, ws_path = self.resolve_workspace(
            ws_input,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=True,
        )
        binding = {
            "session_id": cleaned_sid,
            "workspace": ws_name,
            "workspace_path": ws_path,
            "updated_at": time.time(),
        }
        self._bindings[cleaned_chat] = binding
        self._persist_bindings()
        return dict(binding)

    def unbind_chat(self, chat_id: str) -> bool:
        cleaned = str(chat_id or "").strip()
        if cleaned and cleaned in self._bindings:
            self._bindings.pop(cleaned, None)
            self._persist_bindings()
            return True
        return False

    def _remove_session_files(self, session_id: str, workspace_path: str = ""):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        if not session_id or not _SAFE_SESSION_RE.match(session_id):
            return
        search_dirs = []
        if workspace_path:
            candidate = os.path.join(self.sessions_dir, hashlib.sha256(workspace_path.encode("utf-8")).hexdigest()[:16])
            if os.path.isdir(candidate):
                search_dirs.append(candidate)
        if not search_dirs and os.path.isdir(self.sessions_dir):
            for entry in os.listdir(self.sessions_dir):
                full = os.path.join(self.sessions_dir, entry)
                if os.path.isdir(full):
                    search_dirs.append(full)
        for folder in search_dirs:
            try:
                for fname in os.listdir(folder):
                    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-18 18:32 +08:00 harness:Antigravity
                    if fname == f"{session_id}.jsonl" or fname.endswith(f"_{session_id}.jsonl"):
                        try:
                            os.remove(os.path.join(folder, fname))
                        except OSError:
                            pass
            except OSError:
                pass

    def _is_session_active(self, session_id: str) -> bool:
        return any(
            state.status == "running" and state.session_id == session_id
            for state in self._runs.values()
        )

    def delete_session(self, session_id: str) -> bool:
        cleaned = str(session_id or "").strip()
        if not cleaned or cleaned not in self._sessions:
            return False
        if self._is_session_active(cleaned):
            raise PiCoderError("Cannot delete a Pi session while it is actively running.")
        meta = self._sessions.pop(cleaned, None) or {}
        self._persist_sessions()
        self._remove_session_files(cleaned, meta.get("workspace_path") or "")
        changed_bindings = False
        for cid in list(self._bindings.keys()):
            if self._bindings[cid].get("session_id") == cleaned:
                self._bindings.pop(cid, None)
                changed_bindings = True
        if changed_bindings:
            self._persist_bindings()
        return True

    def clear_sessions(self) -> int:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        removed = 0
        for sid in list(self._sessions.keys()):
            if self._is_session_active(sid):
                continue
            meta = self._sessions.pop(sid, None) or {}
            self._remove_session_files(sid, meta.get("workspace_path") or "")
            removed += 1
        if removed:
            self._persist_sessions()
            changed_bindings = False
            for cid in list(self._bindings.keys()):
                bound_sid = self._bindings[cid].get("session_id") or ""
                if bound_sid and bound_sid not in self._sessions:
                    self._bindings.pop(cid, None)
                    changed_bindings = True
            if changed_bindings:
                self._persist_bindings()
        return removed

    def _cleanup_unused_captures(self, capture_names: list[str]):
        if not capture_names:
            return
        referenced = set()
        for item in self._history:
            for img in item.get("images") or []:
                if isinstance(img, dict) and img.get("capture"):
                    referenced.add(img["capture"])
        for state in self._runs.values():
            for img in state.images:
                if isinstance(img, dict) and img.get("capture"):
                    referenced.add(img["capture"])
        for name in capture_names:
            if name and name not in referenced:
                try:
                    path = self.resolve_capture_file(name)
                    os.remove(path)
                except (PiCoderError, OSError):
                    pass

    def delete_run(self, run_id: str) -> bool:
        cleaned = str(run_id or "").strip()
        if not cleaned:
            return False
        live = self._runs.get(cleaned)
        if live is not None and live.status == "running":
            raise PiCoderError("Cannot delete an active run. Stop it first.")
        removed_captures = []
        new_history = []
        found = False
        for entry in self._history:
            if entry.get("run_id") == cleaned:
                found = True
                for img in entry.get("images") or []:
                    if isinstance(img, dict) and img.get("capture"):
                        removed_captures.append(img["capture"])
            else:
                new_history.append(entry)
        if not found:
            return False
        self._history = new_history
        self._persist_history()
        self._cleanup_unused_captures(removed_captures)
        return True

    def clear_runs(self) -> int:
        if not self._history:
            return 0
        removed_captures = []
        for entry in self._history:
            for img in entry.get("images") or []:
                if isinstance(img, dict) and img.get("capture"):
                    removed_captures.append(img["capture"])
        count = len(self._history)
        self._history = []
        self._persist_history()
        self._cleanup_unused_captures(removed_captures)
        return count

    def delete_workspace(self, workspace: str, configured_root: str = "") -> dict:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:34 +08:00 harness:Antigravity
        requested = str(workspace or "").strip()
        if not requested:
            raise PiCoderError("Workspace is required.")
        root_real = self.workspace_root(configured_root)
        if os.path.isabs(requested) or os.path.sep in requested or "/" in requested:
            target = os.path.realpath(os.path.expanduser(requested))
        else:
            if not _SAFE_WORKSPACE_RE.match(requested):
                raise PiCoderError("Invalid workspace name.")
            target = os.path.realpath(os.path.join(root_real, requested))
        if target == root_real or not _is_within(root_real, target):
            raise PiCoderError("Only sandbox workspaces inside the Pi workspace root can be deleted.")
        if not os.path.isdir(target):
            raise PiCoderError("Workspace not found.")
        for state in self._runs.values():
            if state.status == "running" and os.path.realpath(state.workspace_path) == target:
                raise PiCoderError("Cannot delete a workspace while Pi is actively running in it.")
        ws_name = os.path.basename(target)
        shutil.rmtree(target)
        session_dir = os.path.join(self.sessions_dir, hashlib.sha256(target.encode("utf-8")).hexdigest()[:16])
        if os.path.isdir(session_dir):
            shutil.rmtree(session_dir, ignore_errors=True)
        removed_sessions = 0
        for sid in list(self._sessions.keys()):
            if os.path.realpath(self._sessions[sid].get("workspace_path") or "") == target:
                self._sessions.pop(sid, None)
                removed_sessions += 1
        if removed_sessions:
            self._persist_sessions()
        changed_bindings = False
        for cid in list(self._bindings.keys()):
            if os.path.realpath(self._bindings[cid].get("workspace_path") or "") == target:
                self._bindings.pop(cid, None)
                changed_bindings = True
        if changed_bindings:
            self._persist_bindings()
        return {"workspace": ws_name, "deleted_sessions": removed_sessions}

    def list_sessions(self) -> list[dict]:
        return sorted(self._sessions.values(), key=lambda item: item.get("updated_at", 0), reverse=True)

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
            permitted = [root for root in [root_real, *allowed_roots] if _is_within(root, target_real)]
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

    def resolve_capture_file(self, capture_id: str) -> str:
        cleaned = str(capture_id or "").strip()
        if not _SAFE_CAPTURE_RE.match(cleaned):
            raise PiCoderError("Invalid capture ID.")
        candidate = os.path.realpath(os.path.join(self.captures_dir, cleaned))
        captures_real = os.path.realpath(self.captures_dir)
        if not _is_within(captures_real, candidate) or not os.path.isfile(candidate):
            raise PiCoderError("Captured image not found.")
        return candidate

    def _register_tool_images(
        self,
        state: PiRunState,
        record: dict,
        tool_name: str,
        args: dict,
        result_obj,
        preview_text: str,
    ):
        """Attach workspace or captured raster images produced/read by a Pi tool call."""
        ws_real = os.path.realpath(state.workspace_path)
        found: list[dict] = []
        seen_keys: set[str] = set()

        def _add_workspace_image(raw_candidate: str):
            candidate = str(raw_candidate or "").strip().strip("\"'`.,;:()[]")
            if not candidate or not is_raster_image_path(candidate):
                return
            full = os.path.realpath(candidate) if os.path.isabs(candidate) else os.path.realpath(os.path.join(ws_real, candidate))
            if not _is_within(ws_real, full) or not os.path.isfile(full):
                return
            rel = os.path.relpath(full, ws_real).replace(os.sep, "/")
            key = f"ws:{rel}"
            if key in seen_keys:
                return
            seen_keys.add(key)
            found.append({
                "kind": "workspace",
                "workspace": state.workspace_path,
                "path": rel,
                "label": os.path.basename(rel),
            })
            if rel not in state.files_changed and tool_name in ("bash", "powershell", "write"):
                state.files_changed.append(rel)

        # 1. Explicit path argument (read / write / edit on an image)
        if isinstance(args, dict):
            _add_workspace_image(args.get("path") or args.get("file_path") or "")
            cmd = str(args.get("command") or "")
            for match in _IMAGE_PATH_RE.findall(cmd):
                _add_workspace_image(match)

        # 2. Image paths reported in tool stdout (e.g. "Screenshot saved to shot.png")
        for match in _IMAGE_PATH_RE.findall(preview_text or ""):
            _add_workspace_image(match)

        # 3. Inline base64 image blocks from Pi tool results (e.g. read on image outside/inside workspace)
        if not found:
            mime_to_ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif"}
            for mime, b64_data in _extract_image_blocks(result_obj):
                if len(state.images) >= _MAX_CAPTURES_PER_RUN:
                    break
                ext = mime_to_ext.get(mime, "png")
                try:
                    raw_bytes = base64.b64decode(b64_data, validate=False)
                except Exception:
                    continue
                if not raw_bytes or len(raw_bytes) > _MAX_CAPTURE_BYTES:
                    continue
                capture_name = f"{state.run_id}_{len(state.images) + 1}.{ext}"
                dest_path = os.path.join(self.captures_dir, capture_name)
                try:
                    with open(dest_path, "wb") as handle:
                        handle.write(raw_bytes)
                except OSError:
                    continue
                found.append({
                    "kind": "capture",
                    "capture": capture_name,
                    "label": capture_name,
                })

        if found:
            record["images"] = found
            existing_keys = {
                f"ws:{img.get('path')}" if img.get("kind") == "workspace" else f"cap:{img.get('capture')}"
                for img in state.images
            }
            for img in found:
                key = f"ws:{img.get('path')}" if img.get("kind") == "workspace" else f"cap:{img.get('capture')}"
                if key not in existing_keys:
                    existing_keys.add(key)
                    state.images.append(img)

    def list_workspace_files(
        self,
        workspace: str,
        configured_root: str = "",
        allowed_paths_raw: str = "",
        max_files: int = 2000,
    ) -> dict:
        ws_name, ws_real = self.resolve_workspace(
            workspace,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=False,
        )
        files = []
        dirs = []
        skipped_dirs = []
        truncated = False
        for current_root, dirnames, filenames in os.walk(ws_real):
            # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
            rel_root = os.path.relpath(current_root, ws_real).replace(os.sep, "/")
            kept = []
            for name in sorted(dirnames):
                rel_dir = name if rel_root == "." else f"{rel_root}/{name}"
                if name.startswith("."):
                    continue
                if name in _IGNORED_DIRS:
                    skipped_dirs.append(rel_dir)
                    continue
                kept.append(name)
                dirs.append(rel_dir)
            dirnames[:] = kept
            for filename in sorted(filenames):
                if filename.startswith("."):
                    continue
                full_path = os.path.join(current_root, filename)
                real_file = os.path.realpath(full_path)
                if not _is_within(ws_real, real_file) or not os.path.isfile(real_file):
                    continue
                rel = os.path.relpath(full_path, ws_real).replace(os.sep, "/")
                try:
                    stat_res = os.stat(real_file)
                    size = stat_res.st_size
                    mtime = stat_res.st_mtime
                except OSError:
                    size = 0
                    mtime = 0
                files.append({"path": rel, "size": size, "mtime": mtime})
                if len(files) >= max_files:
                    truncated = True
                    break
            if truncated:
                break
        return {
            "workspace": ws_name,
            "workspace_path": ws_real,
            "files": files,
            "dirs": dirs,
            "skipped_dirs": skipped_dirs,
            "truncated": truncated,
        }

    def build_workspace_zip(
        self,
        workspace: str,
        configured_root: str = "",
        allowed_paths_raw: str = "",
        max_bytes: int = 25 * 1024 * 1024,
        max_files: int = 500,
    ) -> tuple[str, bytes]:
        ws_name, ws_real = self.resolve_workspace(
            workspace,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=False,
        )
        buf = io.BytesIO()
        total_bytes = 0
        count = 0
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for current_root, dirnames, filenames in os.walk(ws_real):
                dirnames[:] = sorted(
                    name for name in dirnames if name not in _IGNORED_DIRS and not name.startswith(".")
                )
                for filename in sorted(filenames):
                    if filename.startswith("."):
                        continue
                    full_path = os.path.join(current_root, filename)
                    real_file = os.path.realpath(full_path)
                    if not _is_within(ws_real, real_file) or not os.path.isfile(real_file):
                        continue
                    try:
                        file_size = os.path.getsize(real_file)
                    except OSError:
                        continue
                    if count >= max_files or (total_bytes + file_size) > max_bytes:
                        continue
                    rel = os.path.relpath(full_path, ws_real).replace(os.sep, "/")
                    archive.write(real_file, arcname=rel)
                    total_bytes += file_size
                    count += 1
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", ws_name).strip("_") or "workspace"
        return f"{safe_name}.zip", buf.getvalue()

    # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 21:40 +08:00 harness:Claude
    # ---- file management from the Pi page explorer
    def _project_entry(self, workspace: str, rel_path: str, configured_root: str, allowed_paths_raw: str) -> tuple[str, str]:
        """-> (workspace real path, entry path). The entry is joined lexically so a symlink is handled
        as the link itself; only its parent folder is resolved and must stay inside the workspace."""
        _, ws_real = self.resolve_workspace(
            workspace, configured_root=configured_root, allowed_paths_raw=allowed_paths_raw, create_if_named=False,
        )
        cleaned = str(rel_path or "").replace("\\", "/").strip().strip("/")
        entry = os.path.normpath(os.path.join(ws_real, cleaned))
        if not cleaned or entry == ws_real or not _is_within(ws_real, entry) \
                or not _is_within(ws_real, os.path.realpath(os.path.dirname(entry))):
            raise PiCoderError(f"'{rel_path}' is not a path inside the project.")
        return ws_real, entry

    def delete_project_paths(self, workspace: str, paths: list, configured_root: str = "", allowed_paths_raw: str = "") -> dict:
        if not isinstance(paths, list) or not paths:
            raise PiCoderError("Choose files or folders to delete.")
        deleted = []
        for rel_path in paths[:_MAX_FILE_OPS]:
            _, entry = self._project_entry(workspace, rel_path, configured_root, allowed_paths_raw)
            if os.path.islink(entry) or os.path.isfile(entry):
                os.remove(entry)
            elif os.path.isdir(entry):
                shutil.rmtree(entry)
            else:
                continue  # already gone, e.g. inside a folder deleted earlier in this list
            deleted.append(str(rel_path))
        return {"deleted": deleted}

    def move_project_path(self, workspace: str, old_path: str, new_path: str, configured_root: str = "", allowed_paths_raw: str = "") -> dict:
        ws_real, source = self._project_entry(workspace, old_path, configured_root, allowed_paths_raw)
        _, target = self._project_entry(workspace, new_path, configured_root, allowed_paths_raw)
        if not os.path.lexists(source):
            raise PiCoderError(f"'{old_path}' no longer exists.")
        if os.path.lexists(target):
            raise PiCoderError(f"'{new_path}' already exists.")
        if _is_within(source, target):
            raise PiCoderError("A folder cannot be moved into itself.")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.move(source, target)
        return {"path": os.path.relpath(target, ws_real).replace(os.sep, "/")}

    def create_project_entry(self, workspace: str, rel_path: str, folder: bool, configured_root: str = "", allowed_paths_raw: str = "") -> dict:
        ws_real, entry = self._project_entry(workspace, rel_path, configured_root, allowed_paths_raw)
        if os.path.lexists(entry):
            raise PiCoderError(f"'{rel_path}' already exists.")
        os.makedirs(entry if folder else os.path.dirname(entry), exist_ok=True)
        if not folder:
            open(entry, "x").close()
        return {"path": os.path.relpath(entry, ws_real).replace(os.sep, "/")}

    def upload_project_file(self, workspace: str, rel_path: str, content_b64: str, overwrite: bool,
                            configured_root: str = "", allowed_paths_raw: str = "") -> dict:
        ws_real, entry = self._project_entry(workspace, rel_path, configured_root, allowed_paths_raw)
        if not isinstance(content_b64, str) or len(content_b64) > 4 * ((_MAX_UPLOAD_BYTES + 2) // 3):
            raise PiCoderError(f"Uploads are limited to {_MAX_UPLOAD_BYTES // (1024 * 1024)} MiB per file.")
        try:
            content = base64.b64decode(content_b64, validate=True)
        except ValueError as error:
            raise PiCoderError("The upload could not be decoded.") from error
        if os.path.isdir(entry) or os.path.islink(entry) or (os.path.exists(entry) and not overwrite):
            raise PiCoderError(f"'{rel_path}' already exists.")
        os.makedirs(os.path.dirname(entry), exist_ok=True)
        with open(entry, "wb") as handle:
            handle.write(content)
        return {"path": os.path.relpath(entry, ws_real).replace(os.sep, "/"), "size": len(content)}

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

    def workspace_summaries(self, configured_root: str = "", allowed_paths_raw: str = "") -> list[dict]:
        """Workspaces as projects: run/session counts and last activity, most recently active first."""
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
        items = self.list_workspaces(configured_root, allowed_paths_raw)
        by_path = {os.path.realpath(item["path"]): item for item in items}
        for item in items:
            try:
                modified = os.stat(item["path"]).st_mtime
            except OSError:
                modified = 0
            item.update({"running": 0, "runs": 0, "sessions": 0, "last_task": "", "last_activity": modified})

        def _touch(path: str, stamp, task: str = ""):
            item = by_path.get(os.path.realpath(path or "")) if path else None
            if item is None:
                return None
            stamp = float(stamp or 0)
            if stamp > item["last_activity"]:
                item["last_activity"] = stamp
                if task:
                    item["last_task"] = task[:160]
            elif task and not item["last_task"]:
                item["last_task"] = task[:160]
            return item

        for entry in self._history:
            item = _touch(entry.get("workspace_path"), entry.get("ended_at") or entry.get("started_at"), str(entry.get("task") or ""))
            if item is not None:
                item["runs"] += 1
        for session in self._sessions.values():
            item = _touch(session.get("workspace_path"), session.get("updated_at"))
            if item is not None:
                item["sessions"] += 1
        for state in self._runs.values():
            # started_at, not now: a ticking value would change the list on every poll
            item = _touch(state.workspace_path, state.started_at, state.task)
            if item is not None and state.status == "running":
                item["running"] += 1
                item["runs"] += 1
        return sorted(items, key=lambda item: (-item["running"], -item["last_activity"], item["name"].lower()))

    def create_workspace(self, name: str, configured_root: str = "") -> dict:
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
        requested = str(name or "").strip()
        if not _SAFE_WORKSPACE_RE.match(requested):
            raise PiCoderError("Project name must be 1-64 chars: letters, digits, '.', '_' or '-'.")
        root_real = self.workspace_root(configured_root)
        target = os.path.realpath(os.path.join(root_real, requested))
        if not _is_within(root_real, target) or target == root_real:
            raise PiCoderError("Project name escapes the workspace root.")
        existed = os.path.isdir(target)
        os.makedirs(target, exist_ok=True)
        return {"name": requested, "path": target, "scope": "sandbox", "existed": existed}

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
        enable_vision: bool = True,
        target_agent_dir: str = "",
        max_output_tokens: int | None = None,
        temperature: float | None = None,
        enable_thinking: bool | None = None,
        reasoning_effort=None,
        custom_fields: dict | None = None,
        omit_chat_template_kwargs: bool = False,
    ) -> str:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-17 18:55 +08:00 harness:Antigravity
        base_url = api_url.rstrip("/")
        if base_url.endswith("/chat/completions"):
            base_url = base_url[: -len("/chat/completions")]

        ctx = max(8192, int(context_window or 131072))
        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 22:10 +08:00 harness:Claude
        # Pi always sends max_completion_tokens (maxTokens clamped to the context left). Chat sends none
        # for a "default" output limit, so let that fill the context instead of a 32k cap that cut off long thinking.
        max_tokens = max_output_tokens if isinstance(max_output_tokens, int) and max_output_tokens > 0 else ctx
        resolved_key = api_key if api_key else "openlumara-local"

        standard_effort = (
            isinstance(reasoning_effort, str)
            and reasoning_effort.lower() in (_VALID_THINKING - {"off"})
        )
        supports_reasoning_effort = bool(enable_reasoning and standard_effort)

        # Mirror core/api.py merge precedence: custom_fields base, with resolved model controls taking precedence.
        sampling_params = {}
        custom_reasoning_effort = None
        if isinstance(custom_fields, dict):
            for field_key, field_val in custom_fields.items():
                if field_key in ("tools", "model", "messages", "stream"):
                    continue
                if field_key == "reasoning_effort":
                    custom_reasoning_effort = field_val
                    continue
                sampling_params[field_key] = field_val

        # custom fields win over the model's temperature in core/api.py too
        if temperature is not None and "temperature" not in sampling_params:
            sampling_params["temperature"] = float(temperature)

        if enable_thinking is not None and not omit_chat_template_kwargs:
            existing_kwargs = sampling_params.get("chat_template_kwargs")
            merged_kwargs = dict(existing_kwargs) if isinstance(existing_kwargs, dict) else {}
            merged_kwargs["enable_thinking"] = bool(enable_thinking)
            sampling_params["chat_template_kwargs"] = merged_kwargs
        elif omit_chat_template_kwargs:
            sampling_params.pop("chat_template_kwargs", None)

        if enable_reasoning and reasoning_effort not in (None, "", "default"):
            # Explicit samplingParams.reasoning_effort guarantees exact wire value (including xhigh/max/numeric budgets).
            sampling_params["reasoning_effort"] = reasoning_effort
        elif enable_reasoning and custom_reasoning_effort not in (None, "", "default"):
            sampling_params["reasoning_effort"] = custom_reasoning_effort

        model_def = {
            "id": model_id,
            "name": model_id,
            "reasoning": bool(enable_reasoning),
            "input": ["text", "image"] if enable_vision else ["text"],
            "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
            "contextWindow": ctx,
            "maxTokens": max_tokens,
        }
        if enable_reasoning:
            # Pi only keeps xhigh and max unclamped when explicitly mapped to strings in thinkingLevelMap.
            model_def["thinkingLevelMap"] = {
                "minimal": "minimal",
                "low": "low",
                "medium": "medium",
                "high": "high",
                "xhigh": "xhigh",
                "max": "max",
            }
        if sampling_params:
            model_def["samplingParams"] = sampling_params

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
                        "supportsReasoningEffort": supports_reasoning_effort,
                        "supportsUsageInStreaming": True,
                        "maxTokensField": "max_completion_tokens",
                    },
                    "models": [model_def],
                }
            }
        }
        dest_dir = target_agent_dir or self.agent_dir
        os.makedirs(dest_dir, exist_ok=True)
        models_file = os.path.join(dest_dir, "models.json")
        _atomic_write_json(models_file, payload)
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-18 18:32 +08:00 harness:Antigravity
        try:
            os.chmod(models_file, 0o600)
        except OSError:
            pass
        return models_file

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 18:40 +08:00 harness:Claude
    def extension_installed(self, source: str, folder: str) -> bool:
        settings = self._load_json(os.path.join(self.extensions_dir, "settings.json"), {})
        return source in settings.get("packages", []) and os.path.isdir(os.path.join(self.extensions_dir, folder))

    async def _ensure_extensions(self, raw: str, pi_bin: str, pi_bin_dirs: list[str]) -> list[str]:
        """Install listed extensions that are missing; returns every listed extension's folder."""
        folders = parse_extensions(raw)
        async with self._extension_lock:
            for source, folder in folders.items():
                if not self.extension_installed(source, folder):
                    await self._install_extension(source, pi_bin, pi_bin_dirs)
        return [os.path.join(self.extensions_dir, folder) for folder in folders.values()]

    async def _install_extension(self, source: str, pi_bin: str, pi_bin_dirs: list[str]):
        os.makedirs(self.extensions_dir, exist_ok=True)
        env = {
            **os.environ,
            "PATH": os.pathsep.join([*pi_bin_dirs, os.environ.get("PATH", "")]),
            "PI_CODING_AGENT_DIR": self.extensions_dir,
            "PI_TELEMETRY": "0",
            "GIT_TERMINAL_PROMPT": "0",
            # npm packages may otherwise run their own scripts while installing
            "npm_config_ignore_scripts": "true",
        }
        env.pop("PI_OFFLINE", None)
        spawn_kwargs = {"start_new_session": True} if os.name == "posix" else {}
        proc = await asyncio.create_subprocess_exec(
            pi_bin, "install", source, cwd=self.extensions_dir, env=env, stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **spawn_kwargs,
        )
        try:
            output, _ = await asyncio.wait_for(proc.communicate(), timeout=_EXTENSION_INSTALL_TIMEOUT)
        except asyncio.TimeoutError:
            raise PiCoderError(f"Installing extension {source} took too long.") from None
        finally:
            await self._terminate_process(proc)
        if proc.returncode != 0:
            reason = output.decode("utf-8", errors="replace").strip()[-400:]
            raise PiCoderError(f"Could not install extension {source}: {reason}")

    def active_count(self) -> int:
        return sum(1 for state in self._runs.values() if state.status == "running")

    def _probe_binaries_cached(self, configured_pi: str = "") -> tuple[bool, str, str, str]:
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 11:02 +08:00 harness:Antigravity
        now = time.monotonic()
        cached = self._bin_probe_cache.get(configured_pi)
        if cached and (now - cached[0]) < 60.0:
            return cached[1], cached[2], cached[3], cached[4]
        pi_ok = True
        pi_path = ""
        pi_dirs = []
        pi_error = ""
        try:
            pi_path, pi_dirs = find_pi_binary(configured_pi)
        except PiCoderError as error:
            pi_ok = False
            pi_error = str(error)
        agent_browser_path, _ = find_agent_browser_binary(pi_dirs)
        self._bin_probe_cache[configured_pi] = (now, pi_ok, pi_path, pi_error, agent_browser_path)
        return pi_ok, pi_path, pi_error, agent_browser_path

    def status_snapshot(
        self,
        configured_pi: str = "",
        configured_root: str = "",
        allowed_paths_raw: str = "",
        chat_id: str = "",
        include_detail: bool = True,
    ) -> dict:
        pi_ok, pi_path, pi_error, agent_browser_path = self._probe_binaries_cached(configured_pi)

        active_states = [state for state in self._runs.values() if state.status == "running"]
        active_states.sort(key=lambda item: item.started_at, reverse=True)
        active = [state.summary_dict() for state in active_states]
        cleaned_chat = str(chat_id or "").strip()
        preferred_active = next(
            (state for state in active_states if cleaned_chat and state.chat_id == cleaned_chat),
            active_states[0] if active_states else None,
        )
        active_detail = preferred_active.detail_dict() if (include_detail and preferred_active) else None

        recent = []
        seen = {item["run_id"] for item in active}
        for entry in self._history:
            run_id = entry.get("run_id")
            if run_id and run_id not in seen:
                seen.add(run_id)
                recent.append({
                    "run_id": run_id,
                    "chat_id": entry.get("chat_id", ""),
                    "status": entry.get("status", "done"),
                    "task": str(entry.get("task", ""))[:240],
                    "workspace": entry.get("workspace", ""),
                    "workspace_path": entry.get("workspace_path", ""),
                    "model": entry.get("model", ""),
                    "session_id": entry.get("session_id", ""),
                    "continued_session": bool(entry.get("continued_session", False)),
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
            "agent_browser_available": bool(agent_browser_path),
            "agent_browser_binary": agent_browser_path,
            "chat_id": str(chat_id or ""),
            "binding": self.get_chat_binding(chat_id),
            "active": active,
            "active_detail": active_detail,
            "recent": recent[:20],
            "sessions": self.list_sessions()[:30],
            "workspaces": self.workspace_summaries(configured_root, allowed_paths_raw),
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
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-13 19:26 +08:00 harness:Antigravity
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
            await asyncio.shield(asyncio.wait_for(proc.wait(), timeout=1.5))
            return
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass
        if proc.returncode is None:
            try:
                if os.name == "posix":
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
            except OSError:
                try:
                    proc.kill()
                except OSError:
                    pass
            try:
                await asyncio.shield(asyncio.wait_for(proc.wait(), timeout=1.0))
            except Exception:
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

    async def cancel_runs_for_chat(self, chat_id: str) -> list[str]:
        target = str(chat_id or "").strip()
        if not target:
            return []
        matching_ids = [
            run_id
            for run_id, state in list(self._runs.items())
            if state.status == "running" and state.chat_id == target
        ]
        cancelled_ids = []
        for run_id in matching_ids:
            if await self.cancel_run(run_id):
                cancelled_ids.append(run_id)
        return cancelled_ids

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

    def _apply_jsonl_event(
        self,
        state: PiRunState,
        event: dict,
        active_tools: dict,
        stream_blocks: dict,
        toolcall_bytes: dict | None = None,
    ):
        event_type = event.get("type")
        if event_type == "session":
            session_id = str(event.get("id") or "").strip()
            if session_id:
                state.session_id = session_id
                self._record_session_and_binding(state)
            return

        if event_type == "turn_start":
            state.turns += 1
            stream_blocks.clear()
            if toolcall_bytes is not None:
                toolcall_bytes.clear()
            return

        if event_type == "message_update":
            usage = event.get("usage")
            if isinstance(usage, dict) and usage.get("totalTokens"):
                state.usage = usage
            sub = event.get("assistantMessageEvent")
            if isinstance(sub, dict):
                sub_type = sub.get("type")
                try:
                    idx = int(sub.get("contentIndex", 0))
                except (TypeError, ValueError):
                    idx = 0
                if sub_type == "thinking_delta":
                    delta = str(sub.get("delta") or "")
                    if not state.current_tool or state.current_tool == "thinking":
                        state.current_tool = "thinking"
                    if delta:
                        state.thinking_text = (state.thinking_text + delta)[-_MAX_THINKING_CHARS:]
                        # Append to current trailing thinking block in chronological terminal log.
                        if state.stream_log and state.stream_log[-1].get("kind") == "thinking":
                            prev_text = state.stream_log[-1].get("text", "")
                            state.stream_log[-1]["text"] = (prev_text + delta)[-_MAX_THINKING_CHARS:]
                        else:
                            state.stream_log.append({
                                "id": f"think-{state.turns}-{len(state.stream_log)}",
                                "kind": "thinking",
                                "text": delta[-_MAX_THINKING_CHARS:],
                            })
                        tail = state.thinking_text.strip().splitlines()
                        if tail:
                            state.last_line = tail[-1][:140]
                elif sub_type == "text_delta":
                    if state.current_tool == "thinking":
                        state.current_tool = ""
                    delta = str(sub.get("delta") or "")
                    stream_blocks[idx] = stream_blocks.get(idx, "") + delta
                    state.live_text = "".join(stream_blocks[key] for key in sorted(stream_blocks))
                    if delta:
                        if state.stream_log and state.stream_log[-1].get("kind") == "text":
                            prev_text = state.stream_log[-1].get("text", "")
                            state.stream_log[-1]["text"] = (prev_text + delta)[-6000:]
                        else:
                            state.stream_log.append({
                                "id": f"text-{state.turns}-{len(state.stream_log)}",
                                "kind": "text",
                                "text": delta[-6000:],
                            })
                    tail = state.live_text.strip().splitlines()
                    if tail:
                        state.last_line = tail[-1][:140]
                elif sub_type == "text_end":
                    if state.current_tool == "thinking":
                        state.current_tool = ""
                    final_text = str(sub.get("content") or "")
                    stream_blocks[idx] = final_text
                    state.live_text = "".join(stream_blocks[key] for key in sorted(stream_blocks))
                    if final_text and state.stream_log and state.stream_log[-1].get("kind") == "text":
                        state.stream_log[-1]["text"] = final_text[-6000:]
                elif sub_type in ("toolcall_start", "toolcall_delta"):
                    # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-20 18:48 +08:00 harness:Antigravity
                    if state.current_tool == "thinking":
                        state.current_tool = ""
                    partial = sub.get("partial")
                    tc_name = ""
                    tc_path = ""
                    if isinstance(partial, dict):
                        content_list = partial.get("content")
                        if isinstance(content_list, list) and 0 <= idx < len(content_list):
                            block = content_list[idx]
                            if isinstance(block, dict):
                                tc_name = str(block.get("name") or "")
                                tc_args = block.get("arguments")
                                if isinstance(tc_args, dict):
                                    tc_path = str(tc_args.get("path") or tc_args.get("file_path") or tc_args.get("command") or "")
                    delta_len = len(str(sub.get("delta") or ""))
                    stream_key = f"tc-{state.turns}-{idx}"
                    tc_store = toolcall_bytes if toolcall_bytes is not None else active_tools
                    prev_bytes = int(tc_store.get(stream_key) or 0) + delta_len
                    tc_store[stream_key] = prev_bytes
                    label = tc_name or "tool"
                    if tc_path:
                        tc_path = _normalize_workspace_relpath(state.workspace_path, tc_path) if label in ("read", "edit", "write") else tc_path.splitlines()[0][:60]
                        label = f"{label} {tc_path}"
                    kb_str = f"{prev_bytes / 1024:.1f} KB" if prev_bytes >= 1024 else f"{prev_bytes} B"
                    status_line = f"Streaming {label} ({kb_str})…"
                    state.current_tool = status_line[:80]
                    state.last_line = status_line[:140]
                    if state.stream_log and state.stream_log[-1].get("id") == stream_key:
                        state.stream_log[-1]["summary"] = f"{tc_path} ({kb_str} streaming…)" if tc_path else f"({kb_str} streaming…)"
                        if tc_name:
                            state.stream_log[-1]["tool"] = tc_name
                    else:
                        state.stream_log.append({
                            "id": stream_key,
                            "kind": "tool",
                            "tool": tc_name or "tool",
                            "summary": f"{tc_path} ({kb_str} streaming…)" if tc_path else f"({kb_str} streaming…)",
                            "status": "running",
                            "is_error": False,
                            "duration_ms": None,
                            "output_preview": "",
                            "patch": None,
                            "images": [],
                        })
                elif sub_type == "toolcall_end":
                    stream_key = f"tc-{state.turns}-{idx}"
                    if toolcall_bytes is not None:
                        toolcall_bytes.pop(stream_key, None)
                    state.stream_log = [entry for entry in state.stream_log if entry.get("id") != stream_key]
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
            summary = _summarize_tool_args(tool_name, args, state.workspace_path)
            state.current_tool = f"{tool_name}: {summary}" if summary else tool_name
            state.last_line = state.current_tool[:140]
            record = {
                "id": call_id,
                "kind": "tool",
                "tool": tool_name,
                "summary": summary,
                "status": "running",
                "is_error": False,
                "duration_ms": None,
                "output_preview": "",
                "patch": _extract_tool_patch(tool_name, args),
                "images": [],
                "_args": args,
            }
            active_tools[call_id] = record
            state.tool_events.append(record)
            state.stream_log.append(record)
            if len(state.tool_events) > _MAX_TOOL_EVENTS:
                state.tool_events = state.tool_events[-_MAX_TOOL_EVENTS:]
            if len(state.stream_log) > _MAX_TOOL_EVENTS * 2:
                state.stream_log = state.stream_log[-_MAX_TOOL_EVENTS * 2:]
            if tool_name in ("write", "edit"):
                changed_path = _normalize_workspace_relpath(
                    state.workspace_path, args.get("path") or args.get("file_path") or ""
                )
                if changed_path and changed_path not in state.files_changed:
                    state.files_changed.append(changed_path)
            return

        if event_type == "tool_execution_update":
            call_id = str(event.get("toolCallId") or "")
            record = active_tools.get(call_id)
            if record is not None:
                preview = _extract_result_text(event.get("partialResult"))
                if preview:
                    record["output_preview"] = preview[-_MAX_PREVIEW_CHARS:]
                    tail = preview.strip().splitlines()
                    if tail:
                        state.last_line = tail[-1][:140]
            return

        if event_type == "tool_execution_end":
            call_id = str(event.get("toolCallId") or "")
            is_error = bool(event.get("isError"))
            duration_ms = event.get("durationMs")
            result_obj = event.get("result")
            preview = _extract_result_text(result_obj)
            record = active_tools.get(call_id)
            if record is not None:
                record["status"] = "error" if is_error else "done"
                record["is_error"] = is_error
                if isinstance(duration_ms, (int, float)):
                    record["duration_ms"] = int(round(duration_ms))
                if preview:
                    record["output_preview"] = preview[:_MAX_PREVIEW_CHARS]
                if isinstance(result_obj, dict) and isinstance(result_obj.get("details"), dict):
                    details = result_obj["details"]
                    diff_text = str(details.get("diff") or details.get("patch") or "").strip()
                    if diff_text:
                        record["patch"] = {
                            "kind": "diff",
                            "diff": diff_text[:2800],
                        }
                saved_args = record.pop("_args", {})
                self._register_tool_images(state, record, record.get("tool", ""), saved_args, result_obj, preview)
            state.current_tool = ""

    async def run_task(
        self,
        *,
        task: str,
        workspace: str = "",
        session_id: str = "",
        new_session: bool = False,
        chat_id: str = "",
        read_only: bool = False,
        configured_pi: str = "",
        configured_root: str = "",
        allowed_paths_raw: str = "",
        allow_bash: bool = True,
        enable_vision: bool = True,
        provider_override: str = "",
        model_override: str = "",
        thinking_level: str = "auto",
        timeout_seconds: int = 1800,
        max_concurrent: int = 2,
        extensions_raw: str = "",
        llm_target: dict | None = None,
        run_id: str = "",
    ) -> dict:
        prompt = (task or "").strip()
        if not prompt:
            raise PiCoderError("Task description is required.")

        pi_bin, pi_bin_dirs = find_pi_binary(configured_pi)
        # extension code is not bound by Pi's tool list, so restricted runs never load it
        extension_paths = []
        if allow_bash and not read_only:
            extension_paths = await self._ensure_extensions(extensions_raw, pi_bin, pi_bin_dirs)

        if self.active_count() >= max(1, int(max_concurrent or 2)):
            raise PiCoderError("Too many concurrent Pi Coder tasks running. Wait or cancel one first.")

        cleaned_chat = str(chat_id or "").strip()
        cleaned_session = (session_id or "").strip()
        requested_ws = (workspace or "").strip()

        if cleaned_session and not _SAFE_SESSION_RE.match(cleaned_session):
            raise PiCoderError("Invalid session_id format.")

        # Resolve automatic chat-session continuity.
        binding = None if new_session else self.get_chat_binding(cleaned_chat)
        continued_session = False

        if new_session:
            cleaned_session = ""
        elif cleaned_session:
            known = self._sessions.get(cleaned_session)
            if known and not requested_ws:
                requested_ws = known.get("workspace_path") or known.get("workspace") or ""
            continued_session = bool(known)
        elif binding:
            bound_ws = binding.get("workspace") or ""
            bound_ws_path = binding.get("workspace_path") or ""
            bound_sid = binding.get("session_id") or ""
            if not requested_ws:
                requested_ws = bound_ws_path or bound_ws
                if bound_sid:
                    cleaned_session = bound_sid
                    continued_session = True
            else:
                # Continue bound session if requested workspace matches the bound workspace.
                _, candidate_path = self.resolve_workspace(
                    requested_ws,
                    configured_root=configured_root,
                    allowed_paths_raw=allowed_paths_raw,
                    create_if_named=True,
                )
                if bound_sid and (requested_ws == bound_ws or candidate_path == bound_ws_path):
                    cleaned_session = bound_sid
                    continued_session = True

        agent_browser_bin, agent_browser_dir = find_agent_browser_binary(pi_bin_dirs)
        ws_name, ws_path = self.resolve_workspace(
            requested_ws,
            configured_root=configured_root,
            allowed_paths_raw=allowed_paths_raw,
            create_if_named=True,
        )

        raw_thinking = (thinking_level or "auto").strip().lower()
        if raw_thinking in ("", "auto"):
            target_thinking = str((llm_target or {}).get("thinking_level") or "off").strip().lower()
            thinking = target_thinking if target_thinking in _VALID_THINKING else "off"
            resolved_enable_thinking = (llm_target or {}).get("enable_thinking")
            resolved_reasoning_effort = (llm_target or {}).get("reasoning_effort")
        else:
            thinking = raw_thinking if raw_thinking in _VALID_THINKING else "off"
            resolved_enable_thinking = (thinking != "off")
            resolved_reasoning_effort = thinking if thinking != "off" else None

        env = os.environ.copy()
        path_parts = env.get("PATH", "").split(os.pathsep) if env.get("PATH") else []
        extra_dirs = list(pi_bin_dirs)
        if agent_browser_dir and agent_browser_dir not in extra_dirs:
            extra_dirs.append(agent_browser_dir)
        for extra_dir in reversed(extra_dirs):
            if extra_dir and extra_dir not in path_parts:
                path_parts.insert(0, extra_dir)
        env["PATH"] = os.pathsep.join(path_parts)
        env["PI_OFFLINE"] = "1"
        env["PI_TELEMETRY"] = "0"

        # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
        if not _SAFE_RUN_ID_RE.match(run_id or "") or run_id in self._runs:
            run_id = uuid.uuid4().hex[:10]
        provider_name = (provider_override or "").strip()
        model_name = (model_override or "").strip()
        run_agent_dir = ""

        if not provider_name:
            if not llm_target or not llm_target.get("api_url") or not (model_name or llm_target.get("model")):
                raise PiCoderError("No active OpenLumara model/endpoint configured, and no provider_override set.")
            provider_name = "openlumara"
            model_name = model_name or llm_target["model"]
            run_agent_dir = os.path.join(self.agent_dir, f"run_{run_id}")
            self.write_isolated_models_json(
                api_url=llm_target["api_url"],
                api_key=llm_target.get("api_key") or "",
                model_id=model_name,
                context_window=int(llm_target.get("context_window") or 131072),
                use_developer_role=bool(llm_target.get("use_developer_role", False)),
                enable_reasoning=(thinking != "off"),
                enable_vision=bool(enable_vision),
                target_agent_dir=run_agent_dir,
                max_output_tokens=llm_target.get("max_output_tokens"),
                temperature=llm_target.get("temperature"),
                enable_thinking=resolved_enable_thinking,
                reasoning_effort=resolved_reasoning_effort,
                custom_fields=llm_target.get("custom_fields"),
                omit_chat_template_kwargs=bool(llm_target.get("omit_chat_template_kwargs", False)),
            )
            env["PI_CODING_AGENT_DIR"] = run_agent_dir
        else:
            if not model_name and llm_target:
                model_name = llm_target.get("model") or ""

        if extension_paths:
            # Pi's default tools plus these; a plain list would hide tools the extensions add
            tools_list = "+grep,+find,+ls"
        elif read_only:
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
        # first, so extensions that rebuild the prompt see the trimmed rule files
        workspace_root = self.workspace_root(configured_root)
        if _is_within(workspace_root, ws_path):
            env["PI_CODER_WORKSPACE_ROOT"] = workspace_root
            cmd_args.extend(["--extension", _PROJECT_CONTEXT_EXTENSION])
        for extension_path in extension_paths:
            cmd_args.extend(["--extension", extension_path])
        if provider_name and model_name:
            cmd_args.extend(["--provider", provider_name, "--model", model_name])
        elif model_name:
            cmd_args.extend(["--model", model_name])
        if cleaned_session:
            cmd_args.extend(["--session-id", cleaned_session])
        extra_prompts = []
        if not read_only:
            extra_prompts.append(
                "Work autonomously end-to-end: plan, implement, verify/test, and fix issues in this single run "
                "before replying with a concise summary of what you built and verified."
            )
        if agent_browser_bin and allow_bash and not read_only:
            extra_prompts.append(
                "Headless browser automation is available via the 'agent-browser' CLI in bash "
                "(open <url>, snapshot -i, click @e1, screenshot <file.png>, console, errors, close; "
                "run 'agent-browser skills get core' for full usage). Save screenshots inside the workspace "
                "so they render inline for the user, always run 'agent-browser close' when done, and stop any "
                "background server by its saved PID (kill $PID) rather than 'pkill -f'."
            )
        if extension_paths:
            names = ", ".join(os.path.basename(path) for path in extension_paths)
            extra_prompts.append(f"Pi extensions loaded in this run: {names}. The user manages them in settings; 'pi list' does not show them.")
        if extension_paths and run_agent_dir:
            # an extension that replaces the system prompt drops appended text but keeps AGENTS.md
            with open(os.path.join(run_agent_dir, "AGENTS.md"), "w", encoding="utf-8") as handle:
                handle.write("\n".join(extra_prompts))
        elif extra_prompts:
            cmd_args.extend(["--append-system-prompt", "\n".join(extra_prompts)])

        cmd_args.extend(["--", prompt])

        state = PiRunState(
            run_id=run_id,
            chat_id=cleaned_chat,
            continued_session=continued_session,
            task=prompt,
            workspace_name=ws_name,
            workspace_path=ws_path,
            model=model_name,
            provider=provider_name,
            thinking_level=thinking,
            extensions=[os.path.basename(path) for path in extension_paths],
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

        try:
            proc = await asyncio.create_subprocess_exec(pi_bin, *cmd_args, **spawn_kwargs)
        except OSError as error:
            # -- AI GENERATED CODE (Claude Opus 5.5) :: 2026-12-21 08:20 +08:00 harness:Claude
            self._runs.pop(run_id, None)
            if run_agent_dir:
                shutil.rmtree(run_agent_dir, ignore_errors=True)
            raise PiCoderError(f"Could not start Pi: {error}") from error
        self._processes[run_id] = proc

        active_tools = {}
        stream_blocks = {}
        toolcall_bytes = {}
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
                        self._apply_jsonl_event(state, parsed, active_tools, stream_blocks, toolcall_bytes)
            if buffer:
                try:
                    parsed = json.loads(bytes(buffer).decode("utf-8", errors="replace"))
                    if isinstance(parsed, dict):
                        self._apply_jsonl_event(state, parsed, active_tools, stream_blocks, toolcall_bytes)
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

        raw_timeout = int(timeout_seconds) if timeout_seconds is not None else 1800
        timeout = None if raw_timeout <= 0 else max(60, min(7200, raw_timeout))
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
            state.error = "Cancelled by user."
            await self._terminate_process(proc)
            raise
        finally:
            if proc.returncode is None:
                await self._terminate_process(proc)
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

            if state.status != "cancelled":
                state.git_diff = await self._capture_git_diff(ws_path)
            self._save_history(state)
            self._runs.pop(run_id, None)
            if run_agent_dir:
                shutil.rmtree(run_agent_dir, ignore_errors=True)

        if state.status == "cancelled":
            raise PiCoderError(state.error or "Pi Coder run was cancelled.")
        if state.status == "error":
            err_msg = state.error or "Pi Coder failed."
            if state.files_changed or state.turns > 1:
                files_note = f"; files already written: {', '.join(state.files_changed[:12])}" if state.files_changed else ""
                err_msg = (
                    f"{err_msg} (workspace: {state.workspace_name}, session_id: {state.session_id}, "
                    f"turns completed: {state.turns}{files_note})"
                )
            raise PiCoderError(err_msg)

        final_summary = (state.assistant_text or state.live_text or "").strip()
        if len(final_summary) > 12000:
            final_summary = final_summary[:12000] + "\n...[truncated]"

        return {
            "run_id": state.run_id,
            "session_id": state.session_id,
            "continued_session": state.continued_session,
            "workspace": state.workspace_name,
            "workspace_path": state.workspace_path,
            "model": state.model,
            "elapsed_sec": state.elapsed_sec(),
            "turns": state.turns,
            "tool_count": len(state.tool_events),
            "files_changed": state.files_changed,
            "images": state.images,
            "git_diff": state.git_diff,
            "summary": final_summary or "(Pi completed with no text output.)",
        }
