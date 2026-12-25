# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 14:30 +08:00 harness:Claude
"""Searches the web and reads pages, PDFs, Stack Exchange questions and video captions."""

import http.client
import ipaddress
import json
import math
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from functools import partial
from itertools import accumulate
from pathlib import PurePosixPath

import pymupdf
from bs4 import BeautifulSoup, NavigableString
from bs4.element import PreformattedString
from ddgs import DDGS
from youtube_transcript_api import CouldNotRetrieveTranscript, IpBlocked, RequestBlocked, YouTubeTranscriptApi

from .reports import ResearchError

USER_AGENT = "Mozilla/5.0 (compatible; OpenLumaraResearch/1.0)"
MAX_PAGE_BYTES = 4 * 1024 * 1024
MAX_PDF_BYTES = 24 * 1024 * 1024
MAX_SECONDS = 30
CJK = r"\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af"

VIDEO = re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([\w-]{11})")
QUESTION = re.compile(
    r"https?://(?:www\.)?((?:[\w-]+\.)?(?:stackoverflow|stackexchange|superuser|serverfault|askubuntu|mathoverflow)"
    r"\.(?:com|net))/(?:questions|q)/(\d+)")
AD_LINK = re.compile(r"https?://(?:[\w-]+\.)*(?:bing|google|duckduckgo|yahoo)\.[a-z.]+/(?:aclick|aclk|ck/|cbclk|y\.js|url|search)")

NOISE = ["script", "style", "noscript", "svg", "nav", "footer", "aside", "iframe", "button", "select", "template",
         "input", "textarea", "[role=navigation]", "[role=banner]", "[role=complementary]", "[role=search]",
         ".mw-editsection", ".navbox", ".catlinks", ".toc", "#toc", ".cookie-banner", ".cookie-notice"]
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
BLOCKS = {*HEADINGS, "p", "pre", "blockquote", "ul", "ol", "li", "dl", "dt", "dd", "table", "tr", "td", "th", "div",
          "section", "article", "main", "header", "form", "fieldset", "figure", "figcaption", "details", "summary"}

SEARCH_ENGINES = {"text": ("duckduckgo", "brave", "yahoo", "startpage", "mojeek"), "news": ("duckduckgo", "bing", "yahoo")}
SLOW_SECONDS = 1
_last_answer = {}
_skip_until = {}


# --- search

# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 11:05 +08:00 harness:Claude
def search_web(query, limit=8, searxng_url="", kind="text", recent=""):
    """results of the first search engine that answers; Wikipedia is the backup when none does

    kind: text or news. recent: day, week, month or year"""
    names = sorted(SEARCH_ENGINES[kind], key=lambda name: -_last_answer.get((name, kind), 0))
    engines = [partial(_search_engine, name, kind, recent) for name in names]
    if searxng_url:
        engines.insert(0, partial(_search_searxng, searxng_url.strip().rstrip("/"), kind, recent))
    without_operators = " ".join(re.sub(r'["“”]|\b(?:site|filetype|intitle|inurl):\S+', " ", query).split()) or query
    attempts = [(query, 0, engines), (without_operators, 2, engines)]
    if kind == "text" and not recent:
        attempts.append((without_operators, 0, [_search_wikipedia]))
    # free engines often answer nothing at first and everything a moment later
    for wording, pause, finders in attempts:
        time.sleep(pause)
        results, problem = _first_answer(finders, wording, limit)
        if results:
            return results[:limit]
    raise ResearchError(f"No search engine answered: {str(problem)[:160]}")


