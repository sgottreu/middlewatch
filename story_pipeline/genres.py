"""Genre registry.

Each genre is one markdown file under prompts/genres/ with a YAML frontmatter
block for the structured parts (subgenres, tropes, art direction, voice casting)
and prose below it for the voice guide the agents actually read.

One file per genre rather than a genre table plus separate prose, because the
two drift the moment they live apart: someone adds a trope to the list and never
touches the voice guide that explains how that genre handles one.

A subgenre that needs more than its one-line note has its own file under
prompts/genres/subgenres/, in the same shape: frontmatter (`label`, the
`genres` it belongs to, its one-line `note`, optional `tropes`) and a voice
guide. It is added to each listed genre's subgenres when that genre loads, and
`with_subgenres` adds its guide and tropes for a story or book that is that
subgenre. Cozy (fantasy and sci-fi) is the first.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

GENRES_DIR = Path(__file__).parent / "prompts" / "genres"
SUBGENRES_DIR = GENRES_DIR / "subgenres"


@dataclass
class Genre:
    name: str
    meta: dict[str, Any]
    guide: str  # the prose voice guide

    @property
    def subgenres(self) -> list[str]:
        return list(self.meta.get("subgenres", {}))

    @property
    def tropes(self) -> list[dict]:
        return self.meta.get("tropes", [])

    @property
    def art_style(self) -> str:
        return self.meta["art_style"].strip()

    def subgenre_note(self, subgenre: str) -> str:
        return self.meta.get("subgenres", {}).get(subgenre, "")

    def voices(self) -> dict[str, Any]:
        return self.meta.get("voices", {})

    def trope_menu(
        self,
        sample: int | None = None,
        seed: int | None = None,
        weights: dict[str, float] | None = None,
    ) -> str:
        """Render the trope list for a prompt.

        Sampling matters more than it looks. Handed all twenty every time, the
        ideator reaches for the same three highest-probability ones and the
        channel's stories start rhyming with each other. A rotating subset is
        the cheapest fix for that.

        `weights` biases which subset. A uniform sample is as likely to offer a
        trope used in the last four stories as one never used, so what stops
        repetition inside a run does nothing across one. Keys are lowercased
        trope names; anything absent weighs 1.0. Nothing is ever excluded — a
        weight only changes the odds, because fifteen tropes cannot fill a
        channel without eventually coming round again.
        """
        items = self.tropes
        if sample and sample < len(items):
            rng = random.Random(seed)
            if weights:
                items = _weighted_sample(items, sample, weights, rng)
            else:
                items = rng.sample(items, sample)
        return "\n".join(f"- **{t['name']}** — {t['note']}" for t in items)

    def for_series(self, meta: dict | None) -> "Genre":
        """This genre as one series sees it.

        A bible can narrow its genre (`subgenres`: which of the genre's
        subgenres the series uses, in order of preference; `exclude_tropes`:
        genre tropes that break the series' world) and extend it
        (`series_tropes`: `{name, note}` entries only this series uses). Without
        this, a series inherits the whole genre: Broken Edges was handed
        fantasy's first subgenre, a debt romance, and a hedge-witch trope in a
        world where nobody casts spells.

        Returns a new Genre; the voice guide is untouched. An unknown subgenre
        or excluded trope is ignored here — `bibles.validate` reports it.
        """
        if not meta:
            return self
        allowed = [str(s) for s in meta.get("subgenres") or []]
        drop = {str(t).strip().lower() for t in meta.get("exclude_tropes") or []}
        extra = [{"name": str(t["name"]).strip(), "note": str(t.get("note") or "").strip()}
                 for t in meta.get("series_tropes") or []
                 if isinstance(t, dict) and str(t.get("name") or "").strip()]
        if not (allowed or drop or extra):
            return self
        m = dict(self.meta)
        known = self.meta.get("subgenres", {})
        narrowed = {s: known[s] for s in allowed if s in known}
        if narrowed:
            m["subgenres"] = narrowed
        taken = {t["name"].lower() for t in extra}
        m["tropes"] = ([t for t in self.tropes
                        if t["name"].lower() not in drop | taken] + extra)
        return Genre(name=self.name, meta=m, guide=self.guide)

    def with_subgenres(self, names) -> "Genre":
        """This genre with the guide and tropes of each named subgenre that has
        its own file (subgenres/<name>.md) added. Other names, and None, change
        nothing: their one-line note is all there is."""
        extra = [g for g in (_subgenre_file(n) for n in names or [] if n) if g
                 and self.name in (g.meta.get("genres") or [])]
        if not extra:
            return self
        guide = "\n\n".join([self.guide] + [g.guide for g in extra])
        m = dict(self.meta)
        base = str(m.get("label") or self.name)
        m["label"] = " ".join(str(g.meta.get("label") or g.name) for g in extra) \
            + " " + base[:1].lower() + base[1:]
        have = {t["name"].lower() for t in self.tropes}
        m["tropes"] = list(self.tropes) + [t for g in extra for t in g.tropes
                                           if t["name"].lower() not in have]
        return Genre(name=self.name, meta=m, guide=guide)

    def subgenres_named(self, text: str) -> list[str]:
        """The subgenres of this genre a line of prose names, in the order
        named: "fantasy / cozy mystery" gives ["cozy", "mystery"]."""
        found = []
        for key in self.subgenres:
            m = re.search(rf"\b{re.escape(key.replace('_', ' '))}\b|\b{re.escape(key)}\b",
                          text or "", re.I)
            if m:
                found.append((m.start(), key))
        return [k for _, k in sorted(found)]

    def validate_subgenre(self, subgenre: str | None) -> str | None:
        if subgenre and subgenre not in self.subgenres:
            raise ValueError(
                f"unknown subgenre {subgenre!r} for {self.name}; "
                f"available: {', '.join(self.subgenres)}"
            )
        return subgenre


def _weighted_sample(
    items: list[dict], k: int, weights: dict[str, float], rng: random.Random
) -> list[dict]:
    """Pick k items without replacement, favouring the heavier ones.

    Uses the exponential-jump trick: give each item a key of `random ** (1/w)`
    and take the largest k. One pass, no renormalising after each draw, and a
    zero weight still cannot make an item impossible — it makes it last.
    """
    ranked = []
    for item in items:
        w = max(weights.get(str(item["name"]).lower(), 1.0), 1e-6)
        ranked.append((rng.random() ** (1.0 / w), item))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in ranked[:k]]


def _parse(path: Path) -> Genre:
    raw = path.read_text()
    if not raw.startswith("---"):
        raise ValueError(f"{path} has no frontmatter block")
    _, front, body = raw.split("---", 2)
    return Genre(name=path.stem, meta=yaml.safe_load(front) or {}, guide=body.strip())


def _subgenre_file(name: str) -> Genre | None:
    path = SUBGENRES_DIR / f"{name}.md"
    return _parse(path) if path.is_file() else None


def subgenre_files() -> list[Genre]:
    return [_parse(p) for p in sorted(SUBGENRES_DIR.glob("*.md"))]


def load(name: str, subgenres=None) -> Genre:
    """A genre. Subgenres with their own file that list this genre join its
    subgenres, after the genre's own (so a default of "the first" is
    unchanged). `subgenres` adds those subgenres' guides; see with_subgenres."""
    path = GENRES_DIR / f"{name}.md"
    if not path.exists():
        raise ValueError(f"unknown genre {name!r}; available: {', '.join(available())}")
    g = _parse(path)
    joined = {s.name: str(s.meta.get("note") or "").strip() for s in subgenre_files()
              if name in (s.meta.get("genres") or [])}
    if joined:
        own = dict(g.meta.get("subgenres") or {})
        g.meta["subgenres"] = {**own, **{k: v for k, v in joined.items() if k not in own}}
    if isinstance(subgenres, str):
        subgenres = [subgenres]
    return g.with_subgenres(subgenres)


def available() -> list[str]:
    return sorted(p.stem for p in GENRES_DIR.glob("*.md"))


def all_subgenres() -> dict[str, list[str]]:
    return {name: load(name).subgenres for name in available()}
