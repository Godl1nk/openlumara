# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:40 +08:00 harness:Claude
"""Search inside saved files, using a plain-text copy of each one."""

import json
import math
import re
import sqlite3
import threading
from bisect import bisect_right
from collections import Counter
from contextlib import closing
from functools import cache

from . import formats, office, scans

CATCH_UP_SECONDS = 4
MAX_SCANS_PER_FILE = 500
EASTERN_GAP = re.compile(r"(?<=[\u3040-\u30ff\u3400-\u9fff，。、；：！？]) (?=[\u3040-\u30ff\u3400-\u9fff，。、；：！？])")
QUOTE_WORD = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]|[^\s\u3040-\u30ff\u3400-\u9fff]+\s*")
QUOTE_SHARE = 0.6
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
MAX_FILE_CHARS = 4_000_000
MAX_SHEET_ROWS = 5000
MAX_TERMS = 12
HITS_PER_FILE = 3
NAME_WEIGHT = 3
SNIPPET_BEFORE = 50
SNIPPET_LENGTH = 170

SCHEMA = """
    CREATE TABLE IF NOT EXISTS text_index (
        document_id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
        revision INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS text_sections (
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        location INTEGER NOT NULL,
        text TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS text_sections_document ON text_sections (document_id);
    CREATE TABLE IF NOT EXISTS scanned_pages (
        document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        location INTEGER NOT NULL,
        words TEXT,
        PRIMARY KEY (document_id, location)
    );
"""


def file_sections(extension, content, max_bytes):
    """Yield (location, text), numbered like the pages, paragraphs, sheets, slides or lines of a read.
    The text is None for a scanned page or picture."""
    if extension == "pdf":
        with formats.open_pdf(content) as pdf:
            for number, page in enumerate(pdf, 1):
                yield number, None if formats.is_scan(page) else formats.page_text(page)
                formats.pause_between_pages()
    elif extension in formats.IMAGE_TYPES:
        yield 1, None
    elif extension == "docx":
        paragraphs = []
        word = formats.open_word(content, max_bytes=max_bytes)
        formats.paragraph_tree(word, paragraphs)
        yield from enumerate(formats.word_texts(word, paragraphs), 1)
    elif extension == "xlsx":
        with closing(office.open_xlsx(content, max_bytes=max_bytes, data_only=True, read_only=True)) as workbook:
            for number, sheet in enumerate(workbook.worksheets, 1):
                yield number, sheet.title
                for row in sheet.iter_rows(max_row=MAX_SHEET_ROWS, values_only=True):
                    yield number, " | ".join(office._format_cell_value(value) for value in row if value is not None)
    elif extension == "pptx":
        for number, slide in enumerate(office.open_pptx(content, max_bytes=max_bytes).slides, 1):
            yield number, office._slide_extract(slide, number)["text"]
    elif extension in formats.TEXT_FORMATS:
        yield from enumerate(formats.decode_text(content).splitlines(), 1)


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 22:00 +08:00 harness:Claude
def single_line(text):
    """One line of text. Chinese and Japanese sentences lose the gaps that line breaks put in them."""
    return EASTERN_GAP.sub("", " ".join(text.encode("utf-8", "replace").decode().split()))


def index_file(connection, document_id, max_bytes):
    row = connection.execute(
        "SELECT extension, revision, content FROM documents WHERE id = ?", (document_id,)
    ).fetchone()
    if row is None:
        return
    sections = []
    scanned = []
    remaining = MAX_FILE_CHARS
    try:
        for location, text in file_sections(row["extension"], row["content"], max_bytes):
            if text is None:
                scanned.append((document_id, location))
                continue
            text = single_line(text)[:remaining]
            if text:
                sections.append((document_id, location, text))
                remaining -= len(text)
            if not remaining:
                break
    except Exception:
        pass  # An unreadable file stays findable by name and by whatever text came out first.
    with connection:
        connection.execute("DELETE FROM text_sections WHERE document_id = ?", (document_id,))
        connection.execute("DELETE FROM scanned_pages WHERE document_id = ?", (document_id,))
        if connection.execute("SELECT 1 FROM documents WHERE id = ?", (document_id,)).fetchone():
            connection.executemany("INSERT INTO text_sections VALUES (?, ?, ?)", sections)
            connection.executemany("INSERT INTO scanned_pages (document_id, location) VALUES (?, ?)",
                                   scanned[:MAX_SCANS_PER_FILE])
            connection.execute("INSERT OR REPLACE INTO text_index VALUES (?, ?)", (document_id, row["revision"]))


def unread_files(connection):
    return [row["id"] for row in connection.execute(
        "SELECT id FROM documents LEFT JOIN text_index ON document_id = id "
        "WHERE text_index.revision IS NOT documents.revision ORDER BY modified DESC"
    )]


