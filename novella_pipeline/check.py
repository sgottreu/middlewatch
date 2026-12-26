"""What a novella bundle still needs, in one free run (no model is called).

Two groups, as `bible check` prints them, errors before warnings:

**Before a bible can be created.** Nothing to do when the pinned bible exists.
When it is only a draft, `bible_missing.report` on that draft. Otherwise a
draft is built from the brief (series, genre, premise, main characters,
setting, world rules) in a temporary folder and run through the same report,
so `bibles.validate` decides what is fatal; then each part of the bible that
`bible new --example` scaffolds is matched to the brief section that would
feed it, and the empty ones are listed.

**Before the writer can start.** The pinned bible exists, loads and passes
`bible check` (a draft that has not been promoted counts as missing; this
never promotes it); brief.md has each section the writer needs filled in; the
chapters fit `outliner.validate`; chapter 1 has beats; and the lengths the
brief asks for, and the book's pinned target, fit the outliner's limits.

    python3 -m novella_pipeline.cli check <bundle>
    python3 -m novella_pipeline.cli check <brief.md> [--section NAME] [--bible NAME]

A plain Markdown brief (an idea not yet made into a bundle) gets the same two
groups. `--section` picks one book's heading out of a larger file (e.g. the
Mirrorvale section of the ideas doc), and `--bible` names the bible it would
use. Its headings may be at any level below the title, a few common names
stand in for the brief's own (Cast for Main Characters, Ending for Intended
Ending), and the cast may be a table. With no bundle there is no outline,
chapter 1 or pinned target yet, and the report says so.

Nothing is written. The bible built from the brief lives only in a temporary
folder.
"""

from __future__ import annotations

import json
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from story_pipeline import bible_missing, bibles, genres
from story_pipeline import bible_promote as bp
from story_pipeline.bibles import AUTHOR_NOTES, strip_author_notes

from . import lengths, outliner
# Heading matching and the genre and length rules are shared with the brief
# parser (brief_parse); SECTION_ALIASES and the *_ASKED patterns are re-exported
# for callers that read them from here.
from .brief_text import (CHAPTERS_ASKED, SECTION_ALIASES, WORDS_ASKED,  # noqa: F401
                         asked_lengths, brief_sections, extract_section, section)
from .brief_text import genre_named as _genre_named
from .brief_text import genre_of as _genre_of
from .brief_text import intro_of as _intro
from .brief_text import plain_title as _plain_title
from .bundle import BRIEF_SECTIONS, Bundle, brief_body, strip_comments
from .parsing import bullets

# The brief sections the writer needs filled in (the ones `expand.brief_md`
# fills or leaves for Scott). The rest of BRIEF_SECTIONS warn when empty,
# except the ones a book may well not have or need.
WRITER_SECTIONS = ("Premise", "Genre", "Main Characters", "Setting", "Tone",
                   "Point of View and Tense", "Intended Ending")
OPTIONAL_SECTIONS = ("Open Questions This Book May Settle", "Chapter Ideas",
                     "Story Items", AUTHOR_NOTES)


# Each part of a bible, as `bible new --example` scaffolds it, and the brief
# section a bible built from this book would take it from. None: the brief has
# no section for it. Genre and canon are left to `bibles.validate` (through
# bible_missing), which reports them as errors.
BIBLE_SOURCES = {
    "recurring_cast": "Main Characters",
    "overview": "Premise",
    "what recurs": "Setting",
    "what must stay consistent": "World Rules",
    "what each story does on its own": None,
}
BIBLE_LABELS = {"recurring_cast": "recurring cast",
                "overview": "overview (what the series is)"}
BIBLE_SKIP = ("series", "genre", "canon")   # pinned, or reported by validate


@dataclass
class Finding:
    error: bool
    where: str
    message: str
    fix: str = ""

    def __str__(self) -> str:
        tag = "ERROR" if self.error else "warn "
        out = f"  {tag}  {self.where}: {self.message}"
        return out + (f"\n         → {self.fix}" if self.fix else "")


@dataclass
class Report:
    title: str
    series: str
    root: Path
    bible_note: str = ""
    bible: list[Finding] = field(default_factory=list)
    writer: list[Finding] = field(default_factory=list)

    @property
    def errors(self) -> int:
        return sum(f.error for f in self.bible + self.writer)

    @property
    def warnings(self) -> int:
        return sum(not f.error for f in self.bible + self.writer)

    @property
    def blocked(self) -> bool:
        return self.errors > 0


