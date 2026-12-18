"""Committed briefs: the files in `briefs/`, and the voice template that
produces them.

A brief filled in during a voice chat is committed to `briefs/<slug>.md` (by a
skill in Scott's Claude setup, through a PR) and imported on the Briefs page.
The server only reads these files; it never writes, moves or deletes them.

**The format.** YAML frontmatter, then the brief in its template's own shape
(`brief_parse.render`):

    ---
    form: novella          # novella | audio
    length: short-novel    # novella only: novella | short-novel
    created: 2026-12-17    # the day the brief was written
    ---
    # Mirrorvale: Story Brief

    ## Premise
    ...

- The file name is the slug: lowercase letters, digits and hyphens. A novella
  made from it gets the same slug, which is how the page knows it was imported.
- `form` is required, and the parser uses it rather than guessing.
- `length` is required for a novella. An audio story's length is its Length
  section, so the header has none.
- `created` is required, as YYYY-MM-DD.
- `bible` is optional, novella only: the series bible's name. (An audio
  brief names its bible in its Series Bible section.)
- `source` is optional free text (e.g. "voice chat").
- Empty sections are allowed: Scott fills them in on the page.

    python3 -m novella_pipeline.cli parse-brief --check briefs/<slug>.md
    python3 -m novella_pipeline.cli parse-brief --voice-template novella|audio
"""

from __future__ import annotations

import datetime as dt
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from story_pipeline import bibles, genres
from story_pipeline import brief as audio_brief
from story_pipeline.agents.text import LENGTHS as AUDIO_LENGTHS

from . import brief_parse
from . import lengths as nlengths
from .brief_text import plain_title
from .bundle import BRIEF_SECTIONS as NOVELLA_SECTIONS

HEADER_KEYS = ("form", "length", "bible", "created", "source")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
_FRONT = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)
GUIDES = {"novella": dict(NOVELLA_SECTIONS), "audio": dict(audio_brief.BRIEF_SECTIONS)}


class BriefFileError(ValueError):
    pass


def split_header(text: str) -> tuple[dict | None, str, str]:
    """(header, body, problem). header is None when the text has no
    frontmatter; problem says why frontmatter that is there can't be read."""
    m = _FRONT.match((text or "").replace("\r\n", "\n"))
    if not m:
        return None, text or "", ""
    body = text.replace("\r\n", "\n")[m.end():]
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return {}, body, f"the header is not valid YAML: {str(e).splitlines()[0]}"
    if not isinstance(data, dict):
        return {}, body, "the header is not a list of `key: value` lines"
    return data, body, ""


def header_problems(header: dict | None, problem: str = "") -> list[str]:
    """What is wrong with a committed brief's header. Empty means fine."""
    if header is None:
        return ["no header: the file must start with a `---` frontmatter block "
                "naming its form (novella or audio)"]
    if problem:
        return [problem]
    out = []
    unknown = sorted(set(map(str, header)) - set(HEADER_KEYS))
    if unknown:
        out.append(f"unknown header key(s): {', '.join(unknown)} "
                   f"(allowed: {', '.join(HEADER_KEYS)})")
    form = header.get("form")
    if form not in brief_parse.FORMS:
        out.append(f"form must be novella or audio, not {form!r}")
    length = header.get("length")
    if form == "novella" and length not in nlengths.LENGTHS:
        out.append(f"a novella's length must be one of {', '.join(nlengths.LENGTHS)}, "
                   f"not {length!r}")
    if form == "audio" and length is not None:
        out.append("an audio brief has no length in its header: its length is the "
                   "## Length section")
    if form == "audio" and header.get("bible") is not None:
        out.append("an audio brief has no bible in its header: name it in the "
                   "## Series Bible section")
    bible = header.get("bible")
    if bible is not None and not isinstance(bible, str):
        out.append(f"bible must be a bible's name, not {bible!r}")
    created = header.get("created")
    if isinstance(created, dt.datetime):
        created = created.date()
    if not isinstance(created, dt.date):
        try:
            dt.date.fromisoformat(str(created))
        except ValueError:
            out.append(f"created must be a date, YYYY-MM-DD, not {created!r}")
    return out