def waiting(connection):
    """What a search cannot see yet."""
    counts = {
        "unindexed": len(unread_files(connection)),
        "scans_waiting": connection.execute("SELECT count(*) FROM scanned_pages WHERE words IS NULL").fetchone()[0]
        if scans.reader_command() else 0,
    }
    return {name: count for name, count in counts.items() if count}


def saved_scan(connection, document_id, revision, location):
    """The words of a scanned page, or None while it is unread."""
    row = connection.execute(
        "SELECT words FROM scanned_pages JOIN text_index USING (document_id) "
        "WHERE document_id = ? AND revision = ? AND location = ?", (document_id, revision, location)
    ).fetchone()
    return json.loads(row["words"]) if row and row["words"] else None


def save_scan(connection, document_id, revision, location, words):
    with connection:
        changed = connection.execute(
            "UPDATE scanned_pages SET words = ? WHERE document_id = ? AND location = ? AND words IS NULL AND EXISTS "
            "(SELECT 1 FROM text_index WHERE document_id = scanned_pages.document_id AND revision = ?)",
            (json.dumps(words, ensure_ascii=False), document_id, location, revision),
        ).rowcount
        text = single_line(scans.words_text(words))
        if changed and text:
            connection.execute("INSERT INTO text_sections VALUES (?, ?, ?)", (document_id, location, text))


def read_pages(connection, document_id, max_bytes):
    """The text of each page of a PDF as (location, text), and how many scanned pages are still unread."""
    if connection.execute(
        "SELECT 1 FROM documents JOIN text_index ON document_id = id "
        "WHERE id = ? AND text_index.revision = documents.revision", (document_id,)
    ).fetchone() is None:
        index_file(connection, document_id, max_bytes)
    sections = [tuple(row) for row in connection.execute(
        "SELECT location, text FROM text_sections WHERE document_id = ? ORDER BY location", (document_id,))]
    unread = connection.execute(
        "SELECT count(*) FROM scanned_pages WHERE document_id = ? AND words IS NULL", (document_id,)).fetchone()[0]
    return sections, unread


class Indexer(threading.Thread):
    """Reads new and changed files in the background: their text first, then one scanned page at a time."""

    def __init__(self, library):
        super().__init__(name="documents-reader", daemon=True)
        self.library = library
        self.read_scans = True
        self.stopping = False
        self.asked = threading.Event()
        self.caught_up = threading.Event()

    def wake(self):
        self.asked.set()

    def stop(self):
        self.stopping = True
        self.asked.set()

    def catch_up(self):
        """Give new files a moment to be read before a search."""
        with closing(self.library.connect()) as connection:
            if not unread_files(connection):
                return
        self.caught_up.clear()
        self.asked.set()
        self.caught_up.wait(CATCH_UP_SECONDS)

    def run(self):
        while self.asked.wait() and not self.stopping:
            self.asked.clear()
            try:
                with closing(self.library.connect()) as connection:
                    self._read_files(connection)
                    self.caught_up.set()
                    if self.read_scans and scans.reader_command():
                        self._read_scans(connection)
            except sqlite3.Error:
                pass  # The database was busy. The next change or search tries again.

    def _read_files(self, connection):
        while not self.stopping and (unread := unread_files(connection)):
            index_file(connection, unread[0], self.library.max_bytes)

    def _read_scans(self, connection):
        while not self.asked.is_set():
            page = connection.execute(
                "SELECT document_id, location, documents.revision, extension, content FROM scanned_pages "
                "JOIN documents ON id = document_id WHERE words IS NULL ORDER BY modified DESC, location LIMIT 1"
            ).fetchone()
            if page is None:
                return
            try:
                words = scans.read_words(formats.scan_picture(page["extension"], page["content"], page["location"]))
            except formats.DocumentError:
                words = []
            save_scan(connection, page["document_id"], page["revision"], page["location"], words)


def term_pattern(term):
    # Whole-word starts keep "art" out of "part". Scripts without spaces, like Chinese, match anywhere.
    boundary = r"(?<![a-z0-9])" if term[0].isascii() and term[0].isalnum() else ""
    return re.compile(boundary + re.escape(term))


def snippet(text, folded, phrase, patterns):
    position = folded.find(phrase)
    if position < 0:
        position = min(match.start() for pattern in patterns if (match := pattern.search(folded)))
    start = max(0, position - SNIPPET_BEFORE)
    if start:
        start = text.find(" ", start, position) + 1 or start
    end = start + SNIPPET_LENGTH
    return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")


def query_terms(query):
    phrase = " ".join(query.casefold().split()).strip("\"'“”")
    terms = list(dict.fromkeys(filter(None, (word.strip("\"'“”.,;:!?()[]{}") for word in phrase.split()))))[:MAX_TERMS]
    return single_line(phrase), {term: term_pattern(term) for term in terms}