# --------------------------------------------------------------------------- #
# The brief
# --------------------------------------------------------------------------- #


_CAST = re.compile(r"^[-*]\s+\*\*(.+?)\*\*\s*(?:\(([^)]*)\))?\s*(.*)$")


def _cast_row(line: str) -> dict | None:
    """A cast table row, `| Name | Role |`, or None for a header, a rule or
    anything else."""
    if not line.strip().startswith("|"):
        return None
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    name = cells[0].strip("* ") if cells else ""
    if (not name or re.fullmatch(r":?-{2,}:?", name)
            or name.lower() in ("character", "characters", "name", "who")):
        return None
    role = cells[1] if len(cells) > 1 else ""
    return {"name": name, "role": role, "age": "", "station": [],
            "recurring": "recurring" in " ".join(cells[1:]).lower(), "lines": []}


def _cast_entries(text: str) -> list[dict]:
    """Main Characters bullets: `- **Name** (role, age N, station) — recurring`,
    with any indented lines under them kept as they are; or a table whose
    first column is the name and second the role."""
    out: list[dict] = []
    for line in (text or "").splitlines():
        row = _cast_row(line)
        if row:
            out.append(row)
            continue
        m = _CAST.match(line)
        if m:
            parts = [p.strip() for p in (m.group(2) or "").split(",") if p.strip()]
            entry = {"name": m.group(1).strip(), "role": "", "age": "",
                     "station": [], "recurring": "recurring" in m.group(3).lower(),
                     "lines": []}
            for i, p in enumerate(parts):
                age = re.fullmatch(r"(?:age|aged)\s+(\d{1,3})", p, re.I)
                if age:
                    entry["age"] = age.group(1)
                elif i == 0:
                    entry["role"] = p
                else:
                    entry["station"].append(p)
            out.append(entry)
        elif out and line.startswith((" ", "\t")) and line.strip():
            out[-1]["lines"].append(line)
    return out


def draft_from_brief(b: Bundle, secs: dict[str, str]) -> str:
    """The bible draft this brief would make, in the form `bible promote`
    reads. Recurring cast: the characters marked recurring, or every main
    character when none is (a new series' first book)."""
    genre = (b.pinned("genre") or _genre_of(section(secs, "Genre") or "")
             or _genre_named(getattr(b, "intro", "")))
    series = b.pinned("series") or b.title
    out = [f"# {series}", ""]
    if genre:
        out.append(f"Genre: {genre}")
    out += [f"Series: {series}", ""]
    premise = section(secs, "Premise")
    if premise:
        out += ["## Premise", "", premise, ""]
    cast = _cast_entries(section(secs, "Main Characters") or "")
    if any(c["recurring"] for c in cast):
        cast = [c for c in cast if c["recurring"]]
    if cast:
        out += ["## Recurring Cast", ""]
        for c in cast:
            out.append(f"- **{c['name']}**: {c['role']}".rstrip(": "))
            if c["role"]:
                out.append(f"  - Role: {c['role']}")
            if c["age"]:
                out.append(f"  - Age: {c['age']}")
            if c["station"]:
                out.append(f"  - Station: {', '.join(c['station'])}")
            out += c["lines"]
        out.append("")
    for heading, title in (("Setting", "Setting"),
                           ("World Rules", "What must stay consistent")):
        body = section(secs, heading)
        if body:
            out += [f"## {title}", "", body, ""]
    # Carried so the notes stay with the story; `bible promote` leaves them in
    # the draft and no agent sees them.
    notes = section(secs, AUTHOR_NOTES)
    if notes:
        out += [f"## {AUTHOR_NOTES}", "", notes, ""]
    return "\n".join(out).rstrip() + "\n"


class PlainBrief:
    """A brief in a Markdown file, not yet a bundle. Stands in for a Bundle
    where the checks only need the brief and the bible."""

    def __init__(self, path: str | Path, section_name: str | None = None,
                 bible: str = "", length: str | None = None):
        self.root = Path(path)
        text = self.root.read_text()
        heading = ""
        if section_name:
            heading, text = extract_section(text, section_name, self.root)
        self.text = text
        self.title = _plain_title(text, heading, self.root)
        self.intro = _intro(text)
        self._pinned = {"bible": bible or "", "length": lengths.spec(length)["name"]}

    def pinned(self, key: str, default=None):
        return self._pinned.get(key) or default


