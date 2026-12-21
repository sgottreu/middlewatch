"""Reading a story brief written in any shape: its sections, the other names
a section may go by, and what its prose says about genre and length.

Shared by the brief checker (`check`) and the brief parser (`brief_parse`), so
the two match headings the same way. Nothing here calls a model.
"""

from __future__ import annotations

import re
from pathlib import Path

from story_pipeline import genres

from .bundle import brief_body, strip_comments

# Other names a brief may use for a section, for briefs not written from the
# template (an idea in a notes file). Matched case-insensitively.
SECTION_ALIASES = {
    "Main Characters": ("cast", "characters", "main cast"),
    "Intended Ending": ("ending", "the ending"),
    "Point of View and Tense": ("point of view", "pov"),
    "Central Conflict and Stakes": ("central conflict", "conflict", "stakes"),
    "Promise to the Reader": ("promise",),
    # How the world works. Mirrorvale's notes call it "The world's magic". "World"
    # and "the world" are left out on purpose: in a notes file those as often
    # head the setting, which has its own section and its own place in the bible.
    "World Rules": ("the world's magic", "the world's rules", "rules of the world",
                    "world's rules", "magic", "the magic", "magic system",
                    "the magic system", "how magic works", "how the magic works"),
    # The audio-story brief's settings (story_pipeline.brief).
    "Author's Notes": ("author notes",),
    "Length": ("runtime", "running time", "duration"),
    "Series Bible": ("bible", "series"),
}


def heading_key(name: str) -> str:
    """A heading as `section` compares it: case-folded, curly apostrophes made
    straight, inner whitespace collapsed."""
    return " ".join(name.replace("\u2019", "'").replace("\u2018", "'").lower().split())


HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


def brief_sections(text: str) -> dict[str, str]:
    """Section heading -> its body, guidance comments removed. Sections are
    the shallowest headings below the title (`##` in a bundle's brief, maybe
    `###` in a notes file); deeper headings stay in their section's body.
    Keys keep the heading as written; `section` looks them up."""
    lines = strip_comments(text).splitlines()
    levels = [len(m.group(1)) for m in map(HEADING.match, lines) if m]
    top = min((n for n in levels if n >= 2), default=2)
    out: dict[str, list[str]] = {}
    cur = None
    for line in lines:
        m = HEADING.match(line)
        if m and len(m.group(1)) <= top:
            cur = m.group(2).strip() if len(m.group(1)) == top else None
            if cur is not None:
                out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def find_section(secs: dict[str, str], heading: str,
                 aliases: dict[str, tuple[str, ...]] | None = None) -> str | None:
    """The key in `secs` that stands for `heading`: the heading itself, else
    the first of its aliases the brief uses. None if neither is there. The
    brief's own heading wins over an alias."""
    table = SECTION_ALIASES if aliases is None else aliases
    names = [heading_key(heading), *map(heading_key, table.get(heading, ()))]
    for name in names:
        for k in secs:
            if heading_key(k) == name:
                return k
    return None


def section(secs: dict[str, str], heading: str,
            aliases: dict[str, tuple[str, ...]] | None = None) -> str | None:
    """The body of a section, "" if it is empty, None if there is no heading.
    The brief's own heading wins over an alias."""
    k = find_section(secs, heading, aliases)
    if k is None:
        return None
    return secs[k] if brief_body(secs[k]) else ""


def genre_of(text: str) -> str:
    """The installed genre a brief's Genre section names: the part before any
    `/` if that is a genre, else the first installed genre named in the first
    line, else that first part as written (so validate can say it is unknown)."""
    first = next((l.strip() for l in (text or "").splitlines() if l.strip()), "")
    head = re.split(r"[/,]", first, 1)[0].strip().lower()
    installed = genres.available()
    if head in installed:
        return head
    for g in installed:
        if re.search(rf"\b{re.escape(g)}\b", first, re.I):
            return g
    return head


def genre_named(text: str) -> str:
    """An installed genre named in so many words ("a cozy fantasy novel")."""
    for g in genres.available():
        if re.search(rf"\b{re.escape(g)}\b", text or "", re.I):
            return g
    return ""



def extract_section(text: str, name: str, path: Path) -> tuple[str, str]:
    """(heading, body) of the first heading that starts with `name`, up to
    the next heading of the same level or above."""
    lines = text.splitlines()
    heads = [(i, len(m.group(1)), m.group(2).strip())
             for i, m in ((i, HEADING.match(l)) for i, l in enumerate(lines)) if m]
    for j, (i, level, title) in enumerate(heads):
        if title.lower().startswith(name.strip().lower()):
            end = next((k for k, lv, _ in heads[j + 1:] if lv <= level), len(lines))
            return title, "\n".join(lines[i + 1:end]).strip() + "\n"
    names = ", ".join(t for _, lv, t in heads if lv == 2) or "none"
    raise ValueError(f"no heading starting {name!r} in {path} (## headings: {names})")


def plain_title(text: str, heading: str, path: Path) -> str:
    if not heading:
        m = next((m for m in map(HEADING.match, text.splitlines())
                  if m and len(m.group(1)) == 1), None)
        heading = m.group(2) if m else path.stem.replace("-", " ").title()
    heading = re.sub(r":\s*Story Brief$", "", heading, flags=re.I)
    return re.sub(r"\s*\([^)]*\)\s*$", "", heading).strip()


def intro_of(text: str) -> str:
    """What comes before the brief's first section heading."""
    out = []
    for line in strip_comments(text).splitlines():
        m = HEADING.match(line)
        if m and len(m.group(1)) >= 2:
            break
        if not m:
            out.append(line)
    return "\n".join(out).strip()



_NUM = r"\d{1,3}(?:,\d{3})+|\d+"
_RANGE = r"\s*(?:to|-|–|—)\s*"
CHAPTERS_ASKED = re.compile(rf"\b(\d+)(?:{_RANGE}(\d+))?\s+chapters\b", re.I)
WORDS_ASKED = re.compile(
    rf"\b({_NUM})\s*(k)?(?:{_RANGE}({_NUM})\s*(k)?)?\s+words\b", re.I)


def _words(num: str, k: str | None) -> int:
    n = int(num.replace(",", ""))
    return n * 1000 if k else n


def asked_lengths(text: str) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """(chapter ranges, word ranges) the brief asks for in its prose, e.g.
    "about 50,000 to 60,000 words in 15 to 20 chapters"."""
    text = strip_comments(text)
    chapters = [(int(m[1]), int(m[2] or m[1])) for m in CHAPTERS_ASKED.finditer(text)]
    words = []
    for m in WORDS_ASKED.finditer(text):
        lo_k = m[2] or (m[4] if m[3] and int(m[1].replace(",", "")) < 1000 else None)
        lo = _words(m[1], lo_k)
        hi = _words(m[3], m[4]) if m[3] else lo
        words.append((lo, hi))
    return chapters, words
