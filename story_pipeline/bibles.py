"""Series bibles.

A genre says what Regency stories sound like. A bible says what *this series* is:
the same parish, the same recurring busybody, the fact established three stories
ago that the living at Combe is worth two hundred a year.

Bibles are yours, not shipped with the package, so they live in `bibles/` at the
repo root rather than under `story_pipeline/prompts/` — one folder per series,
holding the bible, its portraits and its changelog (see `path_for`). Same format
as a genre file — YAML frontmatter for the structured parts, prose below for what
the agents read.

The recurring cast is the part that earns its keep. A character listed here keeps
their voice and their face across every story in the series, because both are
pinned in one place instead of being re-decided per story.
"""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .bundle import ear_key

# Suffixes a series portrait can have: save_portrait keeps the generated file's own.
PORTRAIT_EXTS = ("jpg", "jpeg", "png", "webp")


@dataclass
class Bible:
    name: str
    meta: dict[str, Any]
    guide: str
    path: Path

    @property
    def series(self) -> str:
        return self.meta.get("series", self.name)

    @property
    def genre(self) -> str:
        if "genre" not in self.meta:
            raise ValueError(f"bible {self.name!r} does not declare a genre")
        return self.meta["genre"]

    @property
    def recurring_cast(self) -> list[dict]:
        return self.meta.get("recurring_cast", [])

    @property
    def canon(self) -> list[str]:
        return self.meta.get("canon", [])

    @property
    def minor_names(self) -> list[str]:
        """Names a finished story has used for a one-story character. They are
        not cast — no face, no pinned voice — but they are taken: the ideator is
        shown them so a new person in the same parish does not get a used name."""
        return self.meta.get("minor_names", []) or []

    @property
    def anchor_year(self) -> int | None:
        """The year `recurring_cast` ages are given as of. A story set in another
        year shifts every age by the difference (see `aged`)."""
        y = self.meta.get("anchor_year")
        return y if isinstance(y, int) else None

    def aged(self, member: dict, year: int | None) -> int | None:
        """`member`'s age in `year`, from the bible age and the anchor year."""
        age = member.get("age")
        if not isinstance(age, int) or year is None or self.anchor_year is None:
            return age
        return age + (year - self.anchor_year)

    @property
    def cast_dir(self) -> Path:
        """Where this series' shared character portraits live."""
        return self.path.parent / f"{self.name}.cast"

    def member(self, name: str) -> dict | None:
        """The cast entry for `name`, matched on the full name or any of the
        entry's `aliases` (a married name, say), case-insensitively. The entry's
        own `name` stays the key for its portrait and its voice pin, so an alias
        reuses the same face rather than inventing a second one."""
        want = name.lower()
        for c in self.recurring_cast:
            if c["name"].lower() == want:
                return c
        for c in self.recurring_cast:
            if any(str(a).lower() == want for a in c.get("aliases") or []):
                return c
        return None

    def portrait(self, name: str) -> Path | None:
        member = self.member(name)
        if not member:
            return None
        named = member.get("portrait")
        if named:
            path = self.cast_dir / named
            return path if path.exists() else None
        # No explicit filename: whichever format the portrait was generated in.
        # Keyed on the entry's own name, so an alias finds the same file.
        # Every suffix save_portrait can write: it keeps the generated file's
        # own, and a .jpeg or .webp that is never found again is regenerated,
        # and paid for, on every later story.
        for ext in PORTRAIT_EXTS:
            path = self.cast_dir / f"{_slug(member['name'])}.{ext}"
            if path.exists():
                return path
        return None

    def save_portrait(self, name: str, image: Path) -> Path | None:
        """Promote a freshly generated portrait into the series, so story two
        reuses the face rather than inventing a new one.

        Returns the path only when a file was actually written, so the caller can
        record the promotion in the changelog without logging a no-op on every
        later story that reuses the same face.
        """
        if not self.member(name):
            return None
        self.cast_dir.mkdir(parents=True, exist_ok=True)
        member = self.member(name)
        target = self.cast_dir / (member.get("portrait")
                                  or f"{_slug(member['name'])}{image.suffix or '.jpg'}")
        if self.portrait(name):
            return None
        shutil.copy(image, target)
        return target

    @property
    def novella(self) -> dict[str, Any]:
        """The optional `novella:` block (NOVELLA_FIELDS): series-level defaults
        for the novella pipeline. The story pipeline never reads it."""
        block = self.meta.get("novella")
        return block if isinstance(block, dict) else {}

    def novella_block(self) -> str:
        """The `novella:` block as the novella agents see it, or "" when the
        bible has none. The book's own brief and pinned length win over it;
        the text says so, so the agents know which way a conflict goes."""
        n = self.novella
        parts: list[str] = []
        if str(n.get("series_arc") or "").strip():
            parts += ["### Series arc", "", str(n["series_arc"]).strip(), ""]
        if n.get("book_order"):
            parts += ["### Books in order", ""]
            parts += [f"{i}. {t}" for i, t in enumerate(n["book_order"], 1)] + [""]
        if n.get("timeline"):
            parts += ["### Timeline", ""] + [f"- {t}" for t in n["timeline"]] + [""]
        if str(n.get("pov_tense") or "").strip():
            parts += ["### Point of view and tense", "",
                      str(n["pov_tense"]).strip()
                      + " (The series default. Where the brief's Point of View and "
                        "Tense section says otherwise, the brief wins.)", ""]
        if str(n.get("voice_notes") or "").strip():
            parts += ["### Voice", "", str(n["voice_notes"]).strip(), ""]
        if not parts:
            return ""
        return "\n".join(["## Novella series notes", "",
                          "How this series works as books. Where the brief for this book "
                          "says otherwise, follow the brief.", ""] + parts).rstrip()

    @property
    def story_ideas(self) -> str:
        """The Story Ideas section, for the ideator. Empty if there is none."""
        return (section_body(self.guide, "story ideas") or "").strip()

    def prompt_block(self, ideator: bool = False) -> str:
        """The bible as the agents see it.

        Working-only sections (`WORKING_ONLY`) never reach an agent. Story Ideas
        reach the ideator only — pass `ideator=True` from there and nowhere else.
        """
        guide = strip_sections(self.guide, WORKING_ONLY + IDEATOR_ONLY)
        parts = [f"# Series bible: {self.series}", "", guide]

        if self.canon:
            parts += ["", "## Established facts", "",
                      "These are true in every story in this series. Do not "
                      "contradict them, and do not re-explain them at length — "
                      "a viewer may be watching this one first, so introduce what "
                      "the story needs and no more.", ""]
            parts += [f"- {c}" for c in self.canon]

        if self.recurring_cast:
            intro = ("These people exist in this series already. Use the ones "
                     "this story needs and leave the rest out — a story that "
                     "parades the whole cast has no room for its own. Their "
                     "names, ages, stations and appearances are fixed.")
            if self.anchor_year:
                intro += (f" Ages are as of {self.anchor_year}; in a story set in "
                          f"another year, move every age by the difference, and "
                          f"let stations follow what canon says has happened by then.")
            intro += (" Where a character has another name, use the one that is "
                      "true in the story's year, written exactly as given.")
            parts += ["", "## Recurring cast", "", intro, ""]
            for c in self.recurring_cast:
                bits = [f"**{c['name']}**"]
                if c.get("age"):
                    bits.append(f"age {c['age']}")
                if c.get("station"):
                    bits.append(c["station"])
                if c.get("role"):
                    bits.append(str(c["role"]))
                if c.get("region"):
                    bits.append(f"usually found in {c['region']}")
                parts.append("- " + ", ".join(bits))
                if c.get("aliases"):
                    parts.append("  - Also appears as: "
                                 + ", ".join(f"**{a}**" for a in c["aliases"]))
                if c.get("note"):
                    parts.append(f"  - {c['note']}")

        if self.minor_names:
            parts += ["", "## Names already used", "",
                      "Finished stories have already used these people. Any of "
                      "them may appear again as themselves, consistent with what "
                      "is said here. Do not give their names — first names or "
                      "surnames — to anyone new, and do not give a recurring "
                      "character's surname to an unrelated family: in a parish "
                      "this small a shared name reads as kinship.", ""]
            parts += [f"- {n}" for n in self.minor_names]

        if ideator and self.story_ideas:
            parts += ["", "## Story ideas", "",
                      "Seeds noted for this series. Use one only if it suits the "
                      "notes and this story; you are not obliged to use any, and "
                      "a story built on one must still stand entirely on its own.",
                      "", self.story_ideas]
        return "\n".join(parts)