def bible_parts() -> list[str]:
    """The parts of a bible `bible new --example` scaffolds, in its order:
    frontmatter keys, the overview under the `#` title, then each `##`."""
    keys, heads = [], []
    for line in bibles.EXAMPLE.splitlines():
        m = re.match(r"^([a-z_]+):", line)
        if m and m.group(1) not in keys:
            keys.append(m.group(1))
        m = re.match(r"^##(?!#)\s+(.+?)\s*$", line)
        if m:
            heads.append(bibles.heading_key(m.group(1)))
    return keys + ["overview"] + heads


# --------------------------------------------------------------------------- #
# Before a bible can be created
# --------------------------------------------------------------------------- #


def _from_missing(r: bible_missing.Report, fix_where: str, source: str) -> list[Finding]:
    """bible_missing's blocking items as errors and its recommended ones as
    warnings (optional ones are left to `bible missing` itself)."""
    out: list[Finding] = []
    for tier, error in ((bible_missing.BLOCKING, True),
                        (bible_missing.RECOMMENDED, False)):
        for item in r.items[tier]:
            if source == "brief" and not error:
                continue          # draft-layout advice; bible_coverage covers the brief
            out.append(_item_finding(item, error, fix_where, source))
        if source == "brief" and not error:
            out += _cast_gaps(r, tier)
            continue
        for who, tiers in r.cast.items():
            if tiers[tier]:
                out.append(Finding(error, f"cast {who!r}", ", ".join(tiers[tier]),
                                   f"Fix {who} in {fix_where}."))
    return out


def _cast_gaps(r: bible_missing.Report, tier: str) -> list[Finding]:
    """Characters missing the same fields, as one warning each set: a brief
    often names a dozen people with none of the bible's fields yet."""
    groups: dict[tuple, list[str]] = {}
    for who, tiers in r.cast.items():
        if tiers[tier]:
            key = tuple(f.replace(" (only guessed)", "") for f in tiers[tier])
            groups.setdefault(key, []).append(who)
    fix = ("Give each a `- **Name** (role, age N, station)` bullet in the brief's "
           "Main Characters, with lines under it such as `  - Gender: female` and "
           "`  - Appearance: ...`.")
    return [Finding(False, "cast", f"{', '.join(who)}: the bible will want "
                    f"{', '.join(fields)}", fix)
            for fields, who in groups.items()]


def _item_finding(item: str, error: bool, fix_where: str, source: str) -> Finding:
    if source == "brief" and item.startswith("`Genre:`"):
        return Finding(error, "genre", "the brief names no installed genre",
                       "Start the brief's ## Genre with one of "
                       f"{', '.join(genres.available())} (e.g. `fantasy / cozy mystery`).")
    if source == "brief" and item.startswith("`## Canon`"):
        return Finding(error, "canon", "the brief has no canon facts for the bible",
                       "Canon is what every book in the series keeps (places, who is "
                       "related to whom). The brief has no section for it: write it "
                       "in the bible draft's ## Canon, from World Rules and Setting.")
    return Finding(error, "bible", item, f"Fix it in {fix_where}.")


def bible_coverage(secs: dict[str, str]) -> list[Finding]:
    """Each bible part with nothing in the brief to start from, as warnings."""
    out = []
    for part in bible_parts():
        if part in BIBLE_SKIP:
            continue
        label = BIBLE_LABELS.get(part, part[:1].upper() + part[1:])
        src = BIBLE_SOURCES.get(part)
        if src is None:
            out.append(Finding(False, "bible", f"the brief has nothing for {label}",
                               "Write it in the bible draft."))
        elif not section(secs, src):
            out.append(Finding(False, "bible",
                               f"{label} has nothing to start from: the brief's "
                               f"## {src} is empty",
                               f"Fill in ## {src}, or write it in the bible draft."))
    return out


