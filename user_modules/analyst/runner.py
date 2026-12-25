# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 11:28 +08:00 harness:Antigravity
"""Keeps one sandboxed Python per chat (sandbox.py) and stores what each run made."""

import base64
import contextlib
import io
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path
from uuid import uuid4

MAX_SESSIONS = 3
MAX_REPLY_BYTES = 4 * 1024 * 1024
STOP_GRACE_SEC = 3
MAX_PLOTS_PER_RUN = 6
MAX_PLOTS_SHOWN_TO_MODEL = 3
MAX_PLOT_BYTES = 8 * 1024 * 1024
MAX_FILES_PER_RUN = 6
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_CODE_CHARS = 40000
MAX_MARKS = 3000
MAX_INPUT_BYTES = 48 * 1024 * 1024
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


class AnalystError(ValueError):
    pass


def _clean_title(raw, code):
    title = "".join(char for char in str(raw or "") if char.isprintable()).strip()
    first_line = next((line.strip("# \t") for line in code.splitlines() if line.strip("# \t")), "Python Analysis")
    return (title or first_line)[:120]


def _file_info(file_id, name, extension, size):
    return {"id": file_id, "name": name, "extension": extension, "size": size, "can_save_doc": extension in DOC_IMPORTABLE_EXTS}


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 14:40 +08:00 harness:Claude
def read_output(path, max_bytes):
    """The sandbox controls this folder, so never follow a link out of it."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path, flags), "rb") as file:
        return file.read(max_bytes + 1)


def clean_marks(marks):
    """The values the chat shows on a chart, as JSON. They come from the sandbox, so take nothing else."""
    try:
        return json.dumps([
            [*(max(0.0, min(1.0, float(place))) for place in (left, top, right, bottom)), str(text)[:200]]
            for left, top, right, bottom, text in marks[:MAX_MARKS]
        ], allow_nan=False)
    except (TypeError, ValueError):
        return "[]"


def picture_for_model(png):
    """A small copy of a chart, so looking at it costs the model few tokens."""
    from PIL import Image
    with Image.open(io.BytesIO(png)) as chart:
        if chart.width * chart.height > 40_000_000:
            return None
        small, picture = chart.convert("RGB"), io.BytesIO()
        small.thumbnail((768, 768))
        small.save(picture, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(picture.getvalue()).decode()


class Session:
    """A Python process that stays open, with its own folder, so later runs can build on earlier ones."""

    def __init__(self, sessions_dir, font_cache, max_mem_mb):
        self.root = Path(tempfile.mkdtemp(dir=sessions_dir))
        self.inputs, self.outputs = self.root / "inputs", self.root / "outputs"
        self.inputs.mkdir()
        self.outputs.mkdir()
        self.staged = {}
        self.seen_outputs = {}
        self.runs = 0
        self.started = 0
        self.busy = False
        self.stop_reason = ""
        self.lock = threading.Lock()
        self.expiry = None
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "HOME": str(self.root),
            "TMPDIR": str(self.root),
            "TEMP": str(self.root),
            "MPLCONFIGDIR": str(font_cache),
            "MPLBACKEND": "Agg",
            "OPENBLAS_NUM_THREADS": "2",
            "OMP_NUM_THREADS": "2",
            "PYTHONNOUSERSITE": "1",
            "PYTHONUTF8": "1",
            **{key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ},
        }
        self.process = subprocess.Popen(
            [sys.executable, "-I", str(Path(__file__).with_name("sandbox.py")), str(self.root), str(max_mem_mb)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=environment, cwd=self.root,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def stage(self, documents):
        names = []
        for document in documents:
            version, name = self.staged.get(document["id"], (None, None))
            if version != document["revision"]:
                name = re.sub(r"[^A-Za-z0-9._ -]+", "_", document["name"]).strip() or f"{document['id']}.bin"
                if any(name == used for _version, used in self.staged.values()):
                    name = f"{document['id'][:6]}_{name}"
                target = self.inputs / name
                target.unlink(missing_ok=True)
                with target.open("xb") as file:
                    file.write(document["content"])
                self.staged[document["id"]] = (document["revision"], name)
            names.append({"id": document["id"], "name": name})
        return names

    def interrupt(self, reason):
        """Stop the running code, but keep the process and its variables if it listens."""
        self.stop_reason = reason
        if os.name == "nt":
            self.process.kill()
            return
        self.process.send_signal(signal.SIGINT)
        force = threading.Timer(STOP_GRACE_SEC, self._kill_if_running, [self.runs])
        force.daemon = True
        force.start()

    def _kill_if_running(self, run_number):
        if self.busy and self.runs == run_number:
            self.process.kill()

    def execute(self, code, timeout_sec):
        self.runs += 1
        self.stop_reason = ""
        self.started = time.monotonic()
        self.busy = True
        if self.runs == 1:
            self.process.stdout.readline()  # starting up does not count towards the limit
        timeout = threading.Timer(timeout_sec, self.interrupt, [f"it passed the {timeout_sec}s limit"])
        timeout.daemon = True
        timeout.start()
        reply = b""
        try:
            self.process.stdin.write(json.dumps({"code": code, "timeout": timeout_sec}).encode() + b"\n")
            self.process.stdin.flush()
            reply = self.process.stdout.readline(MAX_REPLY_BYTES)
        except (OSError, ValueError):
            pass
        finally:
            timeout.cancel()
            self.busy = False
        if not reply.endswith(b"\n"):
            self.process.kill()
            exit_code = self.process.wait()
            reason = f"Stopped: {self.stop_reason}." if self.stop_reason else f"Python ended unexpectedly (code {exit_code})."
            return {"ok": False, "stdout": "", "stderr": f"{reason} Its variables are gone.", "marks": {}}
        result = json.loads(reply)
        if self.stop_reason and not result["ok"]:
            result["stderr"] = f"Stopped: {self.stop_reason}. Variables set before that are kept.\n" + result["stderr"]
        return result

    def new_outputs(self):
        """PNG plots and exported files that are new or changed since the last run."""
        plots, files, skipped = [], [], []
        for folder in (self.outputs, self.root):
            for entry in sorted(os.scandir(folder), key=lambda entry: entry.name):
                if entry.name.startswith("_") or not entry.is_file(follow_symlinks=False):
                    continue
                details = entry.stat(follow_symlinks=False)
                version = (details.st_mtime_ns, details.st_size)
                if self.seen_outputs.get(entry.path) == version:
                    continue
                self.seen_outputs[entry.path] = version
                extension = Path(entry.name).suffix.lower().removeprefix(".")
                if extension == "png" and len(plots) < MAX_PLOTS_PER_RUN:
                    content = read_output(entry.path, MAX_PLOT_BYTES)
                    if content.startswith(b"\x89PNG\r\n\x1a\n") and len(content) <= MAX_PLOT_BYTES:
                        plots.append((entry.name, content))
                        continue
                elif extension in EXPORT_MIMES and folder == self.outputs and len(files) < MAX_FILES_PER_RUN:
                    content = read_output(entry.path, MAX_FILE_BYTES)
                    if len(content) <= MAX_FILE_BYTES:
                        files.append((entry.name, extension, EXPORT_MIMES[extension], content))
                        continue
                if folder == self.outputs:
                    skipped.append(entry.name)
        return plots, files, skipped

    def close(self):
        if self.expiry:
            self.expiry.cancel()
        self.process.kill()
        self.process.wait()
        self.process.stdout.close()
        try:
            self.process.stdin.close()
        except OSError:
            pass
        shutil.rmtree(self.root, ignore_errors=True)


class AnalystRunner:
    # the module fills these in from its settings
    timeout_seconds = 15
    max_memory_mb = 1024
    keep_minutes = 10
    storage_mb = 2048

    def __init__(self, directory, open_documents):
        folder = Path(directory).resolve()
        self.path = folder / "analyst.sqlite3"
        self.open_documents = open_documents
        self.sessions_dir = folder / "sessions"
        self.font_cache = folder / "fonts"
        shutil.rmtree(self.sessions_dir, ignore_errors=True)
        for part in (self.sessions_dir, self.font_cache):
            part.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.sessions = {}
        self.sessions_lock = threading.Lock()
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    code TEXT NOT NULL,
                    ok INTEGER NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    stdout TEXT NOT NULL,
                    stderr TEXT NOT NULL,
                    attached_docs TEXT NOT NULL DEFAULT '',
                    created REAL NOT NULL,
                    chat_id TEXT NOT NULL DEFAULT '',
                    started_new INTEGER NOT NULL DEFAULT 1,
                    rerun_of TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS plots (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    content BLOB NOT NULL,
                    marks TEXT NOT NULL DEFAULT '[]'
                );
                CREATE TABLE IF NOT EXISTS output_files (
                    id TEXT PRIMARY KEY,
                    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    extension TEXT NOT NULL,
                    mime TEXT NOT NULL,
                    content BLOB NOT NULL
                );
                CREATE INDEX IF NOT EXISTS plots_by_run ON plots(run_id);
                CREATE INDEX IF NOT EXISTS output_files_by_run ON output_files(run_id);
            """)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _find(self, query, item_id, what):
        with closing(self.connect()) as connection:
            row = connection.execute(query, (item_id,)).fetchone()
        if row is None:
            raise AnalystError(f"{what} not found.")
        return row

    def _load_documents(self, doc_ids):
        doc_ids = list(dict.fromkeys(doc_ids))
        if not doc_ids:
            return []
        with closing(self.open_documents().connect()) as connection:
            marks = ",".join("?" * len(doc_ids))
            documents = connection.execute(
                f"SELECT id, name, revision, content FROM documents WHERE id IN ({marks})", doc_ids).fetchall()
        if sum(len(document["content"]) for document in documents) > MAX_INPUT_BYTES:
            raise AnalystError("Mounted documents exceed the 48 MiB sandbox input limit.")
        return documents

    @contextlib.contextmanager
    def _open_session(self, key, keep):
        """The Python that is open under this key, or a new one. It closes when idle, or right away when not kept."""
        with self.sessions_lock:
            session = self.sessions.pop(key, None)
            if session:
                session.lock.acquire()
                if session.expiry:
                    session.expiry.cancel()
                if session.process.poll() is not None:
                    session.close()
                    session = None
            if not session:
                for other_key, other in list(self.sessions.items()):
                    if len(self.sessions) >= MAX_SESSIONS and not other.lock.locked():
                        self.sessions.pop(other_key).close()
                session = Session(self.sessions_dir, self.font_cache, self.max_memory_mb)
                session.lock.acquire()
            self.sessions[key] = session  # last in the dict means used last
        try:
            yield session
        finally:
            session.lock.release()
            if keep and session.process.poll() is None:
                session.expiry = threading.Timer(self.keep_minutes * 60, self._close_idle, [key, session])
                session.expiry.daemon = True
                session.expiry.start()
            else:
                self._close_idle(key, session)

    def _close_idle(self, key, session):
        with self.sessions_lock:
            if self.sessions.get(key) is session and not session.lock.locked():
                self.sessions.pop(key).close()

    def stop(self, key):
        session = self.sessions.get(key)
        if session and session.busy:
            session.interrupt("the user pressed Stop")

    def seconds_running(self, key):
        session = self.sessions.get(key)
        return round(time.monotonic() - session.started) if session and session.busy else None

    def close(self):
        with self.sessions_lock:
            while self.sessions:
                self.sessions.popitem()[1].close()

    @staticmethod
    def _check(code):
        if not isinstance(code, str) or not code.strip():
            raise AnalystError("Provide Python code to run.")
        if len(code) > MAX_CODE_CHARS:
            raise AnalystError(f"Code exceeds the {MAX_CODE_CHARS:,}-character limit.")
        if "\0" in code:
            raise AnalystError("Code must not contain null bytes.")

    def run(self, key, code, title, document_ids, publish, chat_id):
        self._check(code)
        output = self._run(
            key, bool(chat_id and self.keep_minutes), code, _clean_title(title, code),
            self._load_documents(re.findall(r"\b[a-f0-9]{32}\b", str(document_ids))[:8]), chat_id=chat_id,
        )
        if output["ok"] and publish:
            for saved_file in output["files"]:
                if saved_file["can_save_doc"]:
                    # Documents may be off or busy; the card still offers Save to Docs
                    with contextlib.suppress(AnalystError, sqlite3.Error):
                        saved_file["document_id"] = self.save_to_documents(saved_file["id"])["id"]
        del output["code"], output["created"]
        return output

    # -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 12:30 +08:00 harness:Claude
    def rerun(self, run_id, code):
        """Run the user's own version of a run in a Python of its own, after the runs of the chat it builds on."""
        self._check(code)
        original = self._find("SELECT * FROM runs WHERE id = ?", run_id, "Analysis run")
        with closing(self.connect()) as connection:
            earlier = connection.execute("""
                SELECT code, attached_docs FROM runs WHERE chat_id = :chat_id AND chat_id != '' AND rerun_of = ''
                    AND stderr NOT LIKE 'Stopped:%' AND created < :created AND created >= (
                        SELECT MAX(created) FROM runs
                        WHERE chat_id = :chat_id AND rerun_of = '' AND started_new AND created <= :created
                    )
                ORDER BY created
            """, {"chat_id": original["chat_id"], "created": original["created"]}).fetchall()
        doc_ids = [document["id"] for row in (*earlier, original) for document in json.loads(row["attached_docs"] or "[]")]
        output = self._run(
            f"rerun-{run_id}", False, code, original["title"], self._load_documents(doc_ids),
            earlier=[row["code"] for row in earlier], rerun_of=run_id,
        )
        with closing(self.connect()) as connection, connection:
            connection.execute("DELETE FROM runs WHERE rerun_of = ? AND id != ?", (run_id, output["id"]))
        return output

    def _run(self, key, keep, code, title, documents, chat_id="", earlier=(), rerun_of=""):
        try:
            with self._open_session(key, keep) as session:
                is_new = session.runs == 0
                staged_docs = session.stage(documents)
                for earlier_code in earlier:
                    session.execute(earlier_code, self.timeout_seconds)
                    if session.stop_reason:
                        raise AnalystError(f"Stopped in an earlier run this one needs: {session.stop_reason}.")
                    session.new_outputs()
                started = time.perf_counter()
                result = session.execute(code, self.timeout_seconds)
                plots, files, skipped = session.new_outputs()
        except OSError as error:
            raise AnalystError(f"The sandbox failed: {error}") from error
        duration_ms = max(1, int((time.perf_counter() - started) * 1000))
        run_id = uuid4().hex
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO runs (id, title, code, ok, duration_ms, stdout, stderr, attached_docs, created, "
                "chat_id, started_new, rerun_of) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (run_id, title, code, result["ok"], duration_ms, result["stdout"], result["stderr"],
                 json.dumps(staged_docs), time.time(), chat_id, is_new, rerun_of),
            )
            connection.executemany(
                "INSERT INTO plots (id, run_id, name, content, marks) VALUES (?, ?, ?, ?, ?)",
                [(uuid4().hex, run_id, name, png, clean_marks(result["marks"].get(name, []))) for name, png in plots])
            connection.executemany(
                "INSERT INTO output_files (id, run_id, name, extension, mime, content) VALUES (?, ?, ?, ?, ?, ?)",
                [(uuid4().hex, run_id, *file) for file in files])
            self._drop_oldest(connection)
        return {
            **self.get(run_id),
            "python": "new" if is_new else "continued",
            **({"not_exported": skipped} if skipped else {}),
        }

    def _drop_oldest(self, connection):
        """Chats keep showing their charts, so old runs go only when the storage limit is reached."""
        used_bytes = (
            "SELECT (page_count - freelist_count) * page_size FROM pragma_page_count, pragma_freelist_count, pragma_page_size"
        )
        while connection.execute(used_bytes).fetchone()[0] > self.storage_mb * 1024 * 1024:
            oldest = "SELECT id FROM runs WHERE created < (SELECT MAX(created) FROM runs) ORDER BY created LIMIT 10"
            if not connection.execute(f"DELETE FROM runs WHERE id IN ({oldest})").rowcount:
                break

    def pictures_for_model(self, plots):
        pictures = [picture_for_model(self.plot(plot["id"])[2]) for plot in plots[:MAX_PLOTS_SHOWN_TO_MODEL]]
        return [picture for picture in pictures if picture]

    def history(self, limit):
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT id, title, ok, duration_ms, created, (SELECT COUNT(*) FROM plots WHERE run_id = runs.id) AS plot_count "
                "FROM runs WHERE rerun_of = '' ORDER BY created DESC LIMIT ?",
                (max(1, min(100, int(limit))),),
            ).fetchall()
        return {"runs": [{**dict(row), "ok": bool(row["ok"])} for row in rows]}

    def get(self, run_id):
        run = dict(self._find(
            "SELECT id, title, code, ok, duration_ms, stdout, stderr, attached_docs, created FROM runs WHERE id = ?",
            run_id, "Analysis run"))
        with closing(self.connect()) as connection:
            plots = connection.execute("SELECT id, name FROM plots WHERE run_id = ? ORDER BY rowid", (run_id,)).fetchall()
            files = connection.execute(
                "SELECT id, name, extension, length(content) FROM output_files WHERE run_id = ? ORDER BY rowid", (run_id,)).fetchall()
            edited = connection.execute("SELECT id FROM runs WHERE rerun_of = ? ORDER BY created DESC", (run_id,)).fetchone()
        return {
            **run,
            "ok": bool(run["ok"]),
            "attached_docs": json.loads(run["attached_docs"] or "[]"),
            "plots": [{**dict(plot), "url": f"/api/ext/analyst/plot?id={plot['id']}"} for plot in plots],
            "files": [_file_info(*file) for file in files],
            **({"edited_by_user": self.get(edited["id"])} if edited else {}),
        }

    def plot(self, plot_id):
        """name, type and content"""
        return tuple(self._find("SELECT name, 'image/png', content FROM plots WHERE id = ?", plot_id, "Plot"))

    def marks(self, plot_id):
        return json.loads(self._find("SELECT marks FROM plots WHERE id = ?", plot_id, "Plot")["marks"])

    def output_file(self, file_id):
        """name, type and content"""
        return tuple(self._find("SELECT name, mime, content FROM output_files WHERE id = ?", file_id, "Output file"))

    def save_to_documents(self, file_id):
        name, _media_type, content = self.output_file(file_id)
        try:
            return self.open_documents().add(name, content, document_id=file_id)
        except ValueError as error:
            raise AnalystError(str(error)) from error
