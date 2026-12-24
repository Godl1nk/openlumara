# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 10:56 +08:00 harness:Antigravity
"""Persistent versioned artifact storage for HTML, SVG, Mermaid, Markdown and Code."""

import hashlib
import re
import sqlite3
import time
import unicodedata
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DEFAULT_MAX_KB = 512
MAX_REVISIONS_PER_ARTIFACT = 15

KIND_INFO = {
    "html": {"extension": "html", "mime": "text/html; charset=utf-8", "label": "HTML"},
    "svg": {"extension": "svg", "mime": "image/svg+xml; charset=utf-8", "label": "SVG"},
    "mermaid": {"extension": "mmd", "mime": "text/plain; charset=utf-8", "label": "MERMAID"},
    "markdown": {"extension": "md", "mime": "text/markdown; charset=utf-8", "label": "MD"},
    "code": {"extension": "txt", "mime": "text/plain; charset=utf-8", "label": "CODE"},
}
KIND_ALIASES = {
    "htm": "html",
    "mmd": "mermaid",
    "md": "markdown",
    "text": "code",
    "txt": "code",
    "js": "code",
    "ts": "code",
    "py": "code",
    "python": "code",
    "javascript": "code",
    "typescript": "code",
    "css": "code",
    "json": "code",
    "sql": "code",
    "bash": "code",
    "sh": "code",
}
CODE_EXTENSIONS = {
    "python": "py", "py": "py",
    "javascript": "js", "js": "js",
    "typescript": "ts", "ts": "ts",
    "json": "json",
    "css": "css",
    "sql": "sql",
    "bash": "sh", "sh": "sh", "shell": "sh",
    "yaml": "yml", "yml": "yml",
    "toml": "toml",
    "xml": "xml",
    "c": "c", "cpp": "cpp", "rust": "rs", "go": "go", "java": "java",
}
FIELDS = "id, title, kind, language, revision, modified, length(CAST(content AS BLOB)) AS size"
# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 15:40 +08:00 harness:Claude
EVERY_REVISION = """(
    SELECT artifact_id, revision, modified, content FROM published_artifacts
    UNION ALL SELECT artifact_id, revision, modified, content FROM artifact_revisions
    UNION ALL SELECT id, revision, modified, content FROM artifacts
)"""
SCRIPT_TAG = re.compile(r"<script\b([^>]*)>(.*?)</script", re.I | re.S)
SCRIPT_SOURCE = re.compile(r"""\bsrc\s*=\s*["']([^"']+)""", re.I)
SCRIPT_IMPORT = re.compile(r"""\bimport\b(?:[^;'"()]*?\bfrom)?\s*\(?\s*["']([^"']+)""")
# chat_visuals.js brings its own copy of these
LOCAL_LIBRARY = re.compile(
    r"^(three|chart\.js|d3|mermaid)(/|$)|/(three(\.js)?|chart\.js|d3|mermaid)([@/?]|$)|threejs\.org|d3js\.org|cdn\.tailwindcss\.com|@tailwindcss/browser|^(data|blob):",
    re.I)


class ArtifactError(ValueError):
    pass


def normalize_kind(raw_kind, language=""):
    cleaned = str(raw_kind or "").strip().lower()
    if cleaned in KIND_INFO:
        return cleaned, normalize_language(language)
    if cleaned in KIND_ALIASES:
        resolved = KIND_ALIASES[cleaned]
        lang = language or (cleaned if resolved == "code" and cleaned not in {"text", "txt"} else "")
        return resolved, normalize_language(lang)
    allowed = ", ".join(KIND_INFO)
    raise ArtifactError(f"Unsupported artifact kind '{raw_kind}'. Choose one of: {allowed}.")


def normalize_language(raw_lang):
    cleaned = re.sub(r"[^a-z0-9_+#.-]", "", str(raw_lang or "").strip().lower())
    return cleaned[:24]


def clean_title(raw_title):
    if not isinstance(raw_title, str):
        raise ArtifactError("Provide a title for the artifact.")
    title = "".join(ch for ch in raw_title.strip() if unicodedata.category(ch) not in {"Cc", "Cf", "Cs"})
    if not title or len(title) > 140:
        raise ArtifactError("Provide a title between 1 and 140 characters.")
    return title


def validate_content(raw_content, max_bytes):
    if not isinstance(raw_content, str) or not raw_content.strip():
        raise ArtifactError("Provide non-empty artifact content.")
    if "\0" in raw_content:
        raise ArtifactError("Artifact content must be UTF-8 text without null bytes.")
    encoded = raw_content.encode("utf-8")
    if len(encoded) > max_bytes:
        limit_kb = max(64, round(max_bytes / 1024))
        raise ArtifactError(f"Artifacts can be up to {limit_kb} KiB.")
    return raw_content


def integer(value, field, minimum=0):
    if type(value) is int or (isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 10):
        number = int(value)
        if minimum <= number <= 999_999_999:
            return number
    raise ArtifactError(f"Enter a valid {field}.")


