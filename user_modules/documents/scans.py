# -- AI GENERATED CODE (Claude Opus 5.6) :: 2026-12-24 21:30 +08:00 harness:Claude
"""Read the words in scanned pages and photos with Tesseract, when the host has it."""

import csv
import io
import os
import re
import shutil
import subprocess
from functools import cache

MAX_LANGUAGES = 3
MIN_CONFIDENCE = 35
PAGE_UNITS = 10000
SECONDS_PER_PAGE = 90
EASTERN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f]")
HIDE_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@cache
def reader_command():
    executable = shutil.which("tesseract")
    if not executable:
        return None
    try:
        listed = subprocess.run([executable, "--list-langs"], capture_output=True, text=True, timeout=10,
                                creationflags=HIDE_WINDOW).stdout.splitlines()[1:]
    except (OSError, subprocess.SubprocessError):
        return None
    languages = sorted((name for name in listed if "/" not in name and name not in {"osd", "equ", "snum"}),
                       key=lambda name: (name != "eng", name))[:MAX_LANGUAGES]
    if not languages:
        return None
    politely = [shutil.which("nice"), "-n", "15"] if shutil.which("nice") else []
    return [*politely, executable, "stdin", "stdout", "-l", "+".join(languages), "--psm", "3", "tsv"]


def read_words(picture):
    """Every word as [line, left, top, right, bottom, text], placed in 1/10000 of the picture."""
    try:
        output = subprocess.run(reader_command(), input=picture, capture_output=True, timeout=SECONDS_PER_PAGE,
                                check=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"}, creationflags=HIDE_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    words = []
    lines = {}
    width = height = 1
    for row in csv.DictReader(io.StringIO(output.decode("utf-8", "ignore")), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] == "1":
            width, height = int(row["width"]), int(row["height"])
        text = (row["text"] or "").strip()
        if not text or float(row["conf"]) < MIN_CONFIDENCE:
            continue
        left, top = int(row["left"]), int(row["top"])
        box = [round(left / width * PAGE_UNITS), round(top / height * PAGE_UNITS),
               round((left + int(row["width"])) / width * PAGE_UNITS), round((top + int(row["height"])) / height * PAGE_UNITS)]
        place = (row["block_num"], row["par_num"], row["line_num"])
        previous = words[-1] if place in lines else None
        line = lines.setdefault(place, len(lines))
        if previous and EASTERN.match(previous[5][-1]) and EASTERN.match(text[0]):
            # Tesseract cuts Chinese and Japanese lines into single letters
            words[-1] = [line, previous[1], min(previous[2], box[1]), box[2], max(previous[4], box[3]), previous[5] + text]
        else:
            words.append([line, *box, text])
    return words


def words_text(words):
    lines = {}
    for line, *_, text in words:
        lines.setdefault(line, []).append(text)
    return "\n".join(" ".join(line) for line in lines.values())
