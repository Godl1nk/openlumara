# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-22 12:40 +08:00 harness:Claude
"""Search inside saved files, using a plain-text copy of each one."""

import math
import re
import time
from collections import Counter
from contextlib import closing

from . import formats, office

INDEX_SECONDS = 5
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
"""


def file_sections(extension, content, max_bytes):
    """Yield (location, text), numbered like the pages, paragraphs, sheets, slides or lines of a read."""
    if extension == "pdf":
        with formats.open_pdf(content) as pdf:
            yield from ((number, page.get_text(sort=True)) for number, page in enumerate(pdf, 1))
    elif extension == "docx":
        paragraphs = []
        formats.paragraph_tree(formats.open_word(content, max_bytes=max_bytes), paragraphs)
        yield from enumerate((paragraph.text for paragraph in paragraphs), 1)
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


def index_file(connection, row, max_bytes):
    sections = []
    remaining = MAX_FILE_CHARS
    try:
        for location, text in file_sections(row["extension"], row["content"], max_bytes):
            text = " ".join(text.encode("utf-8", "replace").decode().split())[:remaining]
            if text:
                sections.append((row["id"], location, text))
                remaining -= len(text)
            if not remaining:
                break
    except Exception:
        pass  # An unreadable file stays findable by name and by whatever text came out first.
    with connection:
        connection.execute("DELETE FROM text_sections WHERE document_id = ?", (row["id"],))
        connection.executemany("INSERT INTO text_sections VALUES (?, ?, ?)", sections)
        connection.execute("INSERT OR REPLACE INTO text_index VALUES (?, ?)", (row["id"], row["revision"]))


def update_index(connection, max_bytes):
    """Read new and changed files for a few seconds. Returns how many are still waiting."""
    waiting = [row["id"] for row in connection.execute(
        "SELECT id FROM documents LEFT JOIN text_index ON document_id = id "
        "WHERE text_index.revision IS NOT documents.revision ORDER BY modified DESC"
    )]
    deadline = time.monotonic() + INDEX_SECONDS
    for done, document_id in enumerate(waiting, 1):
        row = connection.execute(
            "SELECT id, extension, revision, content FROM documents WHERE id = ?", (document_id,)
        ).fetchone()
        index_file(connection, row, max_bytes)
        if time.monotonic() > deadline:
            return len(waiting) - done
    return 0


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


def find(connection, query, files):
    """Rank files by how well their name and contents match. Returns [(document_id, hits)], best first."""
    phrase = " ".join(query.casefold().split()).strip("\"'“”")
    terms = list(dict.fromkeys(filter(None, (word.strip("\"'“”.,;:!?()[]{}") for word in phrase.split()))))[:MAX_TERMS]
    if not terms:
        return []
    patterns = {term: term_pattern(term) for term in terms}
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