def artifact_info(row):
    if row is None:
        raise ArtifactError("Artifact not found.")
    info = {key: row[key] for key in ("id", "title", "kind", "language", "revision", "modified", "size")}
    info["label"] = KIND_INFO[info["kind"]]["label"]
    info["link"] = f"#artifacts/{info['id']}"
    return info


def scripts_that_cannot_load(html):
    sources = set()
    for attributes, code in SCRIPT_TAG.findall(html):
        sources.update(SCRIPT_SOURCE.findall(attributes) or SCRIPT_IMPORT.findall(code))
    return sorted(source for source in sources if not LOCAL_LIBRARY.search(source))


def download_filename(title, kind, language=""):
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", title).strip("._-")[:80] or "artifact"
    ext = CODE_EXTENSIONS.get(language, "txt") if kind == "code" else KIND_INFO[kind]["extension"]
    if not slug.lower().endswith(f".{ext}"):
        slug = f"{slug}.{ext}"
    return slug, KIND_INFO[kind]["mime"]


class ArtifactStore:
    def __init__(self, directory, max_bytes=DEFAULT_MAX_KB * 1024):
        path = Path(directory)
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = path / "artifacts.sqlite3"
        self.max_bytes = max_bytes
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS artifacts (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    language TEXT NOT NULL DEFAULT '',
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    digest TEXT NOT NULL,
                    content TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS artifact_revisions (
                    artifact_id TEXT NOT NULL REFERENCES artifacts(id) ON DELETE CASCADE,
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    content TEXT NOT NULL,
                    PRIMARY KEY (artifact_id, revision)
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS published_artifacts (
                    artifact_id TEXT NOT NULL REFERENCES artifacts(id) ON DELETE CASCADE,
                    revision INTEGER NOT NULL,
                    modified REAL NOT NULL,
                    content TEXT NOT NULL,
                    PRIMARY KEY (artifact_id, revision)
                )
            """)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _finish_write(self, connection, artifact_id, publish):
        row = connection.execute(f"SELECT {FIELDS} FROM artifacts WHERE id = ?", (artifact_id,)).fetchone()
        info = artifact_info(row)
        if publish:
            connection.execute(
                "INSERT OR IGNORE INTO published_artifacts (artifact_id, revision, modified, content) "
                "SELECT id, revision, modified, content FROM artifacts WHERE id = ?",
                (artifact_id,),
            )
            info["published_revision"] = info["revision"]
            info["link"] += f"/{info['revision']}"
            if info["kind"] == "html":
                content = connection.execute("SELECT content FROM artifacts WHERE id = ?", (artifact_id,)).fetchone()["content"]
                blocked = scripts_that_cannot_load(content)
                if blocked:
                    info["warning"] = "Broken preview: these scripts cannot load, there is no internet: " + ", ".join(blocked)
        return info

    def _snapshot_previous(self, connection, artifact_id):
        connection.execute(
            "INSERT OR IGNORE INTO artifact_revisions (artifact_id, revision, modified, content) "
            "SELECT id, revision, modified, content FROM artifacts WHERE id = ?",
            (artifact_id,),
        )
        connection.execute(
            "DELETE FROM artifact_revisions WHERE artifact_id = ? AND revision NOT IN ("
            "SELECT revision FROM artifact_revisions WHERE artifact_id = ? ORDER BY revision DESC LIMIT ?)",
            (artifact_id, artifact_id, MAX_REVISIONS_PER_ARTIFACT),
        )

    def _lookup(self, connection, artifact_id, published_revision=0):
        if not isinstance(artifact_id, str) or not re.fullmatch(r"[a-f0-9]{32}", artifact_id):
            raise ArtifactError("Use a valid artifact ID.")
        if published_revision:
            row = connection.execute(
                "SELECT art.id, art.title, art.kind, art.language, saved.revision, saved.modified, "
                "length(CAST(saved.content AS BLOB)) AS size, saved.content AS content, art.revision AS latest_revision "
                f"FROM {EVERY_REVISION} AS saved JOIN artifacts AS art ON art.id = saved.artifact_id "
                "WHERE art.id = ? AND saved.revision = ? LIMIT 1",
                (artifact_id, published_revision),
            ).fetchone()
        else:
            row = connection.execute(
                f"SELECT {FIELDS}, content FROM artifacts WHERE id = ?", (artifact_id,)
            ).fetchone()
        if row is None:
            raise ArtifactError("This saved revision is unavailable." if published_revision else "Artifact not found.")
        return row

    @staticmethod
    def _check_revision(row, revision):
        if row["revision"] != integer(revision, "artifact revision", minimum=1):
            raise ArtifactError("The artifact has changed. Read the latest revision before editing.")

    def list(self, query="", kind="", offset=0):
        query_text = str(query or "").strip()[:140]
        kind_filter = str(kind or "").strip().lower()
        if kind_filter and kind_filter not in KIND_INFO:
            kind_filter = KIND_ALIASES.get(kind_filter, "")
        offset_num = integer(offset, "offset")
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {FIELDS} FROM artifacts "
                "WHERE (? = '' OR instr(lower(title), lower(?)) > 0) "
                "AND (? = '' OR kind = ?) "
                "ORDER BY modified DESC, id LIMIT 31 OFFSET ?",
                (query_text, query_text, kind_filter, kind_filter, offset_num),
            ).fetchall()
        return {
            "artifacts": [artifact_info(row) for row in rows[:30]],
            "next": offset_num + 30 if len(rows) > 30 else None,
        }

    def get(self, artifact_id, published_revision=0):
        saved = integer(published_revision, "saved revision")
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id, published_revision=saved)
        info = artifact_info(row)
        info["content"] = row["content"]
        if saved:
            info["published_revision"] = saved
            info["latest_revision"] = row["latest_revision"]
            info["link"] += f"/{saved}"
        return info

    def create(self, title, kind, content, language="", publish=False):
        clean = clean_title(title)
        resolved_kind, resolved_lang = normalize_kind(kind, language)
        text = validate_content(content, self.max_bytes)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            artifact_id = uuid4().hex
            connection.execute(
                "INSERT INTO artifacts (id, title, kind, language, revision, modified, digest, content) "
                "VALUES (?, ?, ?, ?, 1, ?, ?, ?)",
                (artifact_id, clean, resolved_kind, resolved_lang, time.time(), digest, text),
            )
            return self._finish_write(connection, artifact_id, publish)

    def update(self, artifact_id, revision, content="", find="", replace="", title="", publish=False):
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self._lookup(connection, artifact_id)
            self._check_revision(row, revision)
            current_text = row["content"]
            if find:
                if find not in current_text:
                    raise ArtifactError("Target text was not found in the artifact.")
                if current_text.count(find) > 1:
                    raise ArtifactError("Multiple matches found. Include surrounding context for a unique match.")
                next_text = current_text.replace(find, str(replace), 1)
            elif content:
                next_text = content
            elif title:
                next_text = current_text
            else:
                raise ArtifactError("Provide new content, a find/replace patch or a title.")
            next_text = validate_content(next_text, self.max_bytes)
            next_title = clean_title(title) if title else row["title"]
            digest = hashlib.sha256(next_text.encode("utf-8")).hexdigest()
            self._snapshot_previous(connection, artifact_id)
            changed = connection.execute(
                "UPDATE artifacts SET title = ?, content = ?, digest = ?, revision = revision + 1, modified = ? "
                "WHERE id = ? AND revision = ?",
                (next_title, next_text, digest, time.time(), artifact_id, row["revision"]),
            )
            if changed.rowcount != 1:
                raise ArtifactError("The artifact has changed. Reload before editing.")
            return self._finish_write(connection, artifact_id, publish)

    def revisions(self, artifact_id):
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id)
            history = connection.execute(
                f"SELECT revision, MIN(modified) AS modified FROM {EVERY_REVISION} "
                "WHERE artifact_id = ? GROUP BY revision ORDER BY revision DESC",
                (artifact_id,),
            ).fetchall()
        return {
            "id": row["id"],
            "revisions": [dict(item) for item in history],
        }

    def restore(self, artifact_id, revision, target_revision):
        target = integer(target_revision, "target revision", minimum=1)
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self._lookup(connection, artifact_id)
            self._check_revision(row, revision)
            restored = self._lookup(connection, artifact_id, target)["content"]
            digest = hashlib.sha256(restored.encode("utf-8")).hexdigest()
            self._snapshot_previous(connection, artifact_id)
            connection.execute(
                "UPDATE artifacts SET content = ?, digest = ?, revision = revision + 1, modified = ? "
                "WHERE id = ? AND revision = ?",
                (restored, digest, time.time(), artifact_id, row["revision"]),
            )
            return self._finish_write(connection, artifact_id, publish=False)

    def rename(self, artifact_id, revision, raw_title):
        next_title = clean_title(raw_title)
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self._lookup(connection, artifact_id)
            self._check_revision(row, revision)
            connection.execute(
                "UPDATE artifacts SET title = ?, modified = ? WHERE id = ? AND revision = ?",
                (next_title, time.time(), artifact_id, row["revision"]),
            )
            return self._finish_write(connection, artifact_id, publish=False)

    def remove(self, artifact_id, revision):
        with closing(self.connect()) as connection, connection:
            row = self._lookup(connection, artifact_id)
            self._check_revision(row, revision)
            if connection.execute(
                "DELETE FROM artifacts WHERE id = ? AND revision = ?", (artifact_id, row["revision"])
            ).rowcount != 1:
                raise ArtifactError("The artifact has changed. Reload before removing.")
        return {"id": artifact_id}

    def download(self, artifact_id, published_revision=0):
        saved = integer(published_revision, "saved revision")
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id, published_revision=saved)
        filename, mime = download_filename(row["title"], row["kind"], row["language"])
        return filename, mime, row["content"].encode("utf-8")
