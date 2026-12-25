# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-25 13:29 +08:00 harness:Claude
"""Reads pages with the reader of our Research module, within the settings of the Web Reader."""

import asyncio
import re
import urllib.parse

from modules.http import ContentSanitizer

try:
    from user_modules.research import reader
except ImportError:
    reader = None  # without Research or its packages, module.py reads pages the way upstream does

# stand in for code and empty lines while the text is cleaned
CODE, GAP = "\ue000", "\ue001"


async def read(web, address, about="", max_chars=8000, links=False):
    allowed, problem = web._check_rate_limit()
    if not allowed:
        return web.result(problem, False)
    try:
        page = await asyncio.to_thread(
            reader.read_page, address, max_chars, about, check=lambda url: _permitted(web, url),
            allow_local=not web.config.get("block_local_network_access", True))
    except reader.ResearchError as error:
        return web.result(str(error), False)
    clean = _clean_code if page["kind"] == "text" else _clean
    answer = web._wrap_untrusted({}, source=f"webpage:{urllib.parse.urlsplit(page['url']).netloc}")
    answer["web_content"] = {"title": _clean_code(page["title"]), "url": page["url"], "truncated": page["truncated"],
                             "content": web._censor_ip(clean(page["content"]))}
    if links:
        answer["web_content"]["links"] = [{**link, "title": _clean_code(link["title"])} for link in page.get("links", [])]
    return web.result({**answer, "cite": "end each point from here with link to page: [site name](url)"})


def _permitted(web, url):
    """the address to open, checked again for every redirect"""
    if web.config.get("https_only", True) and url.lower().startswith("http://"):
        url = "https://" + url[7:]
    allowed, problem = web._validate_url_format(url)
    if allowed:
        allowed, problem = web._check_domain_policy(urllib.parse.urlsplit(url).hostname)
    if not allowed:
        raise reader.ResearchError(problem)
    return url


def _clean(text):
    """the full cleaning of the HTTP module, which would squash code and join all paragraphs"""
    code = []

    def set_aside(block):
        code.append(_clean_code(block[0]))
        return f"{CODE}{len(code) - 1}{CODE}"

    text = re.sub(r"```.*?```", set_aside, re.sub(f"[{CODE}{GAP}]", "", text), flags=re.DOTALL)
    text = ContentSanitizer.sanitize(text.replace("\n\n", f"\n\n{GAP}")).replace(GAP, "\n")
    return re.sub(f"{CODE}([0-9]+){CODE}", lambda place: code[int(place[1])], text)


def _clean_code(text):
    text = ContentSanitizer.CONTROL_CHARS.sub("", ContentSanitizer._remove_zero_width(text))
    return ContentSanitizer._apply_paragraph_filter(ContentSanitizer._apply_injection_filters(text, "neutralize"))
