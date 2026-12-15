"""What a draft bible still lacks, grouped as docs/story/bible-promote-checklist.md
groups it: blocking (promote refuses), recommended, optional.

Free: no model is called, and the draft is only read. The draft is parsed and
built exactly as `bible promote` would (`bible_promote.preview`), so every
`bibles.validate` error on the bible promote would write is reported as
blocking. On top of that, the checklist items validate does not check: a
`## Canon` section with a bullet, placeholder cast names ("Unnamed",
"Juniper's father"), and the recommended and optional lines and sections.

    python3 -m story_pipeline.cli bible missing [name]
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import bible_promote as bp
from . import bibles

BLOCKING, RECOMMENDED, OPTIONAL = "blocking", "recommended", "optional"
TIERS = (BLOCKING, RECOMMENDED, OPTIONAL)

# Per-character fields, by tier. A gender the promoter only guessed from words
# like "father" does not count: the checklist asks for a written line.
CAST_RECOMMENDED = ("gender", "age", "station", "appearance", "dress")
CAST_OPTIONAL = ("role", "region")

SECTIONS_RECOMMENDED = ("Premise", "Story Ideas", "Story Engine", "Not This Series")
SECTIONS_OPTIONAL = ("Regions", "Map layout", "Institutions")
SETTING_SUBSECTIONS = ("Technology", "Magic", "Flora and Fauna", "Travel and Trade")

_KIN = "|".join(sorted(bp.FEMALE | bp.MALE))
# "Unnamed", "Unknown (her father)", "TBD", "Juniper's father", "?"
_PLACEHOLDER = re.compile(
    r"\b(unnamed|unknown|nameless|tbd|tbc|placeholder)\b|\?"
    rf"|['’]s\s+(?:{_KIN})\b", re.I)


def is_placeholder(name: str) -> bool:
    return bool(_PLACEHOLDER.search(name or "")) or not re.search(r"[A-Za-z]", name or "")


@dataclass
class Report:
    name: str
    draft: Path
    series: str = ""
    genre: str = ""
    items: dict = field(default_factory=lambda: {t: [] for t in TIERS})
    # character name -> {tier: [missing fields or problems]}
    cast: dict = field(default_factory=dict)

    def add(self, tier: str, text: str) -> None:
        self.items[tier].append(text)

    def add_cast(self, who: str, tier: str, text: str) -> None:
        self.cast.setdefault(who, {t: [] for t in TIERS})[tier].append(text)

    def count(self, tier: str) -> int:
        return len(self.items[tier]) + sum(len(c[tier]) for c in self.cast.values())

    @property
    def blocked(self) -> bool:
        return self.count(BLOCKING) > 0


def drafts(bibles_dir: str | Path = "bibles") -> list[str]:
    """Names with a `bibles/<name>/<name>.draft.md`."""
    return sorted(p.parent.name for p in Path(bibles_dir).glob("*/*.draft.md")
                  if p.name == f"{p.parent.name}.draft.md")


def _cast_who(where: str) -> str | None:
    m = re.match(r"""^cast (['"])(.+)\1$""", where)
    return m.group(2) if m else None


def report(name: str, cfg: dict | None = None,
           bibles_dir: str | Path | None = None) -> Report:
    cfg = cfg or {}
    root = bibles_dir or cfg.get("bibles_dir", "bibles")
    pv = bp.preview(name, cfg, root)              # reads; never writes
    draft = bp.parse_draft(pv.draft.read_text())
    r = Report(name=name, draft=pv.draft, series=pv.meta.get("series", ""),
               genre=pv.meta.get("genre", ""))
    cast_names = {m.name for m in draft.cast}
    for m in draft.cast:                         # report in draft order
        r.cast.setdefault(m.name, {t: [] for t in TIERS})

    # --- blocking ------------------------------------------------------------
    for p in pv.problems:
        if not p["fatal"]:
            continue
        who = _cast_who(p["where"])
        if who in cast_names:
            r.add_cast(who, BLOCKING, p["message"])
        elif p["where"] == "genre":
            r.add(BLOCKING, f"`Genre:` line under the title ({p['message']}; "
                            "fantasy, scifi or regency)")
        else:
            r.add(BLOCKING, f"{p['where']}: {p['message']}")
    if not pv.meta.get("canon"):
        r.add(BLOCKING, "`## Canon` section with at least one bullet")
    for m in draft.cast:
        if is_placeholder(m.name):
            r.add_cast(m.name, BLOCKING, "a real name (this one is a placeholder)")

    # --- recommended -----------------------------------------------------------
    if not (draft.top.get("series") or draft.front.get("series")):
        r.add(RECOMMENDED, f"`Series:` line under the title (would be {r.series!r})")
    if not draft.cast:
        r.add(RECOMMENDED, "`## Recurring Cast` section with at least one character")
    for key, label in (("subgenres", "Subgenres:"), ("exclude_tropes", "Exclude tropes:")):
        if not (draft.top.get(key) or draft.front.get(key)):
            r.add(RECOMMENDED, f"`{label}` line under the title")

    sections = {bibles.heading_key(t): body for t, body, _ in draft.sections}

    def has(title: str) -> bool:
        return any(l.strip() for l in sections.get(bibles.heading_key(title), []))

    for title in SECTIONS_RECOMMENDED:
        if not has(title):
            r.add(RECOMMENDED, f"`## {title}` section")

    for m in draft.cast:
        written = {k: v for k, v in m.fields.items()
                   if k not in m.inferred and v not in (None, "", [])}
        for f in CAST_RECOMMENDED:
            if f not in written:
                guess = " (only guessed)" if f in m.fields else ""
                r.add_cast(m.name, RECOMMENDED, f + guess)
        for f in CAST_OPTIONAL:
            if f not in written:
                r.add_cast(m.name, OPTIONAL, f)

    # --- optional --------------------------------------------------------------
    setting = sections.get("setting")
    if setting is None:
        r.add(OPTIONAL, "`## Setting` section, with `### "
                        + "`, `### ".join(SETTING_SUBSECTIONS) + "`")
    else:
        subs = {bibles.heading_key(l.lstrip("#").strip())
                for l in setting if re.match(r"^###\s", l)}
        for s in SETTING_SUBSECTIONS:
            if bibles.heading_key(s) not in subs:
                r.add(OPTIONAL, f"`### {s}` under Setting")
    for title in SECTIONS_OPTIONAL:
        if not has(title):
            r.add(OPTIONAL, f"`## {title}` section")
    assets = pv.meta.get("assets") or {}
    for key, example in (("map", f"{name}.map.jpg"), ("layout", f"{name}.layout.png")):
        if key not in assets:
            r.add(OPTIONAL, f"{key} image beside the draft ({example})")
    return r


def format_report(r: Report) -> str:
    out = [f"{r.name}: {r.series} [{r.genre or 'no genre'}]  ({r.draft})"]
    for tier in TIERS:
        n = r.count(tier)
        out.append(f"  {tier.capitalize()} ({n})" + ("" if n else ": nothing missing"))
        out += [f"    - {i}" for i in r.items[tier]]
        who = [(c, v[tier]) for c, v in r.cast.items() if v[tier]]
        if who:
            out.append("    Characters:")
            out += [f"      {c}: {', '.join(v)}" for c, v in who]
    return "\n".join(out)
