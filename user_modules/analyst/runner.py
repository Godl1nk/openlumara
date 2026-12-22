# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 11:28 +08:00 harness:Antigravity
"""Sandboxed Python data analysis & math runner with resource caps, network blocking and plot capture."""

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DEFAULT_TIMEOUT_SEC = 15
MAX_OUTPUT_CHARS = 16000
MAX_PLOTS_PER_RUN = 6
MAX_PLOT_BYTES = 8 * 1024 * 1024
MAX_FILES_PER_RUN = 6
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_CODE_CHARS = 40000
EXPORT_MIMES = {
    "csv": "text/csv; charset=utf-8",
    "tsv": "text/tab-separated-values; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "txt": "text/plain; charset=utf-8",
    "md": "text/markdown; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "pdf": "application/pdf",
    "svg": "image/svg+xml; charset=utf-8",
}
DOC_IMPORTABLE_EXTS = {"csv", "tsv", "txt", "md", "xlsx", "docx", "pptx", "pdf"}

CHILD_HARNESS = r'''
import builtins
import io
import json
import math
import os
import pathlib
import sys
import traceback

try:
    import resource
except ImportError:
    resource = None

# openpyxl and python-pptx import urllib, http and socket. Opening a connection is refused below.
BLOCKED_ROOTS = {
    "requests", "aiohttp", "httpx", "websockets",
    "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc", "paramiko",
    "subprocess", "multiprocessing", "ctypes", "cffi", "pty", "termios", "fcntl",
    "_ctypes", "_posixsubprocess", "webbrowser", "antigravity", "venv", "pip", "ensurepip", "distutils", "setuptools",
}

class _SandboxImportBlocker:
    def find_spec(self, fullname, path=None, target=None):
        root = fullname.split(".", 1)[0]
        if root in BLOCKED_ROOTS:
            raise ImportError(f"Module '{root}' is disabled in the Analyst sandbox.")
        return None

def _apply_limits(timeout_sec, max_mem_mb):
    if resource is None:
        return
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (timeout_sec, timeout_sec + 1))
    except (OSError, ValueError):
        pass
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024 * 1024, 16 * 1024 * 1024))
    except (OSError, ValueError):
        pass
    try:
        # Cap writable data/heap rather than virtual address space so numpy/matplotlib shared libs load cleanly
        limit_bytes = max(256, int(max_mem_mb)) * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_DATA, (limit_bytes, limit_bytes))
    except (OSError, ValueError):
        pass

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 10:20 +08:00 harness:Claude
BLOCKED_EVENTS = (
    "socket.", "ctypes.", "subprocess.", "pty.", "webbrowser.", "os.system", "os.exec", "os.fork", "os.posix_spawn",
    "os.spawn", "os.startfile", "os.kill", "signal.pthread_kill",
)
READ_EVENTS = {"os.listdir", "os.scandir"}
WRITE_EVENTS = {
    "os.remove", "os.rename", "os.mkdir", "os.rmdir", "os.chmod", "os.chown", "os.link", "os.symlink", "os.truncate",
    "sqlite3.connect",
}
SYSTEM_READS = ("/usr/share", "/usr/lib", "/lib", "/lib64", "/etc/fonts", "/etc/localtime", "/etc/ld.so.cache", "/etc/mime.types", "/proc/cpuinfo")

def _readable_roots(work_root):
    candidates = [work_root, sys.prefix, sys.base_prefix, *(entry for entry in sys.path if entry), *SYSTEM_READS]
    return {os.path.realpath(entry) for entry in candidates if os.path.exists(entry)}

def _apply_landlock(work_root, readable):
    """Let the Linux kernel enforce the file, program and TCP limits, so C libraries are covered too."""
    if not sys.platform.startswith("linux"):
        return
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    create_ruleset, add_rule, restrict_self = 444, 445, 446
    version = libc.syscall(create_ruleset, None, 0, 1)
    if version < 1:
        return
    execute, write_file, read_file, read_dir, truncate = 1, 2, 4, 8, 1 << 14
    rights = (1 << 13) - 1
    if version >= 2:
        rights |= 1 << 13
    if version >= 3:
        rights |= truncate

    class Ruleset(ctypes.Structure):
        _fields_ = [("files", ctypes.c_uint64), ("tcp", ctypes.c_uint64), ("scopes", ctypes.c_uint64)]

    class PathRule(ctypes.Structure):
        _pack_ = 1
        _fields_ = [("rights", ctypes.c_uint64), ("directory", ctypes.c_int32)]

    ruleset = Ruleset(rights, 3 if version >= 4 else 0, 3 if version >= 6 else 0)
    size = 24 if version >= 6 else 16 if version >= 4 else 8
    ruleset_fd = libc.syscall(create_ruleset, ctypes.byref(ruleset), size, 0)
    if ruleset_fd < 0:
        raise OSError(ctypes.get_errno(), "Could not create the sandbox")
    grants = {root: read_file | read_dir for root in readable}
    grants[work_root] = rights & ~execute
    grants[os.devnull] = read_file | write_file
    for path, allowed in grants.items():
        if not os.path.isdir(path):
            allowed &= read_file | write_file | truncate
        path_fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        rule = PathRule(allowed, path_fd)
        failed = libc.syscall(add_rule, ruleset_fd, 1, ctypes.byref(rule), 0)
        os.close(path_fd)
        if failed:
            raise OSError(ctypes.get_errno(), f"Could not allow {path} in the sandbox")
    no_new_privileges = 38
    if libc.prctl(no_new_privileges, 1, 0, 0, 0) or libc.syscall(restrict_self, ruleset_fd, 0):
        raise OSError(ctypes.get_errno(), "Could not start the sandbox")
    os.close(ruleset_fd)

def _harden(work_dir):
    work_root = os.path.realpath(work_dir)
    readable = _readable_roots(work_root)
    _apply_landlock(work_root, readable)
    realpath, fsdecode, separator, devnull = os.path.realpath, os.fsdecode, os.sep, os.devnull
    write_flags = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

    def inside(path, roots):
        return any(path == root or path.startswith(root.rstrip(separator) + separator) for root in roots)

    def guard(event, args):
        if event.startswith(BLOCKED_EVENTS):
            raise PermissionError(f"'{event}' is disabled in the Analyst sandbox.")
        if event == "open":
            writing = bool((args[2] or 0) & write_flags)
        elif event in WRITE_EVENTS:
            writing = True
        elif event in READ_EVENTS:
            writing = False
        else:
            return
        paths = args[:2] if event in ("os.rename", "os.link") else args[:1]
        for raw in paths:
            if not isinstance(raw, (str, bytes, os.PathLike)) or raw in (devnull, ":memory:"):
                continue
            path = realpath(fsdecode(raw))
            if writing and not inside(path, (work_root,)):
                raise PermissionError("Writing outside the sandbox working directory is blocked.")
            if not writing and not inside(path, readable):
                raise PermissionError(f"Reading '{path}' is blocked in the Analyst sandbox.")

    # Unlike a patched open(), an audit hook also sees pathlib, io and os.open, and cannot be removed.
    sys.addaudithook(guard)

def main():
    work_dir = sys.argv[1]
    timeout_sec = int(sys.argv[2])
    max_mem_mb = int(sys.argv[3])
    code_path = pathlib.Path(work_dir) / "_script.py"
    out_dir = pathlib.Path(work_dir) / "outputs"
    out_dir.mkdir(exist_ok=True)
    os.chdir(work_dir)

    source = code_path.read_text(encoding="utf-8")
    _apply_limits(timeout_sec, max_mem_mb)

    # Only pre-import matplotlib when the script uses plotting (~10x faster for non-plot scripts)
    plt = None
    wants_plot = any(token in source for token in ("matplotlib", "plt", "save_plot", "pyplot"))
    if wants_plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except Exception:
            plt = None

    _harden(work_dir)
    for mod_name in list(sys.modules):
        if mod_name.split(".", 1)[0] in BLOCKED_ROOTS:
            sys.modules.pop(mod_name, None)

    sys.meta_path.insert(0, _SandboxImportBlocker())
    real_import = builtins.__import__
    def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and name.split(".", 1)[0] in BLOCKED_ROOTS:
            raise ImportError(f"Module '{name.split('.', 1)[0]}' is disabled in the Analyst sandbox.")
        return real_import(name, globals, locals, fromlist, level)
    builtins.__import__ = _safe_import

    saved_plots = []
    def save_plot(fig=None, name=""):
        if plt is None and fig is None:
            return
        idx = len(saved_plots) + 1
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in str(name or f"plot_{idx}.png")).strip("._-")
        if not safe.lower().endswith(".png"):
            safe = (safe or f"plot_{idx}") + ".png"
        target = out_dir / safe
        if fig is not None:
            fig.savefig(target, format="png", dpi=160, bbox_inches="tight", facecolor="#FFFFFF")
        else:
            plt.savefig(target, format="png", dpi=160, bbox_inches="tight", facecolor="#FFFFFF")
        saved_plots.append(safe)
        return str(target)

    os.environ["INPUT_DIR"] = str(pathlib.Path(work_dir) / "inputs")
    os.environ["OUTPUT_DIR"] = str(out_dir)

    namespace = {
        "__name__": "__main__",
        "INPUT_DIR": str(pathlib.Path(work_dir) / "inputs"),
        "OUTPUT_DIR": str(out_dir),
        "save_plot": save_plot,
        "math": math,
    }

    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    ok = True
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = stdout_buf, stderr_buf
    try:
        compiled = compile(source, "<analyst>", "exec")
        exec(compiled, namespace)
        if plt is not None:
            for fig_num in plt.get_fignums():
                fig = plt.figure(fig_num)
                if fig.get_axes():
                    save_plot(fig, f"figure_{fig_num}.png")
            plt.close("all")
    except BaseException:
        ok = False
        traceback.print_exc(file=stderr_buf)
    finally:
        sys.stdout, sys.stderr = old_out, old_err

    # Discover PNG plots and exported data files written into outputs/
    discovered = []
    seen = set()
    for folder in (out_dir, pathlib.Path(work_dir)):
        for png in sorted(folder.glob("*.png")):
            if png.name not in seen and png.is_file():
                seen.add(png.name)
                discovered.append(str(png))

    exported = []
    allowed_exts = {".csv", ".tsv", ".json", ".txt", ".md", ".xlsx", ".docx", ".pptx", ".pdf", ".svg"}
    for item in sorted(out_dir.iterdir()):
        if item.is_file() and item.suffix.lower() in allowed_exts and not item.name.startswith("_"):
            exported.append(str(item))

    summary = {
        "ok": ok,
        "stdout": stdout_buf.getvalue(),
        "stderr": stderr_buf.getvalue(),
        "plots": discovered[:6],
        "files": exported[:6],
    }
    (pathlib.Path(work_dir) / "_result.json").write_text(json.dumps(summary), encoding="utf-8")

if __name__ == "__main__":
    main()
'''


