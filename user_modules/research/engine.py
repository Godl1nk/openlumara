# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-01 12:38 +08:00 harness:Antigravity
"""SSRF-hardened smart web/PDF/YouTube reader and persistent cited Deep Research report store."""

import hashlib
import html as html_lib
import ipaddress
import json
import re
import socket
import sqlite3
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from contextlib import closing
from pathlib import Path
from uuid import uuid4

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

try:
    import pymupdf
except ImportError:
    pymupdf = None

try:
    from ddgs import DDGS
except ImportError:
    DDGS = None

USER_AGENT = "Mozilla/5.0 (compatible; OpenLumaraResearch/1.0)"
MAX_HTML_BYTES = 2 * 1024 * 1024
MAX_PDF_BYTES = 16 * 1024 * 1024
YOUTUBE_RE = re.compile(
    r"(?:youtube\.com/(?:watch\?.*v=|shorts/|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})"
)
THINK_BLOCK_RE = re.compile(r"<(?:think|thought|reasoning)>[\s\S]*?</(?:think|thought|reasoning)>", re.IGNORECASE)
UNCLOSED_THINK_RE = re.compile(r"<(?:think|thought|reasoning)>[\s\S]*$", re.IGNORECASE)
LOW_QUALITY_MARKERS = (
    "insufficient to",
    "content is insufficient",
    "no substantive data",
    "does not contain",
    "not relevant to",
    "no relevant information",
    "unable to extract",
    "completely unrelated",
    "boilerplate",
    "footer text",
    "cookie consent",
    "cookie banner",
    "cookie notice",
    "copyright notice",
    "copyright footer",
    "all rights reserved",
)


def strip_thinking(text):
    """Strip <think>/<thought>/<reasoning> blocks from reasoning-model outputs."""
    if text is None:
        return ""
    cleaned = THINK_BLOCK_RE.sub("", str(text))
    cleaned = UNCLOSED_THINK_RE.sub("", cleaned)
    return cleaned.strip()


def is_low_quality(summary):
    """Return True if an extracted finding summary is boilerplate or non-substantive."""
    if not isinstance(summary, str) or len(summary.strip()) < 20:
        return True
    lowered = summary.lower()
    return any(marker in lowered for marker in LOW_QUALITY_MARKERS)


