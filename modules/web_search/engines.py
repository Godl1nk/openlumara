# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 16:20 +08:00 harness:Claude
"""Takes turns between free search engines. They refuse an address that asks too much, so one that refuses gets a rest."""

import html
import json
import re
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from functools import partial
from urllib.parse import quote

import primp

ENGINES = {
    "text": ("duckduckgo", "brave", "yahoo", "startpage"),
    "news": ("duckduckgo", "bing", "yahoo"),
    "images": ("duckduckgo", "bing"),
    "videos": ("duckduckgo",),
    "books": ("annasarchive",),
}
REST_SECONDS = 600
SLOW_SECONDS = 1
MAX_SNIPPET_CHARS = 400
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
OPERATORS = re.compile(r'["“”]|\b(?:site|filetype|intitle|inurl):\S+')
AD_LINK = re.compile(r"https?://(?:[\w-]+\.)*(?:bing|google|duckduckgo|yahoo)\.[a-z.]+/(?:aclick|aclk|ck/|cbclk|y\.js|url|search)")
EXA_RESULT = re.compile(r"Title: (.*)\nURL: (\S+)\n(?:Published: ([\d-]{10})?.*\n)?(?:Author: .*\n)?(?:Highlights|Text):(.*)", re.S)

_last_asked = {}
_rests_until = {}


class SearchError(Exception):
    pass


def search(ddgs, kind, query, max_results=10, page=1, backend="auto", region="us-en", timelimit=None, proxy=None, **options):
    """results of the first engine that answers, as DDGS returns them. Exa and Wikipedia are the backup for text"""
    timelimit = {"day": "d", "week": "w", "month": "m", "year": "y"}.get(timelimit, timelimit) or None
    if (kind, timelimit) == ("news", "y"):
        timelimit = None  # news engines know no years
    if not re.fullmatch(r"[a-z]{2}-[a-z]{2,3}", str(region).lower()):
        region = "us-en"  # anything else crashes some engines
    options.update(max_results=max_results, page=page, region=region, timelimit=timelimit)

    names = sorted(ENGINES[kind], key=lambda name: (name != backend, _last_asked.get((name, kind), 0)))
    engines = [partial(_ask_engine, ddgs, name, kind, options) for name in names]
    awake = [engine for name, engine in zip(names, engines) if time.time() >= _rests_until.get((name, kind), 0)]
    client = primp.Client(proxy=proxy, timeout=10, headers={"User-Agent": "Mozilla/5.0 (compatible; OpenLumara/1.0)"})
    without_operators = " ".join(OPERATORS.sub(" ", query).split()) or query

    if awake and (results := _first_answer(awake, query)):
        return results[:max_results]
    if kind == "text" and (results := _first_answer([partial(_ask_exa, client, max_results, page)], query)):
        return results
    time.sleep(2 if awake else 0)  # some answer nothing at first and everything a moment later
    if results := _first_answer(engines, without_operators):
        return results[:max_results]
    if kind == "text" and page == 1 and (results := _first_answer([partial(_ask_wikipedia, client, max_results)], without_operators)):
        return results
    raise SearchError("No search engine found anything. Try other or fewer words, or try again in a few minutes.")


def _first_answer(finders, query):
    """asks one after the other, without waiting long for a slow one"""
    pool, left, asked = ThreadPoolExecutor(len(finders)), list(finders), set()
    try:
        while left or asked:
            if left:
                asked.add(pool.submit(left.pop(0), query))
            answered, asked = wait(asked, SLOW_SECONDS if left else None, FIRST_COMPLETED)
            for answer in answered:
                if not answer.exception() and answer.result():
                    return answer.result()
        return []
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _ask_engine(ddgs, name, kind, options, query):
    _last_asked[name, kind] = time.time()
    _rests_until[name, kind] = time.time() + REST_SECONDS
    found = getattr(ddgs, kind)(query, backend=name, **options)  # fails when it finds nothing
    _rests_until[name, kind] = 0
    results = [item for item in found if not AD_LINK.match(str(item.get("href") or item.get("url") or ""))]
    if kind in ("text", "news"):
        results = [{**{key: item[key] for key in ("title", "href", "url", "date", "source") if item.get(key)},
                    "body": _snippet(item.get("body"))} for item in results]
    return results


def _ask_exa(client, max_results, page, query):
    """https://docs.exa.ai/reference/exa-mcp: free without a key, up to a limit"""
    answer = client.post("https://mcp.exa.ai/mcp?tools=web_search_exa", headers={"Accept": "application/json, text/event-stream"}, json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "web_search_exa", "arguments": {"query": query, "numResults": max_results * page}}})
    text = json.loads(re.search(r"^(?:data: )?(\{.*)", answer.text, re.M)[1])["result"]["content"][0]["text"]
    found = [EXA_RESULT.match(part) for part in re.split(r"^(?=Title: .*\nURL: )", text, flags=re.M) if part.strip()]
    return [{"title": part[1], "href": part[2], **({"date": part[3]} if part[3] else {}), "body": _snippet(part[4])}
            for part in found[max_results * (page - 1):] if part]


def _ask_wikipedia(client, max_results, query):
    site = f"https://{'zh' if CJK.search(query) else 'en'}.wikipedia.org"
    answer = client.get(f"{site}/w/api.php", params={
        "action": "query", "list": "search", "format": "json", "srlimit": str(max_results), "srsearch": query})
    return [{"title": item["title"], "href": f"{site}/wiki/{quote(item['title'].replace(' ', '_'))}",
             "body": _snippet(html.unescape(re.sub(r"<[^>]+>", "", item["snippet"])))} for item in json.loads(answer.text)["query"]["search"]]


def _snippet(text):
    return " ".join(str(text or "").split())[:MAX_SNIPPET_CHARS]
