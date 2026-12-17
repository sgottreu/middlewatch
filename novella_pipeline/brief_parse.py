"""Sort a story brief written in any shape into the novella or audio template.

Free: no model is called. It reads Markdown (a whole file, or one book's
section of a larger one, as `check --section` takes it), guesses whether the
brief is for a novella or an audio story, and places its text in that
template's sections, matching headings the way `check` does (`brief_text`).

    python3 -m novella_pipeline.cli parse-brief FILE [--section NAME]
                                                [--form novella|audio]
                                                [--render | --json]

**The guess.** Each form has clues, collected as the brief writes them so the
review page can show what the guess rests on:

- novella: a word count of 10,000 or more ("50,000 to 60,000 words"), a number
  of chapters ("15 to 20 chapters"), "novel", "novella", "Kindle";
- audio: minutes ("a 30-minute story"), "narration" or "narrated", "episode",
  "audio", or a Length section of 15 or 30.

More distinct clues wins. None either way, or a tie, is "couldn't tell": the
result says so and names no form, and the caller picks one. A form passed in
is used as given and nothing is guessed.

**The sort.** Each template section takes the brief's section of that name or
one of its aliases. Genre is filled from the prose when the brief has no Genre
section ("a cozy fantasy novel"), by the rule `check` uses; an audio brief's
Length likewise ("a 30-minute story"). Text under any other heading is kept,
with its heading, as unplaced, and the text before the first heading is kept
as the intro. Nothing is dropped.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from story_pipeline import brief as audio_brief
from story_pipeline.agents.text import LENGTHS as AUDIO_LENGTHS

from .brief_text import (CHAPTERS_ASKED, HEADING, WORDS_ASKED, brief_sections,
                         extract_section, find_section, genre_named, intro_of,
                         plain_title)
from .bundle import BRIEF_SECTIONS as NOVELLA_SECTIONS
from .bundle import brief_body, strip_comments
from .bundle import brief_md as novella_brief_md

FORMS = ("novella", "audio")
TEMPLATES = {
    "novella": [h for h, _ in NOVELLA_SECTIONS],
    "audio": [h for h, _ in audio_brief.BRIEF_SECTIONS],
}

# A word count at or above this is a book, not a 15- or 30-minute story (which
# runs 2,250 to 4,500 words).
NOVELLA_WORDS = 10_000

_MINUTES = re.compile(r"\b(\d+)[\s-]*(?:minutes?|mins?)\b", re.I)
_NOVELLA_WORDS = re.compile(r"\b(?:novel|novella|novels|novellas|kindle)\b", re.I)
# "narrator" is left out: "an unreliable narrator" is said of books too.
_AUDIO_WORDS = re.compile(r"\b(?:narration|narrated|episodes?|audio)\b", re.I)


@dataclass
class Parsed:
    form: str | None            # "novella", "audio", or None when it couldn't tell
    guessed: bool               # False when the caller named the form
    clues: dict[str, list[str]]  # form -> the brief's words that point to it
    title: str
    intro: str
    sections: dict[str, str]    # template heading -> text, "" when empty, in order
    found_as: dict[str, str] = field(default_factory=dict)   # heading -> brief's own
    derived: dict[str, str] = field(default_factory=dict)    # heading -> where from
    unplaced: list[tuple[str, str]] = field(default_factory=list)  # (heading, text)

    @property
    def filled(self) -> list[str]:
        return [h for h, v in self.sections.items() if v]

    @property
    def empty(self) -> list[str]:
        return [h for h, v in self.sections.items() if not v]

    @property
    def verdict(self) -> str:
        """One line for the page: what the form is, and why."""
        if not self.guessed:
            return f"{self.form}, as named"
        if self.form:
            return f"Guessed {self.form}: " + ", ".join(f"'{c}'" for c in self.clues[self.form])
        if not any(self.clues.values()):
            return ("Couldn't tell novella from audio story: the brief names no "
                    "word count, chapter count, minutes or format. Pick one.")
        return ("Couldn't tell novella from audio story: "
                + "; ".join(f"{f} " + ", ".join(f"'{c}'" for c in self.clues[f])
                            for f in FORMS) + ". Pick one.")

    def to_dict(self) -> dict:
        d = asdict(self)
        d.update(verdict=self.verdict, filled=self.filled, empty=self.empty,
                 unplaced=[{"heading": h, "text": t} for h, t in self.unplaced])
        return d


def _unique(found: list[str]) -> list[str]:
    seen, out = set(), []
    for f in found:
        k = " ".join(f.lower().split())
        if k not in seen:
            seen.add(k)
            out.append(" ".join(f.split()))
    return out


def clues(text: str, secs: dict[str, str] | None = None) -> dict[str, list[str]]:
    """What in the brief points to each form, as written."""
    text = strip_comments(text)
    novella: list[str] = []
    for m in WORDS_ASKED.finditer(text):
        top = m[3] or m[1]
        n = int(top.replace(",", "")) * (1000 if (m[4] or m[2]) else 1)
        if n >= NOVELLA_WORDS:
            novella.append(m[0])
    novella += [m[0] for m in CHAPTERS_ASKED.finditer(text)]
    novella += [m[0] for m in _NOVELLA_WORDS.finditer(text)]

    audio = [m[0] for m in _MINUTES.finditer(text)]
    audio += [m[0] for m in _AUDIO_WORDS.finditer(text)]
    secs = brief_sections(text) if secs is None else secs
    k = find_section(secs, "Length")
    if k is not None:
        first = next((l.strip() for l in secs[k].splitlines() if l.strip()), "")
        if re.fullmatch(r"\d+", first) and int(first) in AUDIO_LENGTHS:
            audio.append(f"{k}: {first}")
    return {"novella": _unique(novella), "audio": _unique(audio)}


def guess(found: dict[str, list[str]]) -> str | None:
    n, a = len(found["novella"]), len(found["audio"])
    if n == a:
        return None
    return "novella" if n > a else "audio"


def _minutes(text: str) -> str:
    """The first runtime the prose states that the audio dial offers."""
    for m in _MINUTES.finditer(strip_comments(text)):
        if int(m[1]) in AUDIO_LENGTHS:
            return m[1]
    return ""


def parse(text: str, form: str | None = None, title: str = "") -> Parsed:
    """Sort `text` into the template for `form`, guessing the form if None."""
    if form is not None and form not in FORMS:
        raise ValueError(f"form must be one of {', '.join(FORMS)}, not {form!r}")
    secs = brief_sections(text)
    found = clues(text, secs)
    chosen = form or guess(found)
    intro = intro_of(text)

    # An undecided brief is still sorted, against every section of both
    # templates, so the page can show what was found before a form is picked.
    headings = TEMPLATES[chosen] if chosen else list(dict.fromkeys(
        TEMPLATES["novella"] + TEMPLATES["audio"]))
    sections: dict[str, str] = {}
    found_as: dict[str, str] = {}
    used: set[str] = set()
    for h in headings:
        k = find_section(secs, h)
        if k is not None and k not in used:
            used.add(k)
            found_as[h] = k
            sections[h] = secs[k] if brief_body(secs[k]) else ""
        else:
            sections[h] = ""

    derived: dict[str, str] = {}
    prose = "\n".join([intro, sections.get("Premise", "")])
    if "Genre" in sections and not sections["Genre"]:
        g = genre_named(prose)
        if g:
            sections["Genre"] = g
            derived["Genre"] = "named in the text"
    if "Length" in sections and not sections["Length"]:
        m = _minutes(prose)
        if m:
            sections["Length"] = m
            derived["Length"] = "stated in the text"

    unplaced = [(k, v) for k, v in secs.items() if k not in used]
    return Parsed(form=chosen, guessed=form is None, clues=found, title=title,
                  intro=intro, sections=sections, found_as=found_as,
                  derived=derived, unplaced=unplaced)


def _headed(text: str, form: str | None) -> tuple[str, str | None]:
    """A committed brief (`briefs/`, see brief_file) names its form in a
    frontmatter header: use that rather than guessing, and drop the header.
    A form asked for still wins."""
    from .brief_file import split_header
    header, body, _ = split_header(text)
    if header is None:
        return text, form
    named = header.get("form")
    return body, form or (named if named in FORMS else None)


def parse_file(path: str | Path, section_name: str | None = None,
               form: str | None = None) -> Parsed:
    """`parse` on a file, or on one book's section of it (`--section`)."""
    p = Path(path)
    text, form = _headed(p.read_text(), form)
    heading = ""
    if section_name:
        heading, text = extract_section(text, section_name, p)
    return parse(text, form, plain_title(text, heading, p))


