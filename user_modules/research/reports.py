# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 12:38 +08:00 harness:Antigravity
"""Stores finished research reports and the state of running jobs."""

import json
import re
import sqlite3
import time
from contextlib import closing, suppress
from pathlib import Path
from uuid import uuid4


class ResearchError(ValueError):
    pass


def _clean_title(raw):
    title = "".join(char for char in str(raw or "") if char.isprintable()).strip()
    if not title or len(title) > 160:
        raise ResearchError("Provide a title between 1 and 160 characters.")
    return title


def link_target(url):
    """brackets inside an address would end a Markdown link early"""
    return url.replace("(", "%28").replace(")", "%29")


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 20:05 +08:00 harness:Claude
def _parse_citations(raw):
    """from a list of {title, url}, the same as JSON, or lines such as 'Title | URL'"""
    if isinstance(raw, str) and raw.lstrip().startswith("["):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    if isinstance(raw, str):
        lines = [line.strip().lstrip("-*0123456789.) ") for line in raw.splitlines()]
        raw = [dict(zip(("url", "title"), reversed(line.rsplit("|", 1)))) for line in lines]
    citations = []
    for item in raw or []:
        url = str(item.get("url") or "").strip() if isinstance(item, dict) else ""
        if url.startswith(("http://", "https://")):
            citations.append({"title": str(item.get("title") or url).strip()[:160], "url": url})
    return citations[:50]


def report_card(report):
    """what the chat shows of a report"""
    return {**{key: report[key] for key in ("id", "title", "summary", "stats", "link")}, "citation_count": len(report["citations"])}


class ResearchStore:
    def __init__(self, directory, open_documents):
        folder = Path(directory)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = folder / "research.sqlite3"
        self.open_documents = open_documents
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
        title = _clean_title(title)
        markdown = str(markdown or "").strip()
        if not markdown or len(markdown) > 160000:
            raise ResearchError("Provide report Markdown between 1 and 160,000 characters.")
        report_id = uuid4().hex
        now = time.time()
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO reports (id, title, summary, markdown, citations, stats_json, created, modified) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (report_id, title, str(summary or "").strip()[:500], markdown,
                 json.dumps(_parse_citations(citations)), json.dumps(stats or {}), now, now),
            )
        # Documents may be off or busy. Opening the report from its card saves it then.
        with suppress(ResearchError, sqlite3.Error):
            self.save_to_documents(report_id)
        return report_card(self.get(report_id))

    def list(self, query=""):
        query = str(query or "").strip()
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT id, title, summary, json_array_length(citations) AS citation_count, modified, '#research/' || id AS link "
                "FROM reports WHERE instr(lower(title), lower(?1)) OR instr(lower(summary), lower(?1)) "
                "ORDER BY modified DESC LIMIT 30",
                (query,),
            ).fetchall()
        return {"reports": [dict(row) for row in rows]}

    def get(self, report_id):
        with closing(self.connect()) as connection:
            row = connection.execute(
                "SELECT id, title, summary, markdown, citations, stats_json, created, modified FROM reports WHERE id = ?",
                (report_id,)).fetchone()
        if row is None:
            raise ResearchError("Research report not found.")
        report = dict(row)
        return {
            **report,
            "citations": json.loads(report["citations"]),
            "stats": json.loads(report.pop("stats_json")),
            "link": f"#research/{report_id}",
        }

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
        name, content = self.export_markdown(report_id)
        try:
            return self.open_documents().add(name, content, document_id=report_id)
        except ValueError as error:
            raise ResearchError(str(error)) from error

    def save_job_state(self, job_id, topic, status, report_id="", error=""):
        with closing(self.connect()) as connection, connection:
            connection.execute(
                "INSERT INTO jobs (job_id, topic, status, report_id, error, modified) "
                "VALUES (?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(job_id) DO UPDATE SET status = excluded.status, report_id = excluded.report_id, "
                "error = excluded.error, modified = excluded.modified",
                (job_id, topic, status, report_id, error, time.time()),
            )

    def get_job_state(self, job_id):
        with closing(self.connect()) as connection:
            return connection.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