def bible_findings(b: Bundle, cfg: dict, secs: dict[str, str]) -> tuple[str, list[Finding]]:
    bdir = cfg.get("bibles_dir") or "bibles"
    name = b.pinned("bible") or ""
    if name and bibles.path_for(name, bdir).exists():
        return (f"Bible {name!r} exists, so there is nothing to create. "
                "It is checked below, under the writer.", [])
    if name and bp.draft_path(name, bdir).exists():
        where = str(bp.draft_path(name, bdir))
        try:
            r = bible_missing.report(name, cfg, bdir)
        except bp.PromoteError as e:
            return "", [Finding(True, "bible", f"the draft {where} does not parse: {e}",
                                f"Fix {where}.")]
        return (f"Bible {name!r} is a draft ({where}). What it still lacks before "
                f"it can be promoted (`python3 -m story_pipeline.cli bible missing "
                f"{name}` has the full checklist):",
                _from_missing(r, where, "draft"))
    none = "No bible named" if isinstance(b, PlainBrief) else "No bible is pinned"
    note = none if not name else f"No bible or draft {name!r} in {bdir}/"
    with tempfile.TemporaryDirectory() as tmp:
        stem = "from-brief"
        p = bp.draft_path(stem, tmp)
        p.parent.mkdir(parents=True)
        p.write_text(draft_from_brief(b, secs))
        try:
            r = bible_missing.report(stem, cfg, tmp)
        except bp.PromoteError as e:
            return note + ".", [Finding(True, "bible", str(e), "")]
        found = _from_missing(r, "the brief", "brief")
    return (f"{note}. A bible built from this brief would need:",
            found + bible_coverage(secs))


# --------------------------------------------------------------------------- #
# Before the writer can start
# --------------------------------------------------------------------------- #


def bible_ready(b: Bundle, cfg: dict) -> list[Finding]:
    bdir = cfg.get("bibles_dir") or "bibles"
    name = b.pinned("bible") or ""
    if not name:
        if isinstance(b, PlainBrief):
            return [Finding(True, "bible", "no bible named",
                            "Pass `--bible NAME` to check against an existing bible, "
                            "and create the novella with `cli new --bible NAME`.")]
        return [Finding(True, "bible", "no bible is pinned",
                        "Create the novella with `--bible NAME`, or set "
                        f"`pinned.bible` in {b.manifest_path} to a promoted bible.")]
    path = bibles.path_for(name, bdir)
    if not path.exists():
        if bp.draft_path(name, bdir).exists():
            return [Finding(True, "bible", f"{name!r} is a draft that has not been "
                            "promoted, so the writer has no bible",
                            f"See what it lacks with `python3 -m story_pipeline.cli "
                            f"bible missing {name}`, then promote it when it is "
                            "ready. This check never promotes.")]
        return [Finding(True, "bible", f"no bible {name!r} in {bdir}/",
                        f"Write bibles/{name}/{name}.draft.md and promote it, or pin "
                        "an existing bible.")]
    return [Finding(p.fatal, f"bible {name!r} {p.where}", p.message, p.fix)
            for p in bibles.validate(path, cfg)]


def brief_ready(b, secs: dict[str, str]) -> list[Finding]:
    if isinstance(b, Bundle) and not b.brief_path.exists():
        return [Finding(True, "brief", f"no {b.brief_path}",
                        "Recreate the bundle, or write brief.md with the sections "
                        "`novella_pipeline.cli new` writes.")]
    out = []
    for heading, _ in BRIEF_SECTIONS:
        if heading in OPTIONAL_SECTIONS:
            continue
        need = heading in WRITER_SECTIONS
        body = section(secs, heading)
        if body is None:
            out.append(Finding(need, "brief", f"no ## {heading} section",
                               f"Add `## {heading}` to the brief and fill it in."))
        elif not body:
            out.append(Finding(need, "brief", f"## {heading} is empty",
                               "Fill it in (the guidance note under the heading says "
                               "what goes there)."))
    return out


def _outline_cast(b: Bundle) -> list:
    """The cast of the current generated outline, for the recurring-name check."""
    v = b.manifest().get("outline_version")
    if not v:
        return []
    try:
        meta = json.loads(b.outline_version_path(v, "json").read_text())
    except (OSError, json.JSONDecodeError):
        return []
    cast = (meta.get("outline") or {}).get("cast")
    return cast if isinstance(cast, list) else []