def _slug(text: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in text.lower()).strip("-")


# --------------------------------------------------------------------------- #
# Sections
# --------------------------------------------------------------------------- #

# `##` sections that are for you, not the agents. They live in the working draft
# (`<name>.draft.md`) and `bible promote` drops them; if one is hand-added to a
# bible anyway, `prompt_block` still keeps it away from every agent.
# Author's Notes is also a section of every story brief, where `strip_author_notes`
# keeps it from the agents by the same rule.
AUTHOR_NOTES = "Author's Notes"
AUTHOR_NOTES_KEYS = ("author s notes", "author notes")      # as `heading_key` gives them
WORKING_ONLY = ("open questions", "minor names register", "changelog") + AUTHOR_NOTES_KEYS

# Sent to the ideator and nobody else: seeds for what a story could be about are
# useful when choosing one and noise when writing or judging one.
IDEATOR_ONLY = ("story ideas",)


def heading_key(title: str) -> str:
    """A `##` heading reduced to what it means: "Regions (draft, to refine)"
    and "The Regions" both become "regions"."""
    t = re.sub(r"\([^)]*\)", "", title).strip().lower()
    t = re.sub(r"^the\s+", "", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def split_sections(text: str) -> list[tuple[str | None, str]]:
    """`text` cut at each `## ` heading: (title, chunk including its heading).
    Whatever comes before the first one is returned with title None. `###` and
    deeper stay inside their parent, and nothing inside a code fence counts."""
    out: list[tuple[str | None, list[str]]] = [(None, [])]
    fence = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if m and not line.startswith("###"):
            out.append((m.group(1), [line]))
        else:
            out[-1][1].append(line)
    return [(t, "\n".join(ls)) for t, ls in out]


def strip_sections(text: str, keys) -> str:
    """`text` without the `##` sections whose `heading_key` is in `keys`."""
    keep = [chunk for title, chunk in split_sections(text)
            if title is None or heading_key(title) not in keys]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()


def strip_author_notes(text: str) -> str:
    """A brief without its `## Author's Notes`: what any agent may read."""
    return strip_sections(text, AUTHOR_NOTES_KEYS)


def section_body(text: str, key: str) -> str | None:
    """The body (heading removed) of the first `##` section matching `key`."""
    for title, chunk in split_sections(text):
        if title is not None and heading_key(title) == key:
            return chunk.split("\n", 1)[1].strip() if "\n" in chunk else ""
    return None


def _parse(path: Path) -> Bible:
    raw = path.read_text()
    if not raw.startswith("---"):
        raise ValueError(f"{path} has no frontmatter block")
    # The closing fence is a line that is exactly "---". Splitting on the first
    # "---" anywhere cut the YAML short when a value contained one.
    m = re.match(r"---[ \t]*\r?\n(.*?)^---[ \t]*$\r?\n?(.*)\Z", raw, re.S | re.M)
    if not m:
        raise ValueError(f"{path} has an unterminated frontmatter block")
    front, body = m.group(1), m.group(2)
    return Bible(name=path.stem, meta=yaml.safe_load(front) or {},
                 guide=body.strip(), path=path)


def path_for(name: str, bibles_dir: str | Path = "bibles") -> Path:
    """Where bible `name` lives. The one place that knows the layout.

    Each series has its own folder, so its portraits and changelog sit with it:

        bibles/<name>/<name>.md
        bibles/<name>/<name>.cast/
        bibles/<name>/<name>.changelog.md

    The cast folder and the changelog are found relative to the `.md` itself,
    so nothing else needs to know this. The flat layout this replaced —
    `bibles/<name>.md` beside `bibles/<name>.cast/` — is still read, so a bible
    not yet moved keeps working; a folder wins if both exist.

    Returns the folder path when neither exists, which is where a new one goes.
    """
    d = Path(bibles_dir)
    nested = d / name / f"{name}.md"
    flat = d / f"{name}.md"
    if nested.exists() or not flat.exists():
        return nested
    return flat


def load(name: str, bibles_dir: str | Path = "bibles") -> Bible:
    path = path_for(name, bibles_dir)
    if not path.exists():
        found = available(bibles_dir)
        raise ValueError(
            f"no bible {name!r} in {bibles_dir}/"
            + (f"; available: {', '.join(found)}" if found else "; none found")
        )
    return _parse(path)


def available(bibles_dir: str | Path = "bibles") -> list[str]:
    d = Path(bibles_dir)
    if not d.exists():
        return []
    # A folder counts only if it holds a bible named after it — a stray
    # directory is not a series.
    nested = {p.name for p in d.iterdir()
              if p.is_dir() and (p / f"{p.name}.md").exists()}
    # The changelog is markdown too and would otherwise list as a bible of its
    # own in the flat layout.
    flat = {p.stem for p in d.glob("*.md")
            if not p.name.endswith((".changelog.md", ".draft.md"))}
    return sorted(nested | flat)


TEMPLATE = '''---
series: {series_yaml}
genre: {genre}

# Facts true in every story. Keep these to things that constrain plotting —
# geography, money, who is related to whom, what happened that everyone knows.
# Not atmosphere; that belongs in the prose below.
canon:
  - "Replace this with something a story could contradict."

# Characters who appear across stories. Name, age, gender and station are fixed
# once written. `voice` pins their narration voice across the whole series and
# must name a voice in voices.yaml — run `cli voices` to check.
#
# `name` is matched on the full string, case-insensitively. "Honoria Pike" will
# not join to "Mrs Honoria Pike", and nothing warns you: the character just
# quietly gets a new face and a new voice. Write it as it will appear.
#
# `appearance` and `dress` go straight into the image prompt unrewritten, so
# write them for an illustrator: concrete and visual, no personality adjectives.
# Neither is shown to the text agents — put temperament in `note` instead.
#
# `portrait` is an optional filename override inside <bible>.cast/. It is NOT
# written back here automatically; the generated image is saved under the
# slugified name (Mrs Honoria Pike -> mrs-honoria-pike.png) whether or not this
# key is set. See docs/story/bible-format.md.
#
# `role` and `region` are optional: what the character does in the series, and
# where they are usually found. Both are shown to the text agents.
recurring_cast: []
#  - name: Mrs Honoria Pike        # full name, exactly as it will appear
#    age: 58
#    gender: female                # female | male | neutral
#    station: widow of a naval surgeon; three hundred a year
#    role: the parish's unofficial news service   # optional
#    region: Amberlight            # optional
#    appearance: Short, broad, grey hair pinned severely under a lace cap.
#    dress: Black bombazine, always, ten years out of fashion.
#    voice: Matilda                # must be in voices.yaml
#    note: Knows everything first and is wrong about a third of it.
#
# Uncomment the block above and edit it, or run `cli bible new <name> --genre <g>
# --example` for a version that ships filled in. Then check your work:
#
#     python3 -m story_pipeline.cli bible check <name>

# Optional structure, for tooling that wants names without parsing prose. The
# agents read the prose sections below; these lists do not replace them.
# regions:
#   - name: The Glasswood
#     summary: A lumber forest whose leaves now chime in the wind.
# factions:
#   - name: The Glasswood Society
#     region: The Glasswood
#     focus: naturalists studying the changed forest
# assets:                         # images in this bible's folder
#   map: <name>.map.jpg
#   layout: <name>.layout.png

# Optional. Overrides the genre's art direction and casting for this series.
# art_style: >
# voices:
#   narrator: Charlotte

# Optional. Narrows the genre to what this series is. Without these, a series
# gets the whole genre: every subgenre (the first is the default) and every
# trope on the menu, including ones its world rules out.
# subgenres: [mystery, slice_of_life]    # the genre's own; least-used goes first
# exclude_tropes:                        # names exactly as in the genre file
#   - The hedge-witch
# series_tropes:                         # tropes only this series offers
#   - name: The map is wrong
#     note: A chart everyone trusts turns out to be out of date, and someone is relying on it.
#
# Working notes — Open Questions, the Minor Names Register — belong in
# <name>.draft.md, not here. Everything below this block is given to the agents
# verbatim, except Story Ideas, which only the ideator sees.
---

# {series}

## Premise

Two or three paragraphs on what this series is. What ties the stories together —
a place, an institution, a family, a season. What a viewer who has seen three of
them would recognize on the fourth.

## Story Engine

What every story in this series turns on, in one short paragraph: who goes
after what, and what is at stake for them. The ideator builds each outline
around this, whatever subgenre and tropes it was handed.

## Not This Series

What this series is not, as a short list. The stock moves of its genre that its
world rules out — a kind of magic user, a kind of plot, a social order that does
not exist here. The bible outranks the genre guide, so this is where to say so.

## Setting

The world the stories share, in enough detail that two stories written months
apart agree about it. Delete any subsection this series does not need.

### Technology

What exists and what does not. Name the ceiling, so nobody reaches past it.

### Magic

Whether there is any, how it works, and who can use it. "None" is an answer.

### Flora and Fauna

What lives here that a reader would not expect, and what is merely ordinary.

### Travel and Trade

How people and goods move between places, how long it takes, and what stops
them — barriers, hazards, tolls, seasons.

## Regions

One entry per region, place or stop. A bullet each: **Name:** what it is, and
what draws a story there.

## Map layout

Where the regions sit relative to each other: what is north of what, what lies
between, how far apart.

## Institutions

*Factions, guilds, households, companies — any group that shapes the world.*

Who they are, what they want, and how they get along.

## Recurring Cast

How the cast works as a whole: who links the stories, who rotates by region or
season. The characters themselves are in `recurring_cast` above.

## What recurs

The furniture of the series. A house, a village, a ship, a shop. Name the things
that will show up again so the writer reaches for them instead of inventing new
ones each time.

## What must stay consistent

Anything a later story could break by accident. Distances, incomes, who is
related to whom, what season it is relative to the others.

## What each story does on its own

Every story stands alone. A viewer arrives at any one of them first, so nothing
here may require having seen another. No recaps, no cliffhangers, no arcs that
only pay off elsewhere. The series is a shared world, not a serial.

## Story Ideas

Seeds for future stories, one bullet each. Only the ideator sees this section.
'''


# --------------------------------------------------------------------------- #
# Validation
# --------------------------------------------------------------------------- #

# The same ear check the outline validator runs, from the same helper — two
# bible characters that collide poison every future story using both, and the
# outline validator only catches it after the ideator has been paid for.
VALID_GENDERS = {"female", "male", "neutral"}

# Text the scaffold ships. Still present means the field was never filled in.
PLACEHOLDERS = ("Replace this with something a story could contradict.",)


# The optional `novella:` block: field -> (kind, what it holds). Read by the
# novella pipeline only (Bible.novella, Bible.novella_block); the story
# pipeline ignores it.
NOVELLA_FIELDS: dict[str, tuple[str, str]] = {
    "series_arc": ("text", "what the books build to, across the series"),
    "book_order": ("list", "the books' titles in reading order"),
    "pov_tense": ("text", "the default point of view and tense, e.g. close third, past"),
    "word_target": ("int", "the default word target for a new book"),
    "timeline": ("list", "dated events the books must keep to, in order"),
    "voice_notes": ("text", "how the series' prose sounds as a book"),
}


def _validate_novella(block, err, warn) -> None:
    from novella_pipeline import lengths as nlengths   # local: keep bibles light
    if not isinstance(block, dict):
        err("novella", "must be a mapping of fields",
            "e.g. `novella:` then indented `series_arc: ...`, `book_order: [...]`. "
            f"Fields: {', '.join(NOVELLA_FIELDS)}")
        return
    for key in block:
        if key not in NOVELLA_FIELDS:
            err(f"novella.{key}", "is not a novella field",
                f"Fields: {', '.join(NOVELLA_FIELDS)}")
    for key, (kind, what) in NOVELLA_FIELDS.items():
        if key not in block or block[key] is None:
            continue
        val, where = block[key], f"novella.{key}"
        if kind == "text" and not (isinstance(val, str) and val.strip()):
            err(where, "must be text", f"{what[:1].upper() + what[1:]}.")
        elif kind == "list":
            if not isinstance(val, list) or not val:
                err(where, "must be a list", f"One line each: {what}.")
            else:
                for i, item in enumerate(val):
                    if not isinstance(item, str) or not item.strip():
                        err(f"{where}[{i}]", "not a non-empty string")
        elif kind == "int":
            if isinstance(val, bool) or not isinstance(val, int) or val <= 0:
                err(where, f"{val!r} is not a whole number of words",
                    "e.g. `word_target: 55000`.")
            else:
                lo = min(s["words_min"] for s in nlengths.LENGTHS.values())
                hi = max(s["words_max"] for s in nlengths.LENGTHS.values())
                if not lo <= val <= hi:
                    warn(where, f"{val:,} words fits no book length "
                                f"({lo:,} to {hi:,})",
                         "A new book's target will sit outside its length; "
                         "`new` says so when it uses it.")
    if isinstance(block.get("book_order"), list):
        seen = [str(t).strip().lower() for t in block["book_order"] if isinstance(t, str)]
        for t in sorted({t for t in seen if seen.count(t) > 1}):
            err("novella.book_order", f"{t!r} is listed twice")


class Problem:
    """One finding. `fatal` means the ideator would fail or silently misbehave."""

    def __init__(self, fatal: bool, where: str, message: str, fix: str = ""):
        self.fatal, self.where, self.message, self.fix = fatal, where, message, fix

    def __str__(self) -> str:
        tag = "ERROR" if self.fatal else "warn "
        out = f"  {tag}  {self.where}: {self.message}"
        return out + (f"\n         → {self.fix}" if self.fix else "")


def validate(path: Path, cfg: dict | None = None) -> list[Problem]:
    """Check one bible without calling any model.

    Errors are things that will raise, or that will quietly produce a broken
    series — a name that never joins, a voice that does not exist. Warnings are
    things that work but will drift.
    """
    from . import genres  # local: genres does not import bibles, but keep it one-way

    cfg = cfg or {}
    found: list[Problem] = []
    err = lambda w, m, f="": found.append(Problem(True, w, m, f))   # noqa: E731
    warn = lambda w, m, f="": found.append(Problem(False, w, m, f))  # noqa: E731

    # --- parse ------------------------------------------------------------
    try:
        bible = _parse(path)
    except ValueError as e:
        return [Problem(True, path.name, str(e),
                        "A bible must begin with a `---` frontmatter block.")]
    except yaml.YAMLError as e:
        return [Problem(True, path.name, f"frontmatter is not valid YAML: {e}",
                        "Check indentation and that any colon inside a value is quoted.")]

    # --- genre ------------------------------------------------------------
    installed = genres.available()
    if "genre" not in bible.meta:
        err("genre", "not declared",
            f"Add `genre:` to the frontmatter. Installed: {', '.join(installed)}")
    elif bible.meta["genre"] not in installed:
        err("genre", f"{bible.meta['genre']!r} is not installed",
            f"Installed: {', '.join(installed)}")

    # --- the series' view of its genre (genres.Genre.for_series) ----------
    g = (genres.load(bible.meta["genre"])
         if bible.meta.get("genre") in installed else None)
    for key in ("subgenres", "exclude_tropes", "series_tropes"):
        val = bible.meta.get(key)
        if val is not None and not isinstance(val, list):
            err(key, "must be a list")
    if g and isinstance(bible.meta.get("subgenres"), list):
        for s in bible.meta["subgenres"]:
            if s not in g.subgenres:
                err("subgenres", f"{s!r} is not a {g.name} subgenre",
                    f"Available: {', '.join(g.subgenres)}")
    if g and isinstance(bible.meta.get("exclude_tropes"), list):
        names = {t["name"].lower() for t in g.tropes}
        for t in bible.meta["exclude_tropes"]:
            if str(t).strip().lower() not in names:
                warn("exclude_tropes", f"{t!r} is not a {g.name} trope, so excluding it does nothing",
                     "Match the name in the genre file exactly; `cli genres --tropes` "
                     "lists them.")
    seen_tropes: set[str] = set()
    for i, t in enumerate(bible.meta.get("series_tropes") or []
                          if isinstance(bible.meta.get("series_tropes"), list) else []):
        if not isinstance(t, dict) or not str(t.get("name") or "").strip():
            err(f"series_tropes[{i}]", "needs a `name`")
            continue
        if not str(t.get("note") or "").strip():
            warn(f"series_tropes[{i}]", f"{t['name']!r} has no note",
                 "The note is all the ideator sees of what the trope means.")
        key = str(t["name"]).strip().lower()
        if key in seen_tropes:
            err(f"series_tropes[{i}]", f"{t['name']!r} is listed twice")
        seen_tropes.add(key)

    if "novella" in bible.meta:
        _validate_novella(bible.meta["novella"], err, warn)

    if "series" not in bible.meta:
        warn("series", f"not set; will display as {bible.name!r}",
             'Add `series: "..."` for a proper display name.')

    if not bible.guide.strip():
        warn("prose", "the body below the frontmatter is empty",
             "The agents are given it verbatim. Describe what ties the series together.")

    # --- canon ------------------------------------------------------------
    canon = bible.meta.get("canon")
    if canon is not None and not isinstance(canon, list):
        err("canon", "must be a list of strings")
    else:
        for i, fact in enumerate(canon or []):
            if not isinstance(fact, str) or not fact.strip():
                err(f"canon[{i}]", "not a non-empty string")
            elif fact.strip() in PLACEHOLDERS:
                warn(f"canon[{i}]", "still the scaffold placeholder",
                     "Replace it or delete the line.")

    anchor = bible.meta.get("anchor_year")
    if anchor is not None and not isinstance(anchor, int):
        err("anchor_year", f"{anchor!r} is not a whole year",
            "Write it as a number, e.g. `anchor_year: 1817`.")

    minor = bible.meta.get("minor_names")
    if minor is not None and not isinstance(minor, list):
        err("minor_names", "must be a list of strings")
    else:
        for i, line in enumerate(minor or []):
            if not isinstance(line, str) or not line.strip():
                err(f"minor_names[{i}]", "not a non-empty string")

    # --- recurring cast ---------------------------------------------------
    cast = bible.meta.get("recurring_cast")
    if cast is not None and not isinstance(cast, list):
        err("recurring_cast", "must be a list")
        cast = []
    cast = cast or []

    names: list[str] = []
    alias_keys: list[tuple[str, str]] = []   # (alias, owner)
    for i, member in enumerate(cast):
        where = f"recurring_cast[{i}]"
        if not isinstance(member, dict):
            err(where, "must be a mapping of fields")
            continue
        name = member.get("name")
        if not name or not str(name).strip():
            err(where, "has no `name`",
                "Every recurring character needs one; it is the join key.")
            continue
        where = f"cast {name!r}"
        names.append(str(name))

        aliases = member.get("aliases")
        if aliases is not None:
            if not isinstance(aliases, list) or not all(
                    isinstance(a, str) and a.strip() for a in aliases):
                err(where, "`aliases` must be a list of names",
                    "e.g. `aliases: [Mrs Judith Rowe]`")
            else:
                alias_keys.extend((str(a), str(name)) for a in aliases)

        age = member.get("age")
        if age is not None and not isinstance(age, int):
            err(where, f"age {age!r} is not a whole number")

        gender = member.get("gender")
        if gender is None:
            warn(where, "no `gender`",
                 "Voice casting falls back to the female pool. Set it to "
                 f"{' / '.join(sorted(VALID_GENDERS))}.")
        elif gender not in VALID_GENDERS:
            err(where, f"gender {gender!r} is not one of "
                       f"{', '.join(sorted(VALID_GENDERS))}")

        for field in ("appearance", "dress"):
            if not str(member.get(field) or "").strip():
                warn(where, f"no `{field}`",
                     "The ideator will invent one per story, so the character's "
                     "look will drift. It goes straight into the image prompt.")

        voice = member.get("voice")
        if voice:
            library = cfg.get("elevenlabs", {}).get("voice_library", {})
            if library and voice not in library and not re.fullmatch(r"[A-Za-z0-9]{20}", str(voice)):
                err(where, f"voice {voice!r} is not in voices.yaml",
                    "Run `cli voices` to list your account's voices.")

        for field in ("role", "region", "station"):
            value = member.get(field)
            if value is not None and not isinstance(value, str):
                err(where, f"`{field}` must be text")

        portrait = member.get("portrait")
        if portrait and not (bible.cast_dir / portrait).exists():
            warn(where, f"portrait {portrait!r} not found in {bible.cast_dir.name}/",
                 "It will be generated on the first story that uses this character.")

    # --- names ------------------------------------------------------------
    lowered = [n.lower() for n in names]
    dupes = {n for n in lowered if lowered.count(n) > 1}
    for d in sorted(dupes):
        err("recurring_cast", f"duplicate name {d!r}",
            "Names are the join key and must be unique.")
    for alias, owner in alias_keys:
        others = [n for n in names if n.lower() == alias.lower()] + \
                 [o for a, o in alias_keys if a.lower() == alias.lower() and o != owner]
        if others:
            err(f"cast {owner!r}", f"alias {alias!r} is also {', '.join(others)}",
                "An alias is a join key too; it must point at one character.")

    heads = [ear_key(n) for n in names]
    clash = sorted({n for n in names if heads.count(ear_key(n)) > 1})
    if clash:
        err("recurring_cast",
            f"names too similar to tell apart by ear: {', '.join(clash)}",
            "The outline validator rejects this, so every story using both would "
            "fail after the ideator had been paid for. Rename one.")

    # --- optional structure: regions, factions, assets ----------------------
    for key, needs in (("regions", ("name",)), ("factions", ("name",))):
        items = bible.meta.get(key)
        if items is None:
            continue
        if not isinstance(items, list):
            err(key, "must be a list of mappings, each with a `name`")
            continue
        for i, item in enumerate(items):
            if not isinstance(item, dict) or not all(
                    str(item.get(n) or "").strip() for n in needs):
                err(f"{key}[{i}]", "needs a `name`")

    assets = bible.meta.get("assets")
    if assets is not None:
        if not isinstance(assets, dict):
            err("assets", "must be a mapping, e.g. `map: <name>.map.jpg`")
        else:
            for key, fname in assets.items():
                if not isinstance(fname, str) or not fname.strip():
                    err(f"assets.{key}", "must be a file name")
                elif not (bible.path.parent / fname).exists():
                    warn(f"assets.{key}", f"{fname!r} not found beside the bible")

    # --- overrides --------------------------------------------------------
    if "art_style" in bible.meta and not str(bible.meta["art_style"] or "").strip():
        err("art_style", "present but empty",
            "Delete the key, or describe the art direction.")

    voices = bible.meta.get("voices")
    if voices is not None:
        if not isinstance(voices, dict):
            err("voices", "must be a mapping, e.g. `narrator: Charlotte`")
        else:
            library = cfg.get("elevenlabs", {}).get("voice_library", {})
            narrator = voices.get("narrator")
            if narrator and library and narrator not in library:
                err("voices.narrator", f"{narrator!r} is not in voices.yaml",
                    "Run `cli voices`.")

    # --- portraits on disk with nobody to own them ------------------------
    if bible.cast_dir.exists():
        claimed = {(m.get("portrait") or f"{_slug(str(m['name']))}{ext}")
                   for m in cast if isinstance(m, dict) and m.get("name")
                   for ext in (".jpg", ".png")}
        for png in sorted(p for ext in ("*.jpg", "*.png")
                          for p in bible.cast_dir.glob(ext)):
            if png.name not in claimed:
                warn(f"{bible.cast_dir.name}/{png.name}", "no cast member claims this portrait",
                     "A renamed character leaves its old face behind. Delete it, "
                     "or point a `portrait:` at it.")

    return found


def fatal(problems: list[Problem]) -> list[Problem]:
    return [p for p in problems if p.fatal]


# A filled-in scaffold. Every field populated and nothing commented out, so the
# YAML shape is unambiguous and `bible check` passes on it immediately. The
# content is deliberately generic — it is a shape to edit, not a series to keep.
EXAMPLE = '''---
series: {series_yaml}
genre: {genre}

# Facts true in every story. Keep these to things a story could contradict —
# geography, money, who is related to whom, what everyone knows already.
# Not atmosphere; that belongs in the prose below.
canon:
  - "The village has some four hundred souls and one road out of it."
  - "The inn is the only place a stranger can sleep, and the innkeeper talks."
  - "The house at the end of the lane has stood empty for two years."

# Characters who appear across stories.
#
# `name` is the join key and is matched on the FULL string, case-insensitively.
# "Honoria Pike" will not match "Mrs Honoria Pike", and nothing warns you — the
# character simply gets a new face and a new voice. Write it as it will appear.
#
# `appearance` and `dress` go straight into the image prompt unrewritten, so
# write them for an illustrator: concrete and visual, no personality adjectives.
# Neither is shown to the text agents — put temperament in `note` instead.
recurring_cast:
  - name: Mrs Honoria Pike
    age: 58
    gender: female
    station: widow of a naval surgeon; three hundred a year and a house on the green
    appearance: Short and broad, with grey hair pinned severely under a lace cap, and small quick eyes in a round weathered face.
    dress: Black bombazine with a plain white fichu, ten years out of fashion and immaculately kept.
    note: Knows everything first and is wrong about a third of it. Never malicious, which is what makes her impossible to stop.

  - name: Mr Silas Rowe
    age: 34
    gender: male
    station: curate of the parish; eighty a year and no expectations
    appearance: Tall and thin, dark hair worn slightly too long, with the stoop of a man used to low doorways.
    dress: Worn black coat, carefully brushed, linen turned at the cuffs.
    note: Good at the work and hopeless at everything adjacent to it, particularly money.

# Optional. Overrides the genre's art direction and casting for this series.
# Add `voice: <name>` to a cast member above to pin their narration voice —
# the name must exist in voices.yaml. Run `cli voices` to check.
# art_style: >
# voices:
#   narrator: Charlotte
---

# {series}

Two or three paragraphs on what this series is. What ties the stories together —
a place, an institution, a family, a season. What a viewer who has seen three of
them would recognize on the fourth.

## What recurs

The furniture of the series. A house, a village, a ship, a shop. Name the things
that will show up again so the writer reaches for them instead of inventing new
ones each time.

## What must stay consistent

Anything a later story could break by accident. Distances, incomes, who is
related to whom, what season it is relative to the others.

## What each story does on its own

Every story stands alone. A viewer arrives at any one of them first, so nothing
here may require having seen another. No recaps, no cliffhangers, no arcs that
only pay off elsewhere. The series is a shared world, not a serial.
'''


def scaffold(name: str, genre: str, series: str | None, bibles_dir: str | Path,
             example: bool = False) -> Path:
    path = path_for(name, bibles_dir)
    if path.exists():
        raise ValueError(f"{path} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_template(EXAMPLE if example else TEMPLATE,
                                    series or name.replace("-", " ").title(), genre))
    return path


def render_template(body: str, series: str, genre: str) -> str:
    """Fill TEMPLATE or EXAMPLE. The frontmatter value is a YAML double-quoted
    scalar and JSON's escaping is valid there, so a quote or backslash in the
    series title can't break the bible; the heading gets the title as written."""
    return body.format(series=series, genre=genre,
                       series_yaml=json.dumps(series, ensure_ascii=False))
