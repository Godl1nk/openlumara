# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 10:56 +08:00 harness:Antigravity
"""Persistent versioned artifact storage for HTML, SVG, Mermaid, Markdown and Code."""

import re
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from uuid import uuid4

MAX_REVISIONS_PER_ARTIFACT = 15

KIND_INFO = {
    "html": {"extension": "html", "mime": "text/html; charset=utf-8", "label": "HTML"},
    "svg": {"extension": "svg", "mime": "image/svg+xml; charset=utf-8", "label": "SVG"},
    "mermaid": {"extension": "mmd", "mime": "text/plain; charset=utf-8", "label": "MERMAID"},
    "markdown": {"extension": "md", "mime": "text/markdown; charset=utf-8", "label": "MD"},
    "code": {"extension": "txt", "mime": "text/plain; charset=utf-8", "label": "CODE"},
}
KIND_ALIASES = {"htm": "html", "mmd": "mermaid", "md": "markdown", "text": "code", "txt": "code"}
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


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
def kind_and_language(raw_kind, raw_language=""):
    kind = str(raw_kind or "").strip().lower()
    kind = KIND_ALIASES.get(kind, kind)
    language = re.sub(r"[^a-z0-9_+#.-]", "", str(raw_language or "").lower())[:24]
    if kind in CODE_EXTENSIONS:
        kind, language = "code", language or kind
    if kind not in KIND_INFO:
        raise ArtifactError(f"Unsupported artifact kind '{raw_kind}'. Choose one of: {', '.join(KIND_INFO)}.")
    return kind, language


def clean_title(raw_title):
    title = "".join(char for char in str(raw_title or "") if char.isprintable()).strip()
    if not title or len(title) > 140:
        raise ArtifactError("Provide a title between 1 and 140 characters.")
    return title


def integer(value, field):
    if not re.fullmatch("[0-9]{1,9}", str(value)):
        raise ArtifactError(f"Enter a valid {field}.")
    return int(value)


