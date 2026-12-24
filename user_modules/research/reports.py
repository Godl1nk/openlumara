# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 12:38 +08:00 harness:Antigravity
"""Stores finished research reports and the state of running jobs."""

import hashlib
import json
import re
import sqlite3
import time
import unicodedata
from contextlib import closing
from pathlib import Path
from uuid import uuid4


class ResearchError(ValueError):
    pass


def _clean_title(raw):
    if not isinstance(raw, str):
        raise ResearchError("Provide a report title.")
    cleaned = "".join(ch for ch in raw.strip() if unicodedata.category(ch) not in {"Cc", "Cf", "Cs"})
    if not cleaned or len(cleaned) > 160:
        raise ResearchError("Provide a title between 1 and 160 characters.")
    return cleaned


def link_target(url):
    """brackets inside an address would end a Markdown link early"""
    return url.replace("(", "%28").replace(")", "%29")


def _parse_citations(raw):
    if not raw:
        return []
    if isinstance(raw, list):
        items = raw
    else:
        text = str(raw).strip()
        if text.startswith("["):
            try:
                items = json.loads(text)
            except json.JSONDecodeError:
                items = []
        else:
            items = []
            for line in text.splitlines():
                stripped = line.strip().lstrip("-*0123456789.) ")
                if not stripped:
                    continue
                if "|" in stripped:
                    title_part, url_part = stripped.split("|", 1)
                    items.append({"title": title_part.strip(), "url": url_part.strip()})
                elif stripped.startswith(("http://", "https://")):
                    items.append({"title": stripped, "url": stripped})
    cleaned = []
    for item in items[:50]:
        if isinstance(item, dict):
            url = str(item.get("url") or "").strip()
            title = str(item.get("title") or url).strip()[:160]
            if url.startswith(("http://", "https://")):
                cleaned.append({"title": title, "url": url})
    return cleaned