def _first_answer(finders, query, limit):
    """asks one engine after the other, without waiting long for a slow one"""
    pool, left, asked, problem = ThreadPoolExecutor(len(finders)), list(finders), set(), "nothing found"
    try:
        while left or asked:
            if left:
                asked.add(pool.submit(_clean_results, left.pop(0), query, limit))
            answered, asked = wait(asked, SLOW_SECONDS if left else None, FIRST_COMPLETED)
            for answer in answered:
                if answer.exception():
                    problem = answer.exception()
                elif answer.result():
                    return answer.result(), None
        return [], problem
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _clean_results(find, query, limit):
    results = []
    for item in find(query, limit):
        url = str(item.get("href") or item.get("url") or "").strip()
        if not url.startswith(("http://", "https://")) or AD_LINK.match(url):
            continue
        date = str(item.get("date") or item.get("publishedDate") or "")[:10]
        results.append({"url": url, "title": str(item.get("title") or url).strip()[:160],
                        "snippet": str(item.get("body") or item.get("content") or "").strip()[:400],
                        **({"date": date} if date else {})})
    return results


def _search_engine(name, kind, recent, query, limit):
    if time.time() < _skip_until.get(name, 0):
        raise ResearchError(f"{name} can't be reached")
    began = time.monotonic()
    try:
        timelimit = None if (kind, recent) == ("news", "year") else recent[:1] or None  # news engines know no years
        found = getattr(DDGS(timeout=6), kind)(query, max_results=limit, backend=name, timelimit=timelimit)
    except Exception:
        if time.monotonic() - began > 4:
            _skip_until[name] = time.time() + 600
        raise
    _last_answer[name, kind] = time.time()
    return found