@dataclass
class CommittedBrief:
    path: Path
    slug: str
    header: dict
    body: str
    problems: list[str] = field(default_factory=list)

    @property
    def form(self) -> str | None:
        f = self.header.get("form")
        return f if f in brief_parse.FORMS else None

    @property
    def length(self) -> str:
        return self.header.get("length") or "" if self.form == "novella" else ""

    @property
    def bible(self) -> str:
        return (self.header.get("bible") or "") if self.form == "novella" else ""

    @property
    def created(self) -> str:
        c = self.header.get("created")
        return c.isoformat() if isinstance(c, (dt.date, dt.datetime)) else str(c or "")

    @property
    def title(self) -> str:
        return plain_title(self.body, "", self.path)

    @property
    def ok(self) -> bool:
        return not self.problems

    def parse(self) -> brief_parse.Parsed:
        """The body sorted into the template its header names; no guessing."""
        if not self.ok:
            raise BriefFileError(f"{self.path}: " + "; ".join(self.problems))
        return brief_parse.parse(self.body, self.form, self.title)


def read(path: str | Path) -> CommittedBrief:
    """A committed brief, with whatever is wrong with its format in `problems`."""
    p = Path(path)
    header, body, problem = split_header(p.read_text())
    problems = header_problems(header, problem)
    if not SLUG.fullmatch(p.stem):
        problems.insert(0, f"the file name {p.name!r} is not a slug: use lowercase "
                           "letters, digits and hyphens, e.g. mirrorvale.md")
    if not problems and not re.search(r"^##\s", body, re.M):
        problems.append("no ## sections: the body must be the brief in its "
                        "template's shape")
    return CommittedBrief(p, p.stem, header or {}, body, problems)


def committed(briefs_dir: str | Path) -> list[CommittedBrief]:
    """Every brief in briefs/, top level only, README.md left out."""
    d = Path(briefs_dir)
    if not d.is_dir():
        return []
    return [read(p) for p in sorted(d.glob("*.md")) if p.name.lower() != "readme.md"]


def dump(r: brief_parse.Parsed, created: str | dt.date, length: str = "",
         bible: str = "", source: str = "") -> str:
    """A parse result as a committed brief: header, then the rendered brief."""
    if r.form not in brief_parse.FORMS:
        raise BriefFileError("no form: pick novella or audio")
    head = {"form": r.form}
    if r.form == "novella":
        head["length"] = length or nlengths.DEFAULT_LENGTH
        if bible:
            head["bible"] = bible
    head["created"] = str(created)
    if source:
        head["source"] = source
    lines = ["---", *(f"{k}: {v}" for k, v in head.items()), "---", ""]
    return "\n".join(lines) + brief_parse.render(r)


# --------------------------------------------------------------------------- #
# Check before commit
# --------------------------------------------------------------------------- #


def novella_check(b: CommittedBrief, cfg: dict):
    """`check`'s report on a committed novella brief: its body, without the
    header, against the bible and length the header names."""
    from . import check as ncheck
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / f"{b.slug}.md"
        p.write_text(b.body)
        return ncheck.check(ncheck.PlainBrief(p, bible=b.bible, length=b.length), cfg)


def check_report(path: str | Path, cfg: dict | None = None) -> tuple[bool, str]:
    """(format ok, report). The report lists the empty sections and anything
    unplaced; for a novella, `check`'s findings too. Only the format decides
    ok: empty sections and findings are Scott's to settle on the page."""
    b = read(path)
    out = [f"{b.path}"]
    if not b.ok:
        out += ["", "Format: wrong"] + [f"  {p}" for p in b.problems]
        return False, "\n".join(out) + "\n"
    r = b.parse()
    what = f"{b.form}" + (f", {b.length}" if b.form == "novella" else "")
    out += ["", f"Format: ok ({what}, created {b.created})", f"Title: {r.title}"]
    missing = [h for h in brief_parse.TEMPLATES[b.form] if h not in r.found_as]
    out += ["", "Empty sections:" if r.empty else "Empty sections: none"]
    out += [f"  {h}" + ("  (no heading)" if h in missing else "") for h in r.empty]
    if r.unplaced:
        out += ["", "Not template sections (kept, shown apart on the page):"]
        out += [f"  ## {h}" for h, _ in r.unplaced]
    if b.form == "novella" and cfg is not None:
        rep = novella_check(b, cfg)
        out += ["", "check (for the page; does not fail this command):"]
        out += [str(f) for f in rep.bible + rep.writer] or ["  nothing missing"]
    return True, "\n".join(out) + "\n"


