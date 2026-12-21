"""The audio-story brief: a Markdown template, and reading a filled-in one.

`new --brief FILE` takes one of these in place of `--genre`, `--length` and the
rest plus `--notes`. The first three sections are settings and become those
flags (a flag given on the command line still wins); everything else is notes
for the ideator, passed exactly as `--notes` would be. Text under the title,
before the first section, leads the notes.

Where a section means the same as one in the novella brief
(`novella_pipeline.bundle.BRIEF_SECTIONS`) it has the same heading, so a parser
that reads both can share the names.
"""
from __future__ import annotations

import re
from pathlib import Path

from .bibles import AUTHOR_NOTES, AUTHOR_NOTES_KEYS, heading_key

# Settings: the value is on the section's first line. Each maps to a flag of
# `new`; see `settings()`.
SETTING_SECTIONS: list[tuple[str, str]] = [
    ("Genre", "Genre, then optionally / subgenre, on one line (e.g. regency / "
              "slice_of_life). See: python3 -m story_pipeline.cli genres. May be "
              "left empty when a series bible is named: the bible declares it."),
    ("Length", "Runtime in minutes: 15 or 30. Empty uses length_min from "
               "config.yaml. Pinned when the story is created."),
    ("Series Bible", "The bible's name (see: python3 -m story_pipeline.cli bibles), "
                     "or leave empty for a standalone story."),
]

# Notes: passed to the ideator as binding on premise, character and setting.
# Anything left empty is the ideator's to decide.
NOTE_SECTIONS: list[tuple[str, str]] = [
    ("Premise", "The story in two or three sentences: who, where, and what goes "
                "wrong or changes."),
    ("Promise to the Reader", "What a listener who clicked is owed by the end: "
                              "the feeling, pleasure or question it pays off."),
    ("Main Characters", "One line per character you want, below this note:\n"
                        "- **Name** (role, age N) — what they want; how they sound\n"
                        "Leave out anyone the ideator may invent. Recurring "
                        "characters come from the series bible as written there."),
    ("Setting", "Where and when: a specific place and season or date."),
    ("Tone", "The mood and register: e.g. warm and wry, gently comic, melancholy."),
    ("Intended Ending", "How the story ends, if you know."),
]

# For Scott alone: saved with the brief, never passed to the ideator.
AUTHOR_SECTIONS: list[tuple[str, str]] = [
    (AUTHOR_NOTES, "Notes for you alone: ideas to pull in later, things to "
     "remember. No agent ever sees this section. Move a note into another section "
     "to use it."),
]

BRIEF_SECTIONS: list[tuple[str, str]] = SETTING_SECTIONS + NOTE_SECTIONS + AUTHOR_SECTIONS

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


class BriefError(ValueError):
    pass


def brief_md(title: str = "Story Brief", fill: dict[str, str] | None = None,
             intro: str = "", extra: list[str] | None = None) -> str:
    """An audio brief with every section of BRIEF_SECTIONS. A section with text
    in `fill` gets that text; any other gets its guidance note, so it reads as
    empty. With no arguments past the title, the blank template. `intro` goes
    under the title and `extra` lines after the sections, as in the novella
    brief's `brief_md`."""
    fill = fill or {}
    out = [f"# {title}", ""]
    if intro.strip():
        out += [intro.strip(), ""]
    for heading, guide in BRIEF_SECTIONS:
        body = (fill.get(heading) or "").strip()
        out += [f"## {heading}", "", body or f"<!-- {guide} -->", ""]
    out += list(extra or [])
    return "\n".join(out).rstrip() + "\n"


def write_blank(path: str | Path, title: str = "Story Brief") -> Path:
    p = Path(path)
    if p.exists():
        raise BriefError(f"{p} already exists; not overwriting it")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(brief_md(title))
    return p


def sections(text: str) -> dict[str, str]:
    """`## Heading` -> its body with guidance comments removed, stripped.
    Deeper headings stay in their section's body."""
    out: dict[str, list[str]] = {}
    cur = None
    for line in _COMMENT.sub("", text or "").splitlines():
        m = _HEADING.match(line)
        if m and len(m.group(1)) <= 2:
            cur = m.group(2).strip() if len(m.group(1)) == 2 else None
            if cur is not None:
                out.setdefault(cur, [])
            continue
        if cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def _first_line(body: str) -> str:
    return next((l.strip() for l in body.splitlines() if l.strip()), "")


def settings(secs: dict[str, str]) -> list[str]:
    """The brief's settings as `new` flags, e.g. ["--genre", "regency"].

    Only what the brief fills in: an empty section is left out, exactly as an
    omitted flag. The values are not checked here — the caller parses them with
    `new`'s own parser, so a bad one gets the same error the flag would.
    """
    lookup = {k.lower(): v for k, v in secs.items()}
    flags: list[str] = []
    genre = _first_line(lookup.get("genre", ""))
    if genre:
        name, _, sub = genre.partition("/")
        flags += ["--genre", name.strip()]
        if sub.strip():
            flags += ["--subgenre", sub.strip()]
    length = _first_line(lookup.get("length", ""))
    if length:
        # "30", "30 min" and "30 minutes" all mean 30; anything else goes
        # through as written so the parser can say it is not a length.
        m = re.fullmatch(r"(\d+)\s*(?:m|min|mins|minutes?)?\.?", length, re.I)
        flags += ["--length", m.group(1) if m else length]
    bible = _first_line(lookup.get("series bible", ""))
    if bible:
        flags += ["--bible", bible]
    return flags


def intro(text: str) -> str:
    """The text under the `#` title, before the first `##` section, guidance
    comments removed. The Briefs page writes what Scott types "under the
    title" here."""
    out: list[str] = []
    for line in _COMMENT.sub("", text or "").splitlines():
        m = _HEADING.match(line)
        if m and len(m.group(1)) >= 2:
            break
        if not m:
            out.append(line)
    return "\n".join(out).strip()


def notes(secs: dict[str, str], lead: str = "") -> str | None:
    """Every filled-in section that is not a setting, as Markdown for the
    ideator, after `lead` (the text under the title). Sections the template
    does not have are kept too: nothing written in the brief is dropped but
    Author's Notes, which are not for an agent. None when there is nothing to
    say."""
    skip = {h.lower() for h, _ in SETTING_SECTIONS}
    parts = [lead.strip()] if (lead or "").strip() else []
    parts += [f"### {k}\n\n{v}" for k, v in secs.items()
              if k.lower() not in skip and v
              and heading_key(k) not in AUTHOR_NOTES_KEYS]
    return "\n\n".join(parts) or None


def read(path: str | Path) -> tuple[list[str], str | None]:
    """(flags, notes) from a filled-in brief."""
    p = Path(path)
    if not p.is_file():
        raise BriefError(f"no brief at {p}")
    text = p.read_text()
    secs = sections(text)
    if not secs:
        raise BriefError(f"{p} has no ## sections; write one with: "
                         f"python3 -m story_pipeline.cli brief new {p.name}")
    # The text under the title goes first: it is usually the one-line pitch.
    return settings(secs), notes(secs, intro(text))