class AnalystError(ValueError):
    pass


def _clean_title(raw, code):
    if isinstance(raw, str) and raw.strip():
        cleaned = "".join(ch for ch in raw.strip() if unicodedata.category(ch) not in {"Cc", "Cf", "Cs"})
        if cleaned:
            return cleaned[:120]
    first_line = next((line.strip().lstrip("#").strip() for line in code.splitlines() if line.strip()), "")
    return (first_line or "Python Analysis")[:80]


def _parse_doc_ids(raw):
    if not raw:
        return []
    if isinstance(raw, str):
        parts = [part.strip() for part in re.split(r"[\s,;]+", raw) if part.strip()]
    elif isinstance(raw, list):
        parts = [str(item).strip() for item in raw if str(item).strip()]
    else:
        return []
    return [doc_id for doc_id in parts if re.fullmatch(r"[a-f0-9]{32}", doc_id)][:8]


class AnalystRunner:
    def __init__(self, data_root, timeout_sec=DEFAULT_TIMEOUT_SEC, max_mem_mb=1024):
        self.data_root = Path(data_root)
        self.store_dir = self.data_root / "analyst"
        self.store_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = self.store_dir / "analyst.sqlite3"
        self.timeout_sec = max(3, min(60, int(timeout_sec or DEFAULT_TIMEOUT_SEC)))
        self.max_mem_mb = max(256, min(4096, int(max_mem_mb or 1024)))
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    code TEXT NOT NULL,
                    ok INTEGER NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    stdout TEXT NOT NULL,
                    stderr TEXT NOT NULL,
                    attached_docs TEXT NOT NULL DEFAULT '',
                    created REAL NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS plots (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    content BLOB NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS output_files (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    mime TEXT NOT NULL,
                    content BLOB NOT NULL
                )
            """)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _stage_documents(self, inputs_dir, doc_ids):
        staged = []
        if not doc_ids:
            return staged
        docs_db = self.data_root / "documents" / "library.sqlite3"
        if not docs_db.is_file():
            return staged
        with closing(sqlite3.connect(f"file:{docs_db}?mode=ro", uri=True, timeout=3)) as doc_conn:
            doc_conn.row_factory = sqlite3.Row
            total_staged = 0
            for doc_id in doc_ids:
                row = doc_conn.execute(
                    "SELECT id, name, content FROM documents WHERE id = ?", (doc_id,)
                ).fetchone()
                if not row:
                    continue
                payload = bytes(row["content"])
                if total_staged + len(payload) > 48 * 1024 * 1024:
                    raise AnalystError("Mounted documents exceed the 48 MiB sandbox input limit.")
                total_staged += len(payload)
                safe_name = re.sub(r"[^A-Za-z0-9._ -]+", "_", row["name"]).strip() or f"{doc_id}.bin"
                target = inputs_dir / safe_name
                if target.exists():
                    target = inputs_dir / f"{doc_id[:6]}_{safe_name}"
                target.write_bytes(payload)
                staged.append({"id": row["id"], "name": target.name})
        return staged

    def run(self, code, title="", document_ids="", publish=False):
        if not isinstance(code, str) or not code.strip():
            raise AnalystError("Provide Python code to run.")
        if len(code) > MAX_CODE_CHARS:
            raise AnalystError(f"Code exceeds the {MAX_CODE_CHARS:,}-character limit.")
        if "\0" in code:
            raise AnalystError("Code must not contain null bytes.")

        run_title = _clean_title(title, code)
        doc_ids = _parse_doc_ids(document_ids)
        started = time.perf_counter()

        with tempfile.TemporaryDirectory(prefix="openlumara-analyst-") as tmp_dir:
            work_path = Path(tmp_dir)
            inputs_dir = work_path / "inputs"
            inputs_dir.mkdir(exist_ok=True)
            staged_docs = self._stage_documents(inputs_dir, doc_ids)

            (work_path / "_script.py").write_text(code, encoding="utf-8")
            (work_path / "_harness.py").write_text(CHILD_HARNESS, encoding="utf-8")

            clean_env = {
                "PATH": os.environ.get("PATH", ""),
                "HOME": str(work_path),
                "TMPDIR": str(work_path),
                "TEMP": str(work_path),
                "MPLCONFIGDIR": str(work_path / ".mpl"),
                "MPLBACKEND": "Agg",
                "OPENBLAS_NUM_THREADS": "2",
                "OMP_NUM_THREADS": "2",
                "PYTHONNOUSERSITE": "1",
                "PYTHONUTF8": "1",
            }
            if os.name == "nt":
                for key in ("SYSTEMROOT", "WINDIR"):
                    if key in os.environ:
                        clean_env[key] = os.environ[key]

            ok = False
            stdout_text = ""
            stderr_text = ""
            plot_blobs = []
            file_blobs = []

            try:
                proc = subprocess.run(
                    [sys.executable, "-I", str(work_path / "_harness.py"),
                     str(work_path), str(self.timeout_sec), str(self.max_mem_mb)],
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_sec + 2,
                    env=clean_env,
                    cwd=str(work_path),
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                result_file = work_path / "_result.json"
                if result_file.is_file():
                    payload = json.loads(result_file.read_text(encoding="utf-8"))
                    ok = bool(payload.get("ok"))
                    stdout_text = str(payload.get("stdout") or "")
                    stderr_text = str(payload.get("stderr") or "")
                    for plot_path_str in (payload.get("plots") or [])[:MAX_PLOTS_PER_RUN]:
                        plot_path = Path(plot_path_str)
                        if plot_path.is_file() and plot_path.stat().st_size <= MAX_PLOT_BYTES:
                            raw = plot_path.read_bytes()
                            if raw.startswith(b"\x89PNG\r\n\x1a\n"):
                                plot_blobs.append((plot_path.name, raw))
                    for file_path_str in (payload.get("files") or [])[:MAX_FILES_PER_RUN]:
                        file_path = Path(file_path_str)
                        ext = file_path.suffix.lower().removeprefix(".")
                        if ext in EXPORT_MIMES and file_path.is_file() and file_path.stat().st_size <= MAX_FILE_BYTES:
                            file_blobs.append((file_path.name, ext, EXPORT_MIMES[ext], file_path.read_bytes()))
                else:
                    stderr_text = (proc.stderr or proc.stdout or f"Sandbox exited with code {proc.returncode}.").strip()
            except subprocess.TimeoutExpired:
                stderr_text = f"Execution timed out after {self.timeout_sec}s."
            except OSError as error:
                stderr_text = f"Sandbox failed to start: {error}"

        duration_ms = max(1, int((time.perf_counter() - started) * 1000))
        stdout_text = stdout_text[:MAX_OUTPUT_CHARS]
        stderr_text = stderr_text[:MAX_OUTPUT_CHARS]

        run_id = uuid4().hex
        now = time.time()
        saved_plots = []
        saved_files = []
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO runs (id, title, code, ok, duration_ms, stdout, stderr, attached_docs, created) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, run_title, code, 1 if ok else 0, duration_ms, stdout_text, stderr_text,
                 json.dumps(staged_docs), now),
            )
            for plot_name, raw_png in plot_blobs:
                plot_id = uuid4().hex
                connection.execute(
                    "INSERT INTO plots (id, run_id, name, content) VALUES (?, ?, ?, ?)",
                    (plot_id, run_id, plot_name, raw_png),
                )
                saved_plots.append({
                    "id": plot_id,
                    "name": plot_name,
                    "url": f"/api/ext/analyst/plot?id={plot_id}",
                })
            for fname, ext, mime, raw_bytes in file_blobs:
                file_id = uuid4().hex
                connection.execute(
                    "INSERT INTO output_files (id, run_id, name, extension, mime, content) VALUES (?, ?, ?, ?, ?, ?)",
                    (file_id, run_id, fname, ext, mime, raw_bytes),
                )
                saved_files.append({
                    "id": file_id,
                    "name": fname,
                    "extension": ext,
                    "size": len(raw_bytes),
                    "can_save_doc": ext in DOC_IMPORTABLE_EXTS,
                    "url": f"/api/ext/analyst/file?id={file_id}",
                })
            # Keep most recent 100 runs
            connection.execute(
                "DELETE FROM runs WHERE id NOT IN (SELECT id FROM runs ORDER BY created DESC LIMIT 100)"
            )
        if ok and publish:
            for saved_file in saved_files:
                if not saved_file["can_save_doc"]:
                    continue
                try:
                    saved_file["document_id"] = self.save_to_documents(saved_file["id"])["id"]
                except (AnalystError, sqlite3.Error):
                    pass  # Documents is off or busy. The card still offers Save to Docs.

        return {
            "id": run_id,
            "title": run_title,
            "ok": ok,
            "duration_ms": duration_ms,
            "stdout": stdout_text,
            "stderr": stderr_text,
            "attached_docs": staged_docs,
            "plots": saved_plots,
            "files": saved_files,
            "published": bool(publish),
        }

    def history(self, limit=25):
        cap = max(1, min(100, int(limit or 25)))
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT r.id, r.title, r.ok, r.duration_ms, r.created, "
                "(SELECT COUNT(*) FROM plots p WHERE p.run_id = r.id) AS plot_count "
                "FROM runs r ORDER BY r.created DESC LIMIT ?",
                (cap,),
            ).fetchall()
        return {
            "runs": [
                {
                    "id": row["id"],
                    "title": row["title"],
                    "ok": bool(row["ok"]),
                    "duration_ms": row["duration_ms"],
                    "created": row["created"],
                    "plot_count": row["plot_count"],
                }
                for row in rows
            ]
        }

    def get(self, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
            raise AnalystError("Use a valid analysis run ID.")
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT id, title, code, ok, duration_ms, stdout, stderr, attached_docs, created "
                "FROM runs WHERE id = ?",
                (run_id,),
            ).fetchone()
            if row is None:
                raise AnalystError("Analysis run not found.")
            plot_rows = connection.execute(
                "SELECT id, name FROM plots WHERE run_id = ? ORDER BY rowid", (run_id,)
            ).fetchall()
            file_rows = connection.execute(
                "SELECT id, name, extension, length(content) AS size FROM output_files WHERE run_id = ? ORDER BY rowid",
                (run_id,),
            ).fetchall()
        try:
            attached = json.loads(row["attached_docs"] or "[]")
        except ValueError:
            attached = []
        return {
            "id": row["id"],
            "title": row["title"],
            "code": row["code"],
            "ok": bool(row["ok"]),
            "duration_ms": row["duration_ms"],
            "stdout": row["stdout"],
            "stderr": row["stderr"],
            "attached_docs": attached,
            "created": row["created"],
            "plots": [
                {"id": p["id"], "name": p["name"], "url": f"/api/ext/analyst/plot?id={p['id']}"}
                for p in plot_rows
            ],
            "files": [
                {
                    "id": f["id"],
                    "name": f["name"],
                    "extension": f["extension"],
                    "size": f["size"],
                    "can_save_doc": f["extension"] in DOC_IMPORTABLE_EXTS,
                    "url": f"/api/ext/analyst/file?id={f['id']}",
                }
                for f in file_rows
            ],
        }

    def plot(self, plot_id):
        if not isinstance(plot_id, str) or not re.fullmatch(r"[a-f0-9]{32}", plot_id):
            raise AnalystError("Plot not found.")
        with closing(self.connect()) as connection:
            row = connection.execute("SELECT name, content FROM plots WHERE id = ?", (plot_id,)).fetchone()
        if row is None:
            raise AnalystError("Plot not found.")
        return row["name"], bytes(row["content"])

    def output_file(self, file_id):
        if not isinstance(file_id, str) or not re.fullmatch(r"[a-f0-9]{32}", file_id):
            raise AnalystError("Output file not found.")
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT name, extension, mime, content FROM output_files WHERE id = ?", (file_id,)
            ).fetchone()
        if row is None:
            raise AnalystError("Output file not found.")
        return row["name"], row["mime"], bytes(row["content"])

    def save_to_documents(self, file_id):
        if not isinstance(file_id, str) or not re.fullmatch(r"[a-f0-9]{32}", file_id):
            raise AnalystError("Output file not found.")
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT name, extension, content FROM output_files WHERE id = ?", (file_id,)
            ).fetchone()
        if row is None:
            raise AnalystError("Output file not found.")
        ext = row["extension"]
        if ext not in DOC_IMPORTABLE_EXTS:
            raise AnalystError(f".{ext} files cannot be imported into Documents.")
        docs_db = self.data_root / "documents" / "library.sqlite3"
        if not docs_db.is_file():
            raise AnalystError("Documents library is not initialized.")
        payload = bytes(row["content"])
        digest = hashlib.sha256(payload).hexdigest()
        with closing(sqlite3.connect(docs_db, timeout=5)) as doc_conn, doc_conn:
            doc_conn.row_factory = sqlite3.Row
            dup = doc_conn.execute(
                "SELECT id, name FROM documents WHERE id = ? OR (name = ? AND digest = ?) ORDER BY id = ? DESC LIMIT 1",
                (file_id, row["name"], digest, file_id),
            ).fetchone()
            if dup:
                return {"id": dup["id"], "name": dup["name"], "link": f"#documents/{dup['id']}"}
            doc_conn.execute(
                "INSERT INTO documents (id, name, extension, revision, modified, digest, content) "
                "VALUES (?, ?, ?, 1, ?, ?, ?)",
                (file_id, row["name"], ext, time.time(), digest, payload),
            )
        return {"id": file_id, "name": row["name"], "link": f"#documents/{file_id}"}

    def remove(self, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
            raise AnalystError("Use a valid analysis run ID.")
        with closing(self.connect()) as connection, connection:
            if connection.execute("DELETE FROM runs WHERE id = ?", (run_id,)).rowcount != 1:
                raise AnalystError("Analysis run not found.")
        return {"id": run_id}

    def list_available_documents(self):
        docs_db = self.data_root / "documents" / "library.sqlite3"
        if not docs_db.is_file():
            return []
        try:
            with closing(sqlite3.connect(f"file:{docs_db}?mode=ro", uri=True, timeout=3)) as doc_conn:
                doc_conn.row_factory = sqlite3.Row
                rows = doc_conn.execute(
                    "SELECT id, name, extension FROM documents WHERE extension != 'png' ORDER BY modified DESC LIMIT 40"
                ).fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error:
            return []