def outline_ready(b: Bundle, cfg: dict) -> list[Finding]:
    """The chapters the writer would work from, through the outliner's own
    validator. They come from the manifest and each chapter's beats.md, which
    is where both the outliner and `cli beats` put them."""
    chapters = b.chapters()
    run = f"python3 -m novella_pipeline.cli outline {b.root}"
    if not chapters:
        return [Finding(True, "outline", "no chapters yet",
                        f"Run `{run}` (paid), or add chapters with `cli beats`.")]
    out = []
    numbers = [c["n"] for c in chapters]
    if numbers != list(range(1, len(numbers) + 1)):
        out.append(Finding(True, "outline", f"chapters are numbered "
                           f"{', '.join(map(str, numbers))}; the writer expects 1 to "
                           f"{len(numbers)} with no gaps",
                           "Add the missing chapters with `cli beats`."))
    o = {"title": b.title, "logline": b.title, "cast": _outline_cast(b),
         "chapters": [{"title": c.get("title") or "",
                       "target_words": c.get("target_words"),
                       "beats": bullets(b.beats(c["n"]))} for c in chapters]}
    bible = None
    name = b.pinned("bible") or ""
    if name:
        try:
            bible = bibles.load(name, cfg.get("bibles_dir") or "bibles")
        except ValueError:
            bible = None          # bible_ready reports it
    fix = (f"Re-run `{run}` (paid), or fix the chapter with `python3 -m "
           f"novella_pipeline.cli beats {b.root} --chapter N`.")
    out += [Finding(True, "outline", p, fix)
            for p in outliner.validate(o, outliner.target_words(b), bible, lengths.of(b))]
    return out


def no_bundle(b: PlainBrief) -> list[Finding]:
    """A plain brief has no outline, chapters or pinned target yet."""
    # `new` takes the series from the bible. Naming the book there instead would
    # put each book of a series in its own novellas/<series>/ folder.
    home = (f" --bible {b.pinned('bible')}" if b.pinned("bible")
            else f' --series "{b.title}"')
    length = f" --length {b.pinned('length')}"
    return [Finding(True, "outline", "no bundle yet, so no outline and no chapter 1",
                    f'Create it with `python3 -m novella_pipeline.cli new --title '
                    f'"{b.title}"{home}{length}`, put this brief in '
                    "its brief.md, then run the outliner (paid) or add chapters "
                    "with `cli beats`.")]


def chapter_one_ready(b: Bundle) -> list[Finding]:
    one = next((c for c in b.chapters() if c["n"] == 1), None)
    if one is None:
        return [Finding(True, "chapter 1", "there is no chapter 1",
                        f"Run the outliner, or `python3 -m novella_pipeline.cli beats "
                        f"{b.root} --chapter 1 --title T --beats-file F`.")]
    if not b.beats(1).strip():
        return [Finding(True, "chapter 1", "has no beats",
                        f"`python3 -m novella_pipeline.cli beats {b.root} --chapter 1 "
                        "--beats-file F`, one `- beat` per line.")]
    return []


def _span(lo: int, hi: int, unit: str) -> str:
    return f"{lo:,} {unit}" if lo == hi else f"{lo:,} to {hi:,} {unit}"


def _switch(b, chapters=None, words=None) -> str:
    """Advice naming another length that would hold what the brief asks for."""
    here = lengths.of(b)["name"]
    other = [n for n in lengths.fitting(chapters, words) if n != here]
    if not other:
        return ""
    if isinstance(b, PlainBrief):
        return f" A {lengths.spec(other[0])['label']} fits: check with `--length {other[0]}`."
    return (f" A {lengths.spec(other[0])['label']} fits; the length is pinned when the "
            f"book is made, so make it with `--length {other[0]}`.")