def search_web_urls(query, max_results=6, searxng_url="", proxy=None):
    """Search public web results via SearXNG (if configured) or DDGS fallback."""
    clean_query = str(query or "").strip()
    if not clean_query:
        return []
    limit = max(1, min(15, int(max_results or 6)))
    results = []

    searx_base = str(searxng_url or "").strip().rstrip("/")
    if searx_base:
        try:
            endpoint = f"{searx_base}/search?format=json&q={urllib.parse.quote(clean_query)}"
            req = urllib.request.Request(endpoint, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                payload = json.loads(resp.read(1024 * 1024).decode("utf-8", errors="replace"))
            for item in (payload.get("results") or [])[:limit]:
                href = str(item.get("url") or "").strip()
                if href.startswith(("http://", "https://")):
                    results.append({
                        "title": str(item.get("title") or href).strip()[:160],
                        "url": href,
                        "snippet": str(item.get("content") or "").strip()[:400],
                    })
            if results:
                return results
        except Exception:
            pass

    if DDGS is None:
        raise ResearchError("ddgs is required for web search when searxng_url is not configured.")
    # The free engines often return nothing on one try and answer the next.
    raw_items = []
    for attempts_left in (1, 0):
        try:
            with DDGS(proxy=proxy or None) as ddgs:
                raw_items = list(ddgs.text(clean_query, max_results=limit))
        except Exception:
            if not attempts_left:
                raise
        if raw_items or not attempts_left:
            break
        time.sleep(1)
    for item in raw_items:
        href = str(item.get("href") or item.get("url") or "").strip()
        if href.startswith(("http://", "https://")):
            results.append({
                "title": str(item.get("title") or href).strip()[:160],
                "url": href,
                "snippet": str(item.get("body") or item.get("snippet") or "").strip()[:400],
            })
    return results


class ResearchError(ValueError):
    pass


def _is_blocked_ip(ip_obj):
    return not ip_obj.is_global or ip_obj.is_multicast or ip_obj.is_reserved


def validate_public_url(raw_url):
    url = str(raw_url or "").strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ResearchError("Provide a valid http:// or https:// URL.")
    host = parsed.hostname.strip().lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".local"):
        raise ResearchError("Local and private network URLs are blocked.")
    try:
        ip = ipaddress.ip_address(host)
        if _is_blocked_ip(ip):
            raise ResearchError("Private or reserved IP addresses are blocked.")
        return url
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as error:
        raise ResearchError(f"Could not resolve host '{host}'.") from error
    if not infos:
        raise ResearchError(f"Could not resolve host '{host}'.")
    for info in infos:
        addr = info[4][0]
        try:
            ip = ipaddress.ip_address(addr.split("%", 1)[0])
        except ValueError:
            continue
        if _is_blocked_ip(ip):
            raise ResearchError("Private or reserved network destinations are blocked.")
    return url


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        validate_public_url(resolved)
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def _download_url(raw_url, max_bytes=MAX_HTML_BYTES, timeout=20):
    safe_url = validate_public_url(raw_url)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    request = urllib.request.Request(safe_url, headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"})
    try:
        with opener.open(request, timeout=timeout) as response:
            final_url = response.geturl()
            content_type = (response.headers.get("Content-Type") or "").lower()
            cap = MAX_PDF_BYTES if "application/pdf" in content_type or final_url.lower().endswith(".pdf") else max_bytes
            data = response.read(cap + 1)
            if len(data) > cap:
                raise ResearchError(f"Remote resource exceeds the {round(cap / (1024 * 1024))} MiB limit.")
            return final_url, content_type, data
    except ResearchError:
        raise
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ResearchError(f"Failed to fetch URL: {error}") from error


def _extract_youtube_transcript(url, html_text, max_chars):
    title_match = re.search(r"<title>(.*?)</title>", html_text, re.IGNORECASE | re.DOTALL)
    title = html_lib.unescape(title_match[1]).replace(" - YouTube", "").strip() if title_match else "YouTube Video"
    marker = '"captionTracks":'
    idx = html_text.find(marker)
    if idx < 0:
        raise ResearchError("No captions/transcript available for this YouTube video.")
    decoder = json.JSONDecoder()
    try:
        tracks, _ = decoder.raw_decode(html_text, idx + len(marker))
    except ValueError as error:
        raise ResearchError("Could not parse YouTube caption tracks.") from error
    if not isinstance(tracks, list) or not tracks:
        raise ResearchError("No captions found for this YouTube video.")

    chosen = next((t for t in tracks if str(t.get("languageCode", "")).startswith("en")), tracks[0])
    base_url = chosen.get("baseUrl")
    if not base_url:
        raise ResearchError("Caption URL unavailable for this video.")
    _, _, xml_bytes = _download_url(base_url, max_bytes=MAX_HTML_BYTES, timeout=15)
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as error:
        raise ResearchError("Could not parse YouTube transcript XML.") from error
    lines = []
    for node in root.findall(".//text"):
        text = html_lib.unescape("".join(node.itertext())).replace("\n", " ").strip()
        if text:
            lines.append(text)
    transcript = "\n".join(lines)
    if not transcript:
        raise ResearchError("YouTube transcript was empty.")
    return {
        "url": url,
        "kind": "youtube",
        "title": title[:160],
        "content": transcript[:max_chars],
        "truncated": len(transcript) > max_chars,
    }


def _extract_pdf_text(url, pdf_bytes, max_chars):
    if pymupdf is None:
        raise ResearchError("PyMuPDF is not installed to read remote PDFs.")
    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as pdf:
            title = (pdf.metadata or {}).get("title") or Path(urllib.parse.urlparse(url).path).name or "Remote PDF"
            pages = []
            total_len = 0
            for idx, page in enumerate(pdf, 1):
                raw_txt = page.get_text(sort=True).strip()
                txt = re.sub(r"[ \t]{2,}", " ", raw_txt)
                txt = re.sub(r"\n{3,}", "\n\n", txt)
                if txt:
                    block = f"## Page {idx}\n{txt}"
                    pages.append(block)
                    total_len += len(block)
                    if total_len >= max_chars + 1000:
                        break
            full = "\n\n".join(pages)
            return {
                "url": url,
                "kind": "pdf",
                "title": str(title).strip()[:160],
                "pages": len(pdf),
                "content": full[:max_chars],
                "truncated": len(full) > max_chars,
            }
    except Exception as error:
        raise ResearchError(f"Could not extract text from remote PDF: {error}") from error


def _table_to_markdown(table_tag):
    rows = []
    for tr in table_tag.find_all("tr")[:40]:
        cells = [
            " ".join(cell.get_text(" ", strip=True).split()).replace("|", "\\|")[:120]
            for cell in tr.find_all(["th", "td"])[:12]
        ]
        if any(cells):
            rows.append(cells)
    if not rows:
        return ""
    width = max(len(r) for r in rows)
    norm = [r + [""] * (width - len(r)) for r in rows]
    lines = [
        "| " + " | ".join(norm[0]) + " |",
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    for row in norm[1:]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _html_to_markdown(url, html_bytes, max_chars):
    if BeautifulSoup is None:
        raise ResearchError("beautifulsoup4 is required for web article extraction.")
    soup = BeautifulSoup(html_bytes, "html.parser")
    title = soup.title.get_text(" ", strip=True)[:160] if soup.title else url
    for tag in soup.find_all(["script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form", "iframe", "button"]):
        tag.decompose()
    for selector in (
        "[role='navigation']", "[role='banner']", "[role='complementary']", "[role='search']",
        ".mw-editsection", ".mw-jump-link", ".navbox", ".vertical-navbox", ".catlinks",
        ".printfooter", ".vector-dropdown", ".vector-page-toolbar", ".vector-header-container",
        ".interlanguage-link", "#p-lang-btn", "#toc", ".toc", ".cookie-banner", ".cookie-notice",
    ):
        for noisy in soup.select(selector):
            noisy.decompose()
    root = (
        soup.select_one("#mw-content-text .mw-parser-output")
        or soup.find("article")
        or soup.find("main")
        or soup.body
        or soup
    )
    blocks = []
    seen = set()

    for element in root.find_all(["h1", "h2", "h3", "h4", "p", "pre", "blockquote", "ul", "ol", "table"]):
        if element.find_parent(["table", "pre", "ul", "ol", "blockquote"]) is not None:
            continue
        name = element.name
        block = ""
        if name in {"h1", "h2", "h3", "h4"}:
            txt = " ".join(element.get_text(" ", strip=True).split())
            if txt:
                block = f"{'#' * int(name[1])} {txt}"
        elif name == "pre":
            code = element.get_text("\n", strip=False).strip("\n")
            if code:
                block = f"```\n{code[:2500]}\n```"
        elif name == "blockquote":
            txt = " ".join(element.get_text(" ", strip=True).split())
            if txt:
                block = f"> {txt}"
        elif name in {"ul", "ol"}:
            items = []
            for idx, li in enumerate(element.find_all("li", recursive=False)[:40], 1):
                txt = " ".join(li.get_text(" ", strip=True).split())
                if txt:
                    prefix = f"{idx}." if name == "ol" else "-"
                    items.append(f"{prefix} {txt}")
            block = "\n".join(items)
        elif name == "table":
            block = _table_to_markdown(element)
        else:
            txt = " ".join(element.get_text(" ", strip=True).split())
            if txt:
                block = txt
        if block and block not in seen:
            seen.add(block)
            blocks.append(block)
    full = "\n\n".join(blocks)
    return {
        "url": url,
        "kind": "web",
        "title": title,
        "content": full[:max_chars],
        "truncated": len(full) > max_chars,
    }


def fetch_source(raw_url, max_chars=8000):
    limit = max(500, min(24000, int(max_chars or 8000)))
    final_url, content_type, data = _download_url(raw_url)
    if YOUTUBE_RE.search(final_url):
        return _extract_youtube_transcript(final_url, data.decode("utf-8", errors="replace"), limit)
    if "application/pdf" in content_type or data.startswith(b"%PDF-"):
        return _extract_pdf_text(final_url, data, limit)
    if "text/plain" in content_type or "text/markdown" in content_type or "application/json" in content_type:
        text = data.decode("utf-8-sig", errors="replace")
        return {
            "url": final_url,
            "kind": "text",
            "title": Path(urllib.parse.urlparse(final_url).path).name or final_url,
            "content": text[:limit],
            "truncated": len(text) > limit,
        }
    return _html_to_markdown(final_url, data, limit)


def _clean_title(raw):
    if not isinstance(raw, str):
        raise ResearchError("Provide a report title.")
    cleaned = "".join(ch for ch in raw.strip() if unicodedata.category(ch) not in {"Cc", "Cf", "Cs"})
    if not cleaned or len(cleaned) > 160:
        raise ResearchError("Provide a title between 1 and 160 characters.")
    return cleaned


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

    def save(self, title, summary, markdown, citations="", stats=None, publish=False):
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
            "published": bool(publish),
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
                parts.append(f"{idx}. [{cite['title']}]({cite['url']})")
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