class ResearchStore:
    def __init__(self, data_root):
        self.data_root = Path(data_root)
        self.store_dir = self.data_root / "research"
        self.store_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = self.store_dir / "research.sqlite3"
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL DEFAULT '',
                    markdown TEXT NOT NULL,
                    citations TEXT NOT NULL DEFAULT '[]',
                    stats_json TEXT NOT NULL DEFAULT '{}',
                    created REAL NOT NULL,
                    modified REAL NOT NULL
                )
            """)
            cols = {row["name"] for row in connection.execute("PRAGMA table_info(reports)").fetchall()}
            if "stats_json" not in cols:
                connection.execute("ALTER TABLE reports ADD COLUMN stats_json TEXT NOT NULL DEFAULT '{}'")
            connection.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    topic TEXT NOT NULL,
                    status TEXT NOT NULL,
                    report_id TEXT NOT NULL DEFAULT '',
                    error TEXT NOT NULL DEFAULT '',
                    modified REAL NOT NULL
                )
            """)
            # A job lives only as long as the process that started it.
            connection.execute(
                "UPDATE jobs SET status = 'error', error = 'Interrupted by a restart. Start it again.' WHERE status = 'running'"
            )
            connection.commit()

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        return connection

    def save(self, title, summary, markdown, citations="", stats=None):
        clean = _clean_title(title)
        body = str(markdown or "").strip()
        if not body or len(body) > 160000:
            raise ResearchError("Provide report Markdown between 1 and 160,000 characters.")
        summary_text = str(summary or "").strip()[:500]
        parsed_citations = _parse_citations(citations)
        stats_dict = stats if isinstance(stats, dict) else {}
        report_id = uuid4().hex
        now = time.time()
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO reports (id, title, summary, markdown, citations, stats_json, created, modified) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (report_id, clean, summary_text, body, json.dumps(parsed_citations), json.dumps(stats_dict), now, now),
            )
        try:
            self.save_to_documents(report_id)
        except (ResearchError, sqlite3.Error):
            pass  # Documents is off or busy. Opening the report from its card saves it then.
        return {
            "id": report_id,
            "title": clean,
            "summary": summary_text,
            "citation_count": len(parsed_citations),
            "stats": stats_dict,
            "size": len(body.encode("utf-8")),
            "link": f"#research/{report_id}",
        }

    def list(self, query="", limit=30):
        q = str(query or "").strip()[:140]
        cap = max(1, min(100, int(limit or 30)))
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT id, title, summary, citations, created, modified, length(CAST(markdown AS BLOB)) AS size "
                "FROM reports WHERE (? = '' OR instr(lower(title), lower(?)) > 0 OR instr(lower(summary), lower(?)) > 0) "
                "ORDER BY modified DESC LIMIT ?",
                (q, q, q, cap),
            ).fetchall()
        reports = []
        for row in rows:
            try:
                cites = json.loads(row["citations"] or "[]")
            except ValueError:
                cites = []
            reports.append({
                "id": row["id"],
                "title": row["title"],
                "summary": row["summary"],
                "citation_count": len(cites),
                "size": row["size"],
                "modified": row["modified"],
                "link": f"#research/{row['id']}",
            })
        return {"reports": reports}

    def get(self, report_id):
        if not isinstance(report_id, str) or not re.fullmatch(r"[a-f0-9]{32}", report_id):
            raise ResearchError("Use a valid research report ID.")
        with closing(self.connect()) as connection:
            row = connection.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if row is None:
            raise ResearchError("Research report not found.")
        try:
            cites = json.loads(row["citations"] or "[]")
        except ValueError:
            cites = []
        try:
            stats_dict = json.loads(row["stats_json"] or "{}")
        except (ValueError, KeyError, IndexError):
            stats_dict = {}
        return {
            "id": row["id"],
            "title": row["title"],
            "summary": row["summary"],
            "markdown": row["markdown"],
            "citations": cites,
            "stats": stats_dict,
            "created": row["created"],
            "modified": row["modified"],
            "size": len(row["markdown"].encode("utf-8")),
            "link": f"#research/{row['id']}",
        }

    def remove(self, report_id):
        if not isinstance(report_id, str) or not re.fullmatch(r"[a-f0-9]{32}", report_id):
            raise ResearchError("Use a valid research report ID.")
        with closing(self.connect()) as connection, connection:
            if connection.execute("DELETE FROM reports WHERE id = ?", (report_id,)).rowcount != 1:
                raise ResearchError("Research report not found.")
        return {"id": report_id}

    def export_markdown(self, report_id):
        report = self.get(report_id)
        parts = [f"# {report['title']}\n"]
        if report["summary"]:
            parts.append(f"> {report['summary']}\n")
        parts.append(report["markdown"].strip() + "\n")
        if report["citations"]:
            parts.append("\n## Sources\n")
            for idx, cite in enumerate(report["citations"], 1):
                title = re.sub(r"[\[\]]", "", cite["title"])
                parts.append(f"{idx}. [{title}]({link_target(cite['url'])})")
        content = "\n".join(parts).encode("utf-8")
        slug = re.sub(r"[^A-Za-z0-9._-]+", "_", report["title"]).strip("._-")[:80] or "research_report"
        if not slug.lower().endswith(".md"):
            slug += ".md"
        return slug, content

    def save_to_documents(self, report_id):
        filename, payload = self.export_markdown(report_id)
        docs_db = self.data_root / "documents" / "library.sqlite3"
        if not docs_db.is_file():
            raise ResearchError("Documents library is not initialized.")
        digest = hashlib.sha256(payload).hexdigest()
        with closing(sqlite3.connect(docs_db, timeout=5)) as doc_conn, doc_conn:
            doc_conn.row_factory = sqlite3.Row
            dup = doc_conn.execute(
                "SELECT id, name FROM documents WHERE id = ? OR (name = ? AND digest = ?) ORDER BY id = ? DESC LIMIT 1",
                (report_id, filename, digest, report_id),
            ).fetchone()
            if dup:
                return {"id": dup["id"], "name": dup["name"], "link": f"#documents/{dup['id']}"}
            doc_conn.execute(
                "INSERT INTO documents (id, name, extension, revision, modified, digest, content) "
                "VALUES (?, ?, 'md', 1, ?, ?, ?)",
                (report_id, filename, time.time(), digest, payload),
            )
        return {"id": report_id, "name": filename, "link": f"#documents/{report_id}"}

    def save_job_state(self, job_id, topic, status, report_id="", error=""):
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO jobs (job_id, topic, status, report_id, error, modified) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(job_id) DO UPDATE SET status = excluded.status, report_id = excluded.report_id, "
                "error = excluded.error, modified = excluded.modified",
                (job_id, str(topic or "")[:200], status, report_id or "", str(error or "")[:500], time.time()),
            )

    def get_job_state(self, job_id):
        if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{12,32}", job_id):
            return None
        with closing(self.connect()) as connection:
            row = connection.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        return dict(row) if row else None