def unwrap(text: str) -> tuple[str, str]:
    """(heading, body) when the text is one book's section pasted whole: it
    opens (after any `#` title) on the only heading at its level, which is not
    a template section, with deeper headings under it. Else ("", text).

    Without this a pasted `## Mirrorvale` would be the brief's one section and
    everything under it would be its body.
    """
    lines = text.splitlines()
    heads = [(i, len(m.group(1)), m.group(2).strip()) for i, m in
             ((i, HEADING.match(l)) for i, l in enumerate(lines)) if m]
    below_title = [h for h in heads if h[1] >= 2]
    if not below_title:
        return "", text
    top = min(h[1] for h in below_title)
    at_top = [h for h in below_title if h[1] == top]
    i, _, name = below_title[0]
    before = [l for l in lines[:i] if l.strip() and not HEADING.match(l)]
    known = any(find_section({name: ""}, h) for f in FORMS for h in TEMPLATES[f])
    if len(at_top) != 1 or at_top[0] != below_title[0] or before or known \
            or len(below_title) < 2:
        return "", text
    return name, "\n".join(lines[i + 1:]).strip() + "\n"


def parse_pasted(text: str, section_name: str | None = None,
                 form: str | None = None) -> Parsed:
    """`parse` on text pasted into the brief page: one book's section of it
    when `section_name` is given (as `check --section`), and a single wrapping
    heading taken as the title."""
    text, form = _headed((text or "").replace("\r\n", "\n"), form)
    heading = ""
    if (section_name or "").strip():
        heading, text = extract_section(text, section_name, Path("the pasted text"))
    else:
        heading, text = unwrap(text)
    return parse(text, form, plain_title(text, heading, Path("brief")))