def find_in_pages(sections, query, start, limit):
    """Pages with the exact phrase. Without any, pages with all of its words, then with any of them."""
    phrase, patterns = query_terms(query)
    pages = [(location, text, text.casefold()) for location, text in sections]
    exact = re.compile(re.escape(phrase or query.casefold()))
    tests = (
        lambda folded: len(exact.findall(folded)),
        lambda folded: all(pattern.search(folded) for pattern in patterns.values())
        and sum(len(pattern.findall(folded)) for pattern in patterns.values()),
        lambda folded: sum(len(pattern.findall(folded)) for pattern in patterns.values()),
    )
    exact_first = ([(page, hits) for page in pages if (hits := count(page[2]))] for count in tests)
    loose, found = next(((level > 0, found) for level, found in enumerate(exact_first) if found), (False, []))
    rest = [(page, hits) for page, hits in found if page[0] >= start]
    return {
        "units": [
            {"location": location, "hits": hits, "text": snippet(text, folded, phrase, patterns.values())}
            for (location, text, folded), hits in rest[:limit]
        ],
        "next": rest[limit][0][0] if len(rest) > limit else None,
        "total_hits": sum(hits for _, hits in found),
        **({"loose": True} if loose else {}),
    }


# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 16:20 +08:00 harness:Claude
def letters(text):
    """Only letters and digits, so line breaks, quote marks and Markdown don't matter."""
    return "".join(filter(str.isalnum, text.casefold()))


def numbers(text):
    return {number.replace(",", "") for number in NUMBER.findall(text)}


def passage_finder(sections):
    """A function that says where a quote stands: (location, the words that match), or None."""
    places, starts, texts = [], [], []
    length = 0
    for location, text in sections:
        plain = letters(text)
        places.append(location)
        starts.append(length)
        texts.append(plain)
        length += len(plain)
    whole = "".join(texts)

    @cache
    def numbers_near(location):
        return numbers(" ".join(text for place, text in sections if place in (location, location + 1)))

    def cuts_a_number(start, end):
        return any(whole[max(0, edge - 1):edge + 1].isdecimal() and 0 < edge < length for edge in (start, end))

    def find_passage(passage, location):
        quote = max(re.split(r"…|\.{3,}", passage), key=len).strip()
        wanted = letters(quote)
        found = []
        position = whole.find(wanted) if wanted else -1
        while position >= 0:
            place = places[bisect_right(starts, position) - 1]
            if not cuts_a_number(position, position + len(wanted)) or numbers(quote) <= numbers_near(place):
                found.append(place)
            position = whole.find(wanted, position + 1)
        if found:
            return min(found, key=lambda place: abs(place - location)), quote
        # The model may have changed a word or two. Most of the quote, and every number in it, must still stand there.
        quoted_numbers = numbers(quote)
        if not quoted_numbers <= numbers_near(location):
            return None
        here = "".join(plain for place, plain in zip(places, texts) if place == location)
        words = [word for word in QUOTE_WORD.findall(quote) if letters(word)]
        for count in range(len(words) - 1, max(2, math.ceil(len(words) * QUOTE_SHARE) - 1), -1):
            for first in range(len(words) - count + 1):
                part = "".join(words[first:first + count]).strip()
                if letters(part) in here and numbers(part) == quoted_numbers:
                    return location, part
        return None

    return find_passage


def find(connection, query, files):
    """Rank files by how well their name and contents match. Returns [(document_id, hits)], best first."""
    phrase, patterns = query_terms(query)
    terms = list(patterns)
    if not terms:
        return []
    counts = {}
    sections = {}
    phrase_files = set()

    for document_id, name in files.items():
        name = name.casefold()
        matched = Counter({term: NAME_WEIGHT for term in terms if term in name})
        if matched:
            counts[document_id] = matched
        if phrase in name:
            phrase_files.add(document_id)

    for document_id, location, text in connection.execute("SELECT document_id, location, text FROM text_sections"):
        if document_id not in files:
            continue
        folded = text.casefold()
        matched = {term: len(found) for term in terms if term in folded and (found := patterns[term].findall(folded))}
        if not matched:
            continue
        counts.setdefault(document_id, Counter()).update(matched)
        has_phrase = phrase in folded
        if has_phrase:
            phrase_files.add(document_id)
        sections.setdefault(document_id, []).append((not has_phrase, -len(matched), location, text, folded))

    files_with = Counter(term for matched in counts.values() for term in matched)

    def score(document_id):
        total = sum(math.log(1 + len(files) / files_with[term]) * count / (count + 1.5)
                    for term, count in counts[document_id].items())
        return total * (1.5 if document_id in phrase_files else 1)

    complete = [document_id for document_id, matched in counts.items() if len(matched) == len(terms)]
    results = []
    for document_id in sorted(complete or counts, key=score, reverse=True):
        best = sorted(sections.get(document_id, []), key=lambda section: section[:3])[:HITS_PER_FILE]
        results.append((document_id, [
            {"location": location, "text": snippet(text, folded, phrase, patterns.values())}
            for _, _, location, text, folded in best
        ]))
    return results
