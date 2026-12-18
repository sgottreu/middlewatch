"""Book lengths: the single source for what each length setting means.

A book's length is chosen when it is created (`cli new --length`, `cli expand
--length`) and pinned in manifest.json as `pinned.length`, the way a story's
`--length` is pinned as `length_min`. A bundle with no setting (every book made
before this existed) is a novella.

The outliner's validator, `prompts.structure_block` and the writer, editor and
outliner prompts all read these numbers, and so does `check`. Change a length
here and nowhere else.

- `chapters_min`/`chapters_max`: what the outliner accepts.
- `words_min`/`words_max`: the book's size, said in the prompts when no target
  is pinned; `default_words`: the target `new` and `expand` pin by default.
- `chapter_words_min`/`chapter_words_max`: the chapter size the writer and
  editor are told.
- `chapter_floor`/`chapter_ceiling`: what the outliner accepts for any one
  chapter, loosely around the size the writer is told.
"""

from __future__ import annotations

from typing import Any

NOVELLA = "novella"
SHORT_NOVEL = "short-novel"
DEFAULT_LENGTH = NOVELLA

LENGTHS: dict[str, dict[str, Any]] = {
    NOVELLA: {
        "label": "novella",
        "chapters_min": 10,
        "chapters_max": 16,
        "words_min": 25000,
        "words_max": 40000,
        "default_words": 30000,
        "chapter_words_min": 2500,
        "chapter_words_max": 4000,
        "chapter_floor": 1500,
        "chapter_ceiling": 6000,
    },
    # Mirrorvale's size: the same chapters as a novella, more of them.
    SHORT_NOVEL: {
        "label": "short novel",
        "chapters_min": 15,
        "chapters_max": 20,
        "words_min": 50000,
        "words_max": 60000,
        "default_words": 55000,
        "chapter_words_min": 2500,
        "chapter_words_max": 4000,
        "chapter_floor": 1500,
        "chapter_ceiling": 6000,
    },
}


def spec(name: str | None = None) -> dict[str, Any]:
    """The numbers for a length; no setting means a novella."""
    key = name or DEFAULT_LENGTH
    if key not in LENGTHS:
        raise ValueError(f"no book length {key!r}; available: {', '.join(LENGTHS)}")
    return {**LENGTHS[key], "name": key}


def series_target(bible, length: str | None = None) -> int | None:
    """A new book's word target from its bible's `novella: word_target`, when
    that fits the book's length; else None, and the length's default applies.
    An explicit target (`--target-words`, the page's field) is passed instead
    of this, so it always wins."""
    n = getattr(bible, "novella", None) or {}
    t = n.get("word_target")
    if isinstance(t, bool) or not isinstance(t, int):
        return None
    s = spec(length)
    return t if s["words_min"] <= t <= s["words_max"] else None


def of(b) -> dict[str, Any]:
    """The length a book was created with (a Bundle, or anything with `pinned`)."""
    return spec(b.pinned("length"))


def book_range(s: dict[str, Any]) -> tuple[int, int]:
    """The shortest and longest book the outliner can plan at this length."""
    return (s["chapters_min"] * s["chapter_floor"],
            s["chapters_max"] * s["chapter_ceiling"])


def fitting(chapters: tuple[int, int] | None = None,
            words: tuple[int, int] | None = None) -> list[str]:
    """Lengths whose limits hold a chapter range and a word range, for advice."""
    out = []
    for name in LENGTHS:
        s = spec(name)
        if chapters and not (s["chapters_min"] <= chapters[0]
                             and chapters[1] <= s["chapters_max"]):
            continue
        if words and not (s["words_min"] <= words[0] and words[1] <= s["words_max"]):
            continue
        out.append(name)
    return out