# --------------------------------------------------------------------------- #
# Voice template
# --------------------------------------------------------------------------- #


def _spoken(guide: str) -> str:
    """A guidance note as one line to ask from: no Markdown marks, no shell
    commands, and a list run on as items separated by semicolons."""
    s = re.sub(r"\s*\(?\b[Ss]ee:\s*python3 -m [\w.]+ \w+\)?\.?", "", guide)
    s = s.replace("**", "").replace("`", "").replace(", below this note", "")
    out: list[str] = []
    items: list[str] = []
    for line in s.splitlines() + [""]:
        m = re.match(r"\s*[-*]\s+(.*)", line)
        if m:
            items.append(m.group(1).strip().rstrip(":"))
            continue
        if items:
            out.append("; ".join(items) + ".")
            items = []
        if line.strip():
            out.append(line.strip())
    s = " ".join(out)
    s = re.sub(r"\s+([,.;])", r"\1", s)
    return re.sub(r"\s{2,}", " ", s).strip()


def _choices(form: str, heading: str, bibles_dir: str) -> str:
    if heading == "Genre":
        return "The genres here are: " + ", ".join(genres.available()) + "."
    if form == "audio" and heading == "Length":
        return "It is " + " or ".join(str(m) for m in sorted(AUDIO_LENGTHS)) + " minutes."
    if heading == "Series Bible":
        found = bibles.available(bibles_dir)
        return ("The series bibles are: " + ", ".join(found) + ".") if found else ""
    return ""


def voice_template(form: str, bibles_dir: str = "bibles") -> str:
    """The template as plain text a voice session reads from, one section at a
    time. Built from the same section lists as the page and the parser, so it
    cannot drift from them; the closing part says how to write the result."""
    if form not in brief_parse.FORMS:
        raise BriefFileError("form must be novella or audio")
    heads = brief_parse.TEMPLATES[form]
    what = "a novella" if form == "novella" else "an audio story"
    out = [f"Story brief for {what}: voice template",
           "",
           "How to run this:",
           "Go through the sections below one at a time, in order. Ask the question for "
           "a section, listen, read back what you have, and move on when Scott is happy "
           "with it.",
           "Use only what Scott says. Do not invent details, names or events, and do not "
           "fill a gap with a guess.",
           "If Scott has no answer for a section, leave it empty and move on. Empty "
           "sections are filled in later on the Briefs page.",
           "",
           "First: what is the working title?"]
    if form == "novella":
        opts = "; ".join(f"a {s['label']} is {s['words_min']:,} to {s['words_max']:,} "
                         f"words in {s['chapters_min']} to {s['chapters_max']} chapters"
                         for s in (nlengths.spec(n) for n in nlengths.LENGTHS))
        out += ["", f"Then: how long is the book? {opts[0].upper() + opts[1:]}."]
        found = bibles.available(bibles_dir)
        out += ["", "Then: does it belong to a series bible, or does it stand alone?"
                + (" The series bibles are: " + ", ".join(found) + "." if found else "")]
    for i, h in enumerate(heads, 1):
        out += ["", f"Section {i} of {len(heads)}: {h}.",
                f"Ask Scott about this: {_spoken(GUIDES[form][h])}"]
        extra = _choices(form, h, bibles_dir)
        if extra:
            out.append(extra)
    skeleton = ["---", f"form: {form}"]
    if form == "novella":
        skeleton += ["length: novella", "bible: amberlight"]
    skeleton += ["created: 2026-01-31", "source: voice chat", "---",
                 "# The Working Title: Story Brief", ""]
    for h in heads:
        skeleton += [f"## {h}", "", "Scott's answer here. If he had none, leave this line out.", ""]
    rules = ["The lines between the two --- lines are the header. form stays as "
             f"{form}. created is today's date, year-month-day."]
    if form == "novella":
        rules.append("length is novella or short-novel, as Scott said; leave out "
                     "the bible line for a book that stands alone.")
    out += ["", "When every section is done:",
            "Write the brief as one Markdown file in exactly the shape below. Keep every "
            "heading, in this order, even when its section is empty. Put Scott's own "
            "words under each heading, tidied but not added to.",
            *rules,
            "Name the file after the title in lowercase with hyphens, ending in .md, "
            "for example the-working-title.md.",
            "",
            *skeleton]
    return "\n".join(out).rstrip() + "\n"