def _search_searxng(base, kind, recent, query, limit):
    options = urllib.parse.urlencode({
        "format": "json", "q": query, "categories": "news" if kind == "news" else "general", **({"time_range": recent} if recent else {})})
    request = urllib.request.Request(f"{base}/search?{options}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response).get("results") or []


def _search_wikipedia(query, limit):
    site = f"https://{'zh' if re.search(f'[{CJK}]', query) else 'en'}.wikipedia.org"
    options = urllib.parse.urlencode({"action": "query", "list": "search", "format": "json", "srlimit": limit, "srsearch": query})
    found = json.loads(_download(f"{site}/w/api.php?{options}")[2])["query"]["search"]
    return [{"url": f"{site}/wiki/{urllib.parse.quote(item['title'].replace(' ', '_'))}", "title": item["title"],
             "body": BeautifulSoup(item["snippet"], "html.parser").get_text()} for item in found]


# --- download

def _connect_public(address, timeout=None, source_address=None):
    """checks the address it really connects to, so a name can't be pointed at the local network in between"""
    problem = OSError("no address found")
    for *_, found in socket.getaddrinfo(*address, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(found[0].split("%", 1)[0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise ResearchError("Local and private network addresses are blocked.")
        try:
            return socket.create_connection(found[:2], timeout, source_address)
        except OSError as error:
            problem = error
    raise problem


class _PublicHTTP(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _connect_public


class _PublicHTTPS(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _connect_public


class _PublicOnly(urllib.request.HTTPHandler, urllib.request.HTTPSHandler):
    def http_open(self, request):
        return self.do_open(_PublicHTTP, request)

    def https_open(self, request):
        return self.do_open(_PublicHTTPS, request)


def _download(url):
    """returns the final address, content type and bytes of a public http(s) link"""
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        raise ResearchError("Provide a valid http:// or https:// URL.")
    # built by hand: the default opener would also follow file: and ftp: links
    opener = urllib.request.OpenerDirector()
    for handler in (_PublicOnly, urllib.request.HTTPRedirectHandler, urllib.request.HTTPErrorProcessor,
                    urllib.request.HTTPDefaultErrorHandler, urllib.request.HTTPCookieProcessor, urllib.request.UnknownHandler):
        opener.add_handler(handler())
    parts = urllib.parse.urlsplit(url)
    plain_url = urllib.parse.urlunsplit(parts._replace(
        path=urllib.parse.quote(parts.path, safe="/%:@!$&'()*+,;=~"), query=urllib.parse.quote(parts.query, safe="/?%:@!$&'()*+,;=~"), fragment=""))
    request = urllib.request.Request(plain_url, headers={
        "User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9,*;q=0.5", "Accept-Encoding": "gzip"})
    deadline = time.monotonic() + MAX_SECONDS
    try:
        with opener.open(request, timeout=15) as response:
            content_type = (response.headers.get("Content-Type") or "").lower()
            is_pdf = "application/pdf" in content_type or response.geturl().lower().endswith(".pdf")
            limit = MAX_PDF_BYTES if is_pdf else MAX_PAGE_BYTES
            data = bytearray()
            while len(data) <= limit and time.monotonic() < deadline and (chunk := response.read(65536)):
                data += chunk
            if response.headers.get("Content-Encoding") == "gzip":
                data = zlib.decompressobj(31).decompress(bytes(data), limit + 1)
            final_url = response.geturl()
    except urllib.error.HTTPError as error:
        refused = error.code in (401, 402, 403, 429, 451)
        raise ResearchError(f"The site {'refused to show' if refused else 'could not show'} this page (HTTP {error.code}).") from error
    except (OSError, http.client.HTTPException, zlib.error, UnicodeError) as error:
        raise ResearchError(f"Could not open the page: {error}") from error
    if is_pdf and len(data) > limit:
        raise ResearchError(f"This PDF is larger than {limit // 1024 ** 2} MB.")
    return final_url, content_type, bytes(data[:limit])


# --- reading

def read_page(url, max_chars=8000, focus=""):
    """clean text of a link; from a long one, the parts that fit `focus` best"""
    url = str(url or "").strip()
    try:
        limit = max(500, min(24000, int(max_chars or 8000)))
    except (TypeError, ValueError):
        limit = 8000
    video, question = VIDEO.search(url), QUESTION.match(url)
    if video:
        page = _read_video(url, video[1])
    elif question:
        page = _read_question(url, *question.groups())
    else:
        page = _read_file(*_download(url))
    text = page["content"]
    return {**page, "title": " ".join(page["title"].split())[:160] or page["url"],
            "content": shorten(text, limit, focus), "truncated": len(text) > limit}


def _read_file(url, content_type, data):
    name = PurePosixPath(urllib.parse.urlsplit(url).path).name or url
    if data.startswith(b"%PDF-"):
        return _read_pdf(url, name, data)
    if "html" in content_type or not content_type or data[:500].lstrip().lower().startswith((b"<!doctype html", b"<html")):
        return _read_html(url, data)
    if content_type.startswith("text/") or "json" in content_type or "xml" in content_type:
        return {"url": url, "kind": "text", "title": name, "content": data.decode("utf-8-sig", errors="replace").strip()}
    raise ResearchError(f"Research can't read this kind of file ({content_type.partition(';')[0]}).")


def _read_pdf(url, name, data):
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            pages = [re.sub(r"[ \t]{2,}", " ", page.get_text(sort=True)).strip() for page in pdf.pages(0, min(len(pdf), 200))]
            title = (pdf.metadata or {}).get("title") or name
    except Exception as error:
        raise ResearchError(f"Could not read this PDF: {error}") from error
    text = "\n\n".join(f"## Page {number}\n\n{page}" for number, page in enumerate(pages, 1) if page)
    if not text:
        raise ResearchError("This PDF has no text, only pictures.")
    return {"url": url, "kind": "pdf", "title": title, "content": text, "pages": len(pages)}


def _read_video(url, video_id):
    try:
        about = json.loads(_download(f"https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={video_id}")[2])
        title = f"{about['title']} ({about['author_name']})"
    except (ResearchError, ValueError, KeyError):
        title = "YouTube video"
    try:
        tracks = list(YouTubeTranscriptApi().list(video_id))
        track = next((item for item in tracks if item.language_code.startswith("en")), tracks[0])
        minutes = {}
        for line in track.fetch():
            minutes.setdefault(int(line.start // 60), []).append(" ".join(line.text.split()))
    except (RequestBlocked, IpBlocked) as error:
        raise ResearchError(f"YouTube doesn't let this server read the captions of '{title}' right now.") from error
    except (CouldNotRetrieveTranscript, IndexError) as error:
        raise ResearchError(f"'{title}' has no captions to read.") from error
    except Exception as error:
        raise ResearchError(f"Could not read the captions of '{title}': {str(error)[:160]}") from error
    text = "\n\n".join(f"[{minute}:00] {' '.join(lines)}" for minute, lines in minutes.items())
    return {"url": url, "kind": "youtube", "title": title, "content": text}


def _read_question(url, site, question_id):
    """Stack Exchange blocks page readers but has an open API for this"""
    base = f"https://api.stackexchange.com/2.3/questions/{question_id}"
    try:
        question = json.loads(_download(f"{base}?site={site}&filter=withbody")[2])["items"][0]
        answers = json.loads(_download(f"{base}/answers?site={site}&filter=withbody&order=desc&sort=votes&pagesize=5")[2])["items"]
    except (ValueError, KeyError, IndexError) as error:
        raise ResearchError("Could not read this question.") from error
    parts = [_html_to_text(BeautifulSoup(question["body"], "lxml"))]
    for answer in answers:
        accepted = ", accepted" if answer.get("is_accepted") else ""
        parts.append(f"## Answer ({answer['score']} votes{accepted})\n\n{_html_to_text(BeautifulSoup(answer['body'], 'lxml'))}")
    title = BeautifulSoup(question["title"], "html.parser").get_text()
    return {"url": url, "kind": "question", "title": title, "content": "\n\n".join(parts)}


def _read_html(url, data):
    soup = BeautifulSoup(data, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    described = _description(soup)
    for noisy in soup.select(", ".join(NOISE)):
        noisy.decompose()
    for header in soup.find_all("header"):
        if not header.find_parent(["article", "main"]):
            header.decompose()
    root = soup.select_one("#mw-content-text .mw-parser-output") or soup.find("main") or soup.find(attrs={"role": "main"}) or soup.body or soup
    article = max(root.find_all("article"), key=lambda tag: len(tag.get_text()), default=root)
    if len(article.get_text()) > len(root.get_text()) / 2:
        root = article
    text = _html_to_text(root)
    # pages drawn by scripts often still describe themselves for search engines
    if len(text) < 400 and described not in text:
        text = f"{described}\n\n{text}".strip()
    if not text:
        raise ResearchError("The page has no readable text. It may need a real browser.")
    return {"url": url, "kind": "web", "title": title, "content": text}


def _description(soup):
    found = []
    for tag in soup.find_all("script", type="application/ld+json")[:10]:
        try:
            items = [json.loads(tag.get_text())]
        except ValueError:
            continue
        while items and len(found) < 50:
            item = items.pop()
            if isinstance(item, dict):
                found += [item[key] for key in ("articleBody", "description") if isinstance(item.get(key), str)]
            items += item.values() if isinstance(item, dict) else item if isinstance(item, list) else ()
    for options in ({"name": "description"}, {"property": "og:description"}):
        tag = soup.find("meta", attrs=options)
        found.append(tag.get("content", "") if tag else "")
    longest = max(found, key=len, default="")
    return " ".join(BeautifulSoup(longest, "html.parser").get_text(" ").split())


def _html_to_text(root):
    # every tag with a block somewhere inside, so plain text between blocks isn't lost
    holders = set()
    for tag in root.find_all(BLOCKS):
        for parent in tag.parents:
            if id(parent) in holders:
                break
            holders.add(id(parent))
    try:
        blocks = list(_blocks(root, holders))
    except RecursionError:
        blocks = root.get_text("\n").splitlines()
    seen = set()
    kept = []
    for block in blocks:
        if not block.strip() or (len(block) > 60 and block in seen):
            continue
        seen.add(block)
        kept.append(block)
    return "\n\n".join(kept)


def _blocks(node, holders):
    text_of = lambda tag: " ".join(tag.get_text(" " if id(tag) in holders else "").split())
    loose = []
    for child in node.children:
        if isinstance(child, NavigableString):
            loose.append("" if isinstance(child, PreformattedString) else child)
            continue
        if child.name not in BLOCKS and id(child) not in holders:
            loose.append(" " if child.name == "br" else child.get_text())
            continue
        yield " ".join("".join(loose).split())
        loose = []
        if child.name in HEADINGS:
            yield f"{'#' * int(child.name[1])} {text_of(child)}" if text_of(child) else ""
        elif child.name == "pre":
            yield f"```\n{child.get_text().strip()[:4000]}\n```"
        elif child.name == "blockquote":
            yield f"> {text_of(child)}"
        elif child.name in ("ul", "ol") and (items := _list_items(child, text_of)):
            yield "\n".join(items)
        elif child.name == "table" and not child.find("table"):
            yield _table(child, text_of)
        elif id(child) in holders:
            yield from _blocks(child, holders)
        else:
            yield text_of(child)
    yield " ".join("".join(loose).split())


def _list_items(tag, text_of):
    items = [text_of(item) for item in tag.find_all("li", recursive=False)]
    if any(len(item) > 600 for item in items):
        return []  # a layout of cards: read as normal blocks
    return [f"{number}. {item}" if tag.name == "ol" else f"- {item}" for number, item in enumerate(items, 1) if item]


def _table(tag, text_of):
    rows = [[text_of(cell).replace("|", "\\|")[:300] for cell in row.find_all(["th", "td"])[:14]] for row in tag.find_all("tr")[:200]]
    rows = [row for row in rows if any(row)]
    if not rows:
        return ""
    width = max(map(len, rows))
    lines = [f"| {' | '.join(row + [''] * (width - len(row)))} |" for row in rows]
    return "\n".join([lines[0], "|" + " --- |" * width, *lines[1:]])


# --- picking the useful part of a long page

def _words(text):
    text = text.lower()
    # Chinese, Japanese and Korean have no spaces between words, so pairs of characters stand in for them
    return set(re.findall(rf"[^\W_{CJK}]{{3,}}", text)) | set(re.findall(rf"(?=([{CJK}]{{2}}))", text))


def shorten(text, limit, focus=""):
    """fits text in `limit`: its opening plus the parts that share the most telling words with `focus`"""
    if len(text) <= limit:
        return text
    pieces = []
    for block in text.split("\n\n"):
        while len(block) > 1500:
            cut = max(block.rfind("\n", 0, 1500), block.rfind(". ", 0, 1500) + 1, 750)
            pieces.append(block[:cut])
            block = block[cut:].lstrip()
        pieces.append(block)
    wanted = _words(focus)
    shared = [wanted & _words(piece) for piece in pieces]
    spread = Counter(word for words in shared for word in words)
    worth = [sum(math.log(1 + len(pieces) / spread[word]) for word in words) for words in shared]
    # what follows a matching heading belongs to it
    worth = [own + before / 2 for own, before in zip(worth, [0, *worth])]
    keep, room = set(), limit
    opening = list(accumulate(len(piece) + 8 for piece in pieces))
    first = [index for index, end in enumerate(opening) if end <= limit * .15]
    best = [index for index in sorted(range(len(pieces)), key=lambda index: -worth[index]) if worth[index]]
    for index in dict.fromkeys([*first, *best]):
        if len(pieces[index]) + 8 <= room:
            keep.add(index)
            room -= len(pieces[index]) + 8
    if not best or not keep:
        return text[:limit]
    shortened = []
    for index in sorted(keep):
        if index and index - 1 not in keep:
            shortened.append("[…]")
        shortened.append(pieces[index])
    return "\n\n".join(shortened)