def render(r: Parsed, form: str | None = None) -> str:
    """The result as a brief in its template's own shape. Unplaced text follows
    the template's sections under its own headings, so nothing is lost."""
    form = form or r.form
    if form not in FORMS:
        raise ValueError("no form: the brief didn't say; pick novella or audio")
    fill = {h: v for h, v in r.sections.items() if h in TEMPLATES[form]}
    extra: list[str] = []
    if r.unplaced:
        extra = ["<!-- Not matched to a section of the template; kept as written. -->", ""]
        for h, t in r.unplaced:
            extra += [f"## {h}", "", t, ""] if t else [f"## {h}", ""]
    title = r.title or "Story Brief"
    if form == "novella":
        return novella_brief_md(title, fill, intro=r.intro, extra=extra)
    return audio_brief.brief_md(f"{title}: Story Brief", fill, intro=r.intro, extra=extra)


def format_report(r: Parsed) -> str:
    out = [r.title or "(untitled)", "", r.verdict]
    for f in FORMS:
        if r.guessed and r.clues[f] and f != r.form:
            out.append(f"  (also pointing to {f}: "
                       + ", ".join(f"'{c}'" for c in r.clues[f]) + ")")
    out += ["", "Filled:" if r.filled else "Filled: none"]
    for h in r.filled:
        how = (f"  (from ## {r.found_as[h]})" if h in r.found_as and r.found_as[h] != h
               else f"  ({r.derived[h]})" if h in r.derived else "")
        out.append(f"  {h}{how}")
    out += ["", "Empty:" if r.empty else "Empty: none"]
    out += [f"  {h}" for h in r.empty]
    out += ["", "Unplaced:" if r.unplaced else "Unplaced: none"]
    for h, t in r.unplaced:
        words = len(t.split())
        out.append(f"  ## {h}  ({words} word{'s' if words != 1 else ''})")
    return "\n".join(out) + "\n"
