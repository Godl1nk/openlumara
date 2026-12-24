# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 15:30 +08:00 harness:Claude
"""Turns the [n] a model writes into links to pages that were really read, and removes every other link."""

import re

from .reports import link_target

URL = r"https?://(?:[^\s()<>\[\]|]|\([^\s()<>]*\))+"
CODE = r"```.*?(?:```|\Z)|`[^`\n]+`"
LINK = re.compile(rf"({CODE})|!?\[((?:\[[^\[\]]*\]|[^\[\]])*)\]\(\s*<?({URL})>?[^()\n]*\)|<?({URL})>?", re.S)
MARK = re.compile(
    rf"({CODE})|[ \t]*(?:\[|【)\^?(?:(?:source|note)s?\s*)?(\d{{1,3}}(?:\s*[,;–-]\s*\^?\d{{1,3}})*)(?:\]|】)(?!\()", re.S | re.I)
OWN_LIST = re.compile(
    r"\n+(?:#{1,6}[ \t]*|\*\*)(?:sources|references|bibliography|citations|works cited|参考\S*|參考\S*|来源|來源)[*: \t]*"
    r"(?:\n(?!#{1,6}\s).*)*\Z", re.I)


def same_page(url):
    """one form for links that lead to the same page"""
    url = re.sub(r"[?&](?:utm_\w+|fbclid|gclid|ref)=[^&#]*", "", url.partition("#")[0])
    return re.sub(r"^https?://(?:www\.)?", "", url).rstrip("/").lower()


def find_links(text):
    return {same_page(url.rstrip(".,;:!?'\"*")) for url in re.findall(URL, text)}


def links_to_marks(text, sources, seen=()):
    """links to a source become its [n]; of the rest only those that stood on a page we read (`seen`) stay"""
    numbers = {same_page(source["url"]): number for number, source in enumerate(sources, 1)}

    def swap(match):
        code, label, linked, bare = match.groups()
        if code:
            return code
        address = linked or bare.rstrip(".,;:!?'\"*")
        page = same_page(address)
        number = numbers.get(page)
        if bare:
            rest = bare[len(address):]
            return f"[{number}]{rest}" if number else match[0] if page in seen else f"`{address}`{rest}"
        label = "" if re.fullmatch(r"[\[\]^\d\s]*", label) or label.startswith("http") else label
        if number:
            return f"{label} [{number}]".strip()
        return match[0] if label and page in seen and not match[0].startswith("!") else label

    return LINK.sub(swap, text)


def marks_to_links(text, sources):
    """numbers the sources in the order the text uses them and returns it with that list"""
    order = {}

    def swap(match):
        if match[1]:
            return match[1]
        wanted = []
        for part in re.split(r"[,;]", match[2]):
            ends = [int(number) for number in re.findall(r"\d+", part)]
            wanted += range(ends[0], ends[-1] + 1) if ends[-1] - ends[0] < 20 else ends
        if 0 in wanted:
            return match[0]  # an interval or an index
        links = [f"[[{order.setdefault(number, len(order) + 1)}]]({link_target(sources[number - 1]['url'])})"
                 for number in dict.fromkeys(wanted) if number <= len(sources)]
        space = " " if links and match[0][0] in " \t" else ""
        return space + "".join(links)

    text = MARK.sub(swap, OWN_LIST.sub("", text))
    return text, [sources[number - 1] for number in order]