def lengths_ready(b, text: str) -> list[Finding]:
    """The lengths the brief asks for against the book's own length
    (lengths.py), and, for a bundle, its pinned target against both."""
    out = []
    s = lengths.of(b)
    label, cmin, cmax = s["label"], s["chapters_min"], s["chapters_max"]
    plan_lo, plan_hi = lengths.book_range(s)
    pinned = outliner.target_words(b) if isinstance(b, Bundle) else None
    if pinned is not None:
        if not plan_lo <= pinned <= plan_hi:
            out.append(Finding(True, "length", f"the book is pinned at {pinned:,} words; "
                               f"a {label} can be planned at {plan_lo:,} to {plan_hi:,} "
                               f"({cmin}-{cmax} chapters of {s['chapter_floor']:,}-"
                               f"{s['chapter_ceiling']:,})",
                               f"Set `pinned.target_words` in {b.manifest_path} within "
                               "those limits." + _switch(b, words=(pinned, pinned))))
        elif not s["words_min"] <= pinned <= s["words_max"]:
            out.append(Finding(False, "length", f"the book is pinned at {pinned:,} words, "
                               f"outside a {label}'s {s['words_min']:,}-{s['words_max']:,}",
                               "The outliner will still plan to it." +
                               _switch(b, words=(pinned, pinned))))
    chapters, words = asked_lengths(text)
    for lo, hi in chapters:
        if lo < cmin or hi > cmax:
            out.append(Finding(True, "length", f"the brief asks for "
                               f"{_span(lo, hi, 'chapters')}; a {label} is planned at "
                               f"{cmin} to {cmax}",
                               f"Bring the brief within {cmin}-{cmax} chapters." +
                               _switch(b, chapters=(lo, hi))))
    for lo, hi in words:
        if lo < plan_lo or hi > plan_hi:
            out.append(Finding(True, "length", f"the brief asks for "
                               f"{_span(lo, hi, 'words')}; a {label} can be planned at "
                               f"{plan_lo:,} to {plan_hi:,}",
                               "Bring the brief within those limits." +
                               _switch(b, words=(lo, hi))))
            continue
        if not (s["words_min"] <= lo and hi <= s["words_max"]):
            out.append(Finding(False, "length", f"the brief asks for "
                               f"{_span(lo, hi, 'words')}, outside a {label}'s "
                               f"{s['words_min']:,}-{s['words_max']:,}",
                               "The outliner plans to the pinned target." +
                               _switch(b, words=(lo, hi))))
        if pinned is not None and not (lo * (1 - outliner.WORDS_TOLERANCE) <= pinned
                                       <= hi * (1 + outliner.WORDS_TOLERANCE)):
            out.append(Finding(False, "length", f"the brief asks for "
                               f"{_span(lo, hi, 'words')}, but the book is pinned at "
                               f"{pinned:,}, which is what the outliner plans to",
                               f"Change the brief, or `pinned.target_words` in "
                               f"{b.manifest_path}."))
    return out


# --------------------------------------------------------------------------- #
# The report
# --------------------------------------------------------------------------- #


def _sorted(found: list[Finding]) -> list[Finding]:
    return [f for f in found if f.error] + [f for f in found if not f.error]


def check(b: Bundle | PlainBrief, cfg: dict) -> Report:
    if isinstance(b, PlainBrief):
        text = b.text
    else:
        text = b.brief_path.read_text() if b.brief_path.exists() else ""
    secs = brief_sections(text)
    r = Report(title=b.title, series=b.pinned("series") or "", root=b.root)
    r.bible_note, found = bible_findings(b, cfg, secs)
    r.bible = _sorted(found)
    book = (no_bundle(b) if isinstance(b, PlainBrief)
            else outline_ready(b, cfg) + chapter_one_ready(b))
    r.writer = _sorted(bible_ready(b, cfg) + brief_ready(b, secs) + book
                       + lengths_ready(b, strip_author_notes(text)))
    return r


def _count(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def format_report(r: Report) -> str:
    series = f"  [{r.series}]" if r.series else "  (plain brief, no bundle)"
    out = [f"{r.title}{series}  {r.root}", "", "Before a bible can be created"]
    if r.bible_note:
        out.append(f"  {r.bible_note}")
    out += [str(f) for f in r.bible]
    if not r.bible and not r.bible_note:
        out.append("  nothing missing")
    out += ["", "Before the writer can start"]
    out += [str(f) for f in r.writer] or ["  nothing missing"]
    verdict = ("blocked" if r.blocked
               else "nothing blocks: the writer can start on chapter 1")
    out += ["", f"{_count(r.errors, 'error')}, {_count(r.warnings, 'warning')}: {verdict}."]
    return "\n".join(out)