def artifact_info(row):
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
    def __init__(self, directory, max_bytes):
        path = Path(directory)
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = path / "artifacts.sqlite3"
        self.max_bytes = max_bytes
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            # digest is unused, but older databases insist on one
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

    @contextmanager
    def _writing(self):
        with closing(self.connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            yield connection

    def _checked(self, content):
        if not isinstance(content, str) or not content.strip() or "\0" in content:
            raise ArtifactError("Provide the artifact's content as text.")
        if len(content.encode()) > self.max_bytes:
            raise ArtifactError(f"Artifacts can be up to {self.max_bytes // 1024} KiB.")
        return content

    def _saved(self, connection, artifact_id, publish=False):
        row = self._lookup(connection, artifact_id)
        info = artifact_info(row)
        if publish:
            connection.execute(
                "INSERT OR IGNORE INTO published_artifacts (artifact_id, revision, modified, content) "
                "SELECT id, revision, modified, content FROM artifacts WHERE id = ?",
                (artifact_id,),
            )
            info["published_revision"] = info["revision"]
            info["link"] += f"/{info['revision']}"
            if info["kind"] == "html" and (blocked := scripts_that_cannot_load(row["content"])):
                info["warning"] = "Broken preview: these scripts cannot load, there is no internet: " + ", ".join(blocked)
        return info

    def _new_revision(self, connection, artifact_id, title, content):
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
        connection.execute(
            "UPDATE artifacts SET title = ?, content = ?, revision = revision + 1, modified = ? WHERE id = ?",
            (title, content, time.time(), artifact_id),
        )

    def _lookup(self, connection, artifact_id, published_revision=0):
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

    def _lookup_latest(self, connection, artifact_id, revision):
        row = self._lookup(connection, artifact_id)
        if row["revision"] != integer(revision, "artifact revision"):
            raise ArtifactError("The artifact has changed. Read the latest revision before editing.")
        return row

    def list(self, query="", kind="", offset=0):
        query = str(query or "").strip()
        kind = kind_and_language(kind)[0] if kind else ""
        offset = integer(offset, "offset")
        with closing(self.connect()) as connection:
            rows = connection.execute(
                f"SELECT {FIELDS} FROM artifacts "
                "WHERE (? = '' OR instr(lower(title), lower(?)) > 0) "
                "AND (? = '' OR kind = ?) "
                "ORDER BY modified DESC, id LIMIT 31 OFFSET ?",
                (query, query, kind, kind, offset),
            ).fetchall()
        return {
            "artifacts": [artifact_info(row) for row in rows[:30]],
            "next": offset + 30 if len(rows) > 30 else None,
        }

    def get(self, artifact_id, published_revision=0):
        saved = integer(published_revision, "saved revision")
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id, saved)
        info = {**artifact_info(row), "content": row["content"]}
        if saved:
            info["published_revision"] = saved
            info["latest_revision"] = row["latest_revision"]
            info["link"] += f"/{saved}"
        return info

    def create(self, title, kind, content, language="", publish=False):
        title, content = clean_title(title), self._checked(content)
        artifact_id = uuid4().hex
        with self._writing() as connection:
            connection.execute(
                "INSERT INTO artifacts (id, title, kind, language, revision, modified, digest, content) "
                "VALUES (?, ?, ?, ?, 1, ?, '', ?)",
                (artifact_id, title, *kind_and_language(kind, language), time.time(), content),
            )
            return self._saved(connection, artifact_id, publish)

    def update(self, artifact_id, revision, content="", find="", replace="", title="", publish=False):
        if not (content or find or title):
            raise ArtifactError("Provide new content, a find/replace patch or a title.")
        with self._writing() as connection:
            row = self._lookup_latest(connection, artifact_id, revision)
            if find:
                matches = row["content"].count(find)
                if matches != 1:
                    raise ArtifactError("Multiple matches found. Include surrounding context for a unique match." if matches
                                        else "Target text was not found in the artifact.")
                content = row["content"].replace(find, str(replace))
            self._new_revision(connection, artifact_id, clean_title(title) if title else row["title"],
                               self._checked(content if content or find else row["content"]))
            return self._saved(connection, artifact_id, publish)

    def revisions(self, artifact_id):
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id)
            history = connection.execute(
                f"SELECT revision, MIN(modified) AS modified FROM {EVERY_REVISION} "
                "WHERE artifact_id = ? GROUP BY revision ORDER BY revision DESC",
                (artifact_id,),
            ).fetchall()
        return {"id": row["id"], "revisions": [dict(item) for item in history]}

    def restore(self, artifact_id, revision, target_revision):
        with self._writing() as connection:
            row = self._lookup_latest(connection, artifact_id, revision)
            wanted = self._lookup(connection, artifact_id, integer(target_revision, "target revision"))
            self._new_revision(connection, artifact_id, row["title"], wanted["content"])
            return self._saved(connection, artifact_id)

    def rename(self, artifact_id, revision, title):
        with self._writing() as connection:
            self._lookup_latest(connection, artifact_id, revision)
            connection.execute("UPDATE artifacts SET title = ?, modified = ? WHERE id = ?",
                               (clean_title(title), time.time(), artifact_id))
            return self._saved(connection, artifact_id)

    def remove(self, artifact_id, revision):
        with self._writing() as connection:
            self._lookup_latest(connection, artifact_id, revision)
            connection.execute("DELETE FROM artifacts WHERE id = ?", (artifact_id,))
        return {"id": artifact_id}

    def download(self, artifact_id, published_revision=0):
        with closing(self.connect()) as connection:
            row = self._lookup(connection, artifact_id, integer(published_revision, "saved revision"))
        filename, mime = download_filename(row["title"], row["kind"], row["language"])
        return filename, mime, row["content"].encode("utf-8")
