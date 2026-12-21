"""The Briefs page: paste a story brief, sort it into the novella or audio-story
template, fill in what is missing, and save it where its pipeline reads it. Or
import a committed brief from `briefs/` into the same form.

A plugin of the review server (see server.PLUGIN_MODULES). It must not import
server — that module is still loading when this one is imported.

Everything here is free except one action. Parsing (novella_pipeline.brief_parse)
and checking (novella_pipeline.check for a novella; the `new` flags' own rules for
an audio story) call no model, and nothing is written until a save:

- a novella is created with the novella pipeline's `Bundle.create` (title,
  series, genre, bible, length), and the brief becomes its `brief.md`;
- an audio brief is written to `audio-briefs/<name>.md` (`audio_briefs_dir` in
  config), a file `python3 -m story_pipeline.cli new --brief` reads.

Committed briefs (`briefs/<slug>.md`, `committed_briefs_dir`; the format is in
novella_pipeline.brief_file) are read-only here: listing and importing one
writes nothing, and saving it writes to the two places above, never to
`briefs/`. A committed novella brief counts as imported once a bundle with its
slug exists; an audio one once `audio-briefs/<slug>.md` does.

Two actions are paid, each armed on the page first and run as a detached job
through `runner.start_command`, like the novella outliner:

- running the ideator on a saved audio brief (`brief-<name>`);
- sorting a brief's unplaced text into its template (`brief-sort-<slug>`,
  novella_pipeline.brief_sort). Its suggestions only reach the form when Scott
  accepts them, and accepting adds to a section, never replaces it.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from novella_pipeline import brief_file, brief_parse, brief_sort
from novella_pipeline import check as ncheck
from novella_pipeline import lengths as nlengths
from novella_pipeline.brief_text import asked_lengths, genre_of
from novella_pipeline.bundle import BRIEF_SECTIONS as NOVELLA_SECTIONS
from novella_pipeline.bundle import Bundle as NovellaBundle
from novella_pipeline.bundle import NovellaError, find_bundle

from . import runner
from .. import bibles, genres
from .. import brief as audio_brief
from ..agents.text import LENGTHS as AUDIO_LENGTHS
from ..bundle import slugify

PIPELINE = "brief"
PAGE = Path(__file__).with_name("briefs.html")
_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")

GUIDES = {"novella": dict(NOVELLA_SECTIONS), "audio": dict(audio_brief.BRIEF_SECTIONS)}


def release(cfg: dict, meta: dict) -> None:
    """Nothing to put back: the ideator writes a story bundle only once its
    reply is complete, so a job killed part-way leaves nothing behind."""
    return None


def _audio_briefs_dir(cfg: dict) -> Path:
    return Path(cfg.get("audio_briefs_dir") or "audio-briefs")   # config.DEFAULTS


def _committed_dir(cfg: dict) -> Path:
    return Path(cfg.get("committed_briefs_dir") or "briefs")


def _bibles_dir(cfg: dict) -> str:
    return cfg.get("bibles_dir") or "bibles"


def _brief_path(cfg: dict, name: str) -> Path:
    """audio-briefs/<name>.md, with the name confined to a plain slug."""
    if not _NAME.fullmatch(name or ""):
        raise ValueError(f"not a brief name: {name!r} (lowercase letters, digits and -)")
    return _audio_briefs_dir(cfg) / f"{name}.md"


# --------------------------------------------------------------------------- #
# Reads
# --------------------------------------------------------------------------- #


def options(cfg: dict) -> dict:
    """What the page's selects offer, and the saved audio briefs."""
    d = _audio_briefs_dir(cfg)
    return {
        "bibles": bibles.available(_bibles_dir(cfg)),
        "genres": genres.available(),
        "novella_lengths": [{"value": k, "label": v["label"]}
                            for k, v in nlengths.LENGTHS.items()],
        "audio_lengths": sorted(AUDIO_LENGTHS),
        "saved": sorted(p.stem for p in d.glob("*.md")) if d.is_dir() else [],
        "audio_briefs_dir": str(d),
        "committed_dir": str(_committed_dir(cfg)),
    }


def _novella_length(text: str) -> str:
    """The book length the brief's prose asks for, if exactly one fits it."""
    chapters, words = asked_lengths(text)
    fit = nlengths.fitting(chapters[0] if chapters else None, words[0] if words else None)
    return fit[0] if (chapters or words) and len(fit) == 1 else ""


def _fields(r: brief_parse.Parsed, form: str) -> list[dict]:
    return [{"heading": h, "guide": GUIDES[form][h], "text": r.sections.get(h, ""),
             "found_as": r.found_as.get(h, ""), "derived": r.derived.get(h, "")}
            for h in brief_parse.TEMPLATES[form]]


def parse(cfg: dict, body: dict) -> dict:
    """Sort pasted text into a template. With `form`, that template and no
    guess; without, the parser's guess, which may be none."""
    text = body.get("text") or ""
    if not text.strip():
        raise ValueError("Paste a brief first.")
    form = body.get("form") or None
    return _response(cfg, brief_parse.parse_pasted(text, body.get("section") or None, form))


def _response(cfg: dict, r: brief_parse.Parsed, settings: dict | None = None) -> dict:
    """A parse result as the page's form: fields, settings and findings.
    `settings` (from a committed brief's header) override what is read off
    the text."""
    out = {"form": r.form, "guessed": r.guessed, "verdict": r.verdict, "clues": r.clues,
           "title": r.title, "intro": r.intro,
           "unplaced": [{"heading": h, "text": t} for h, t in r.unplaced]}
    if not r.form:
        out["fields"] = []
        return out
    out["fields"] = _fields(r, r.form)
    whole = "\n".join([r.intro] + [v for h, v in r.sections.items()
                                  if h != bibles.AUTHOR_NOTES])
    if r.form == "novella":
        out["settings"] = {"length": _novella_length(whole) or nlengths.DEFAULT_LENGTH,
                           "genre": genre_of(r.sections.get("Genre", "")),
                           "bible": "", "series": ""}
        out["settings"].update(settings or {})
    out["check"] = check(cfg, {**_draft_of(out), "form": r.form,
                               **out.get("settings", {})})
    return out


def _draft_of(parsed: dict) -> dict:
    return {"title": parsed["title"], "intro": parsed["intro"],
            "fields": {f["heading"]: f["text"] for f in parsed["fields"]},
            "unplaced": parsed["unplaced"]}


def _parsed(body: dict) -> brief_parse.Parsed:
    """The page's edited form, back into a parse result to render."""
    form = body.get("form")
    if form not in brief_parse.FORMS:
        raise ValueError("form must be novella or audio")
    fields = body.get("fields") or {}
    if not isinstance(fields, dict):
        raise ValueError("fields must be an object of section -> text")
    sections = {h: str(fields.get(h) or "").replace("\r\n", "\n").strip()
                for h in brief_parse.TEMPLATES[form]}
    unplaced = [(str(u.get("heading") or "").strip(), str(u.get("text") or "").strip())
                for u in (body.get("unplaced") or []) if isinstance(u, dict)]
    return brief_parse.Parsed(form=form, guessed=False, clues={}, sections=sections,
                              title=str(body.get("title") or "").strip(),
                              intro=str(body.get("intro") or "").strip(),
                              unplaced=[u for u in unplaced if u[0] or u[1]])


def markdown(body: dict) -> str:
    return brief_parse.render(_parsed(body))


def _finding(f) -> dict:
    return {"error": f.error, "where": f.where, "message": f.message, "fix": f.fix}


def _novella_check(cfg: dict, md: str, bible: str, length: str) -> dict:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "brief.md"
        p.write_text(md)
        r = ncheck.check(ncheck.PlainBrief(p, bible=bible, length=length or None), cfg)
    return {"bible_note": r.bible_note, "bible": [_finding(f) for f in r.bible],
            "writer": [_finding(f) for f in r.writer], "blocked": r.blocked,
            "errors": r.errors, "warnings": r.warnings}


def _audio_findings(cfg: dict, sections: dict[str, str]) -> list[dict]:
    """The empty sections, and any setting `new --brief` would refuse, worded
    as the flag's error is."""
    out: list[dict] = []
    flags = audio_brief.settings(sections)
    given = dict(zip(flags[::2], flags[1::2]))
    genre, sub, bible = given.get("--genre"), given.get("--subgenre"), given.get("--bible")
    installed = genres.available()
    if genre is not None and genre not in installed:
        out.append({"error": True, "where": "Genre", "fix": "",
                    "message": f"argument --genre: invalid choice: {genre!r} (choose from "
                               + ", ".join(repr(g) for g in installed) + ")"})
    elif genre and sub:
        try:
            genres.load(genre).validate_subgenre(sub)
        except ValueError as e:
            out.append({"error": True, "where": "Genre", "message": str(e), "fix": ""})
    length = given.get("--length")
    if length is not None:
        if not re.fullmatch(r"\d+", length):
            msg = f"argument --length: invalid int value: {length!r}"
        elif int(length) not in AUDIO_LENGTHS:
            msg = (f"argument --length: invalid choice: {int(length)} (choose from "
                   + ", ".join(str(m) for m in sorted(AUDIO_LENGTHS)) + ")")
        else:
            msg = ""
        if msg:
            out.append({"error": True, "where": "Length", "message": msg, "fix": ""})
    if bible and bible not in bibles.available(_bibles_dir(cfg)):
        out.append({"error": True, "where": "Series Bible", "fix": "see: cli bibles",
                    "message": f"no bible called {bible!r} in {_bibles_dir(cfg)}/"})
    if not genre and not bible:
        out.append({"error": True, "where": "Genre", "fix": "",
                    "message": "need a --genre, or a --bible that declares one"})
    for h, _ in audio_brief.BRIEF_SECTIONS:
        if not sections.get(h):
            optional = h in ("Length", "Series Bible", bibles.AUTHOR_NOTES) or (h == "Genre" and bible)
            out.append({"error": False, "where": h, "fix": "",
                        "message": "empty" + (" (optional)" if optional else "")})
    return out


def check(cfg: dict, body: dict) -> dict:
    """Findings for the form as edited, and the brief it would save. Free."""
    r = _parsed(body)
    md = brief_parse.render(r)
    if r.form == "novella":
        length = body.get("length") or ""
        if length and length not in nlengths.LENGTHS:
            raise ValueError(f"no book length {length!r}; available: "
                             + ", ".join(nlengths.LENGTHS))
        return {"form": "novella", "markdown": md,
                **_novella_check(cfg, md, (body.get("bible") or "").strip(), length)}
    findings = _audio_findings(cfg, r.sections)
    return {"form": "audio", "markdown": md, "findings": findings,
            "errors": sum(f["error"] for f in findings),
            "warnings": sum(not f["error"] for f in findings),
            "blocked": any(f["error"] for f in findings)}


# --------------------------------------------------------------------------- #
# Committed briefs (briefs/): read-only
# --------------------------------------------------------------------------- #


def _imported(cfg: dict, b: brief_file.CommittedBrief) -> bool:
    if b.form == "novella":
        try:
            find_bundle(cfg.get("novellas_dir") or "novellas", b.slug)
            return True
        except (NovellaError, FileNotFoundError):
            return False
    if b.form == "audio":
        return (_audio_briefs_dir(cfg) / f"{b.slug}.md").is_file()
    return False


def committed(cfg: dict) -> dict:
    """The briefs in briefs/, newest first, each with whether it is imported."""
    out = []
    for b in brief_file.committed(_committed_dir(cfg)):
        out.append({"slug": b.slug, "title": b.title, "form": b.form,
                    "length": b.length, "bible": b.bible, "created": b.created,
                    "problems": b.problems, "imported": _imported(cfg, b)})
    out.sort(key=lambda e: (e["created"], e["slug"]), reverse=True)
    return {"dir": str(_committed_dir(cfg)), "briefs": out}


def import_brief(cfg: dict, body: dict) -> dict:
    """A committed brief opened in the form, under the form its header names.
    Reads only; saving it is the page's ordinary save."""
    slug = str(body.get("slug") or "")
    if not brief_file.SLUG.fullmatch(slug):
        raise ValueError(f"not a brief slug: {slug!r}")
    path = _committed_dir(cfg) / f"{slug}.md"
    if not path.is_file():
        raise FileNotFoundError(f"no committed brief {path}")
    b = brief_file.read(path)
    if not b.ok:
        raise ValueError(f"{path} is not in the committed format: " + "; ".join(b.problems))
    settings = {"length": b.length, "bible": b.bible} if b.form == "novella" else None
    if settings and b.bible:
        try:
            settings["series"] = bibles.load(b.bible, _bibles_dir(cfg)).series
        except (ValueError, FileNotFoundError):
            pass                         # check reports the unknown bible
    out = _response(cfg, b.parse(), settings)
    out["imported_from"] = {"slug": slug, "path": str(path), "created": b.created,
                            "imported": _imported(cfg, b)}
    return out


# --------------------------------------------------------------------------- #
# Writes
# --------------------------------------------------------------------------- #


def save(cfg: dict, body: dict) -> dict:
    r = _parsed(body)
    md = brief_parse.render(r)
    if r.form == "novella":
        name = (body.get("bible") or "").strip()
        bible = bibles.load(name, _bibles_dir(cfg)) if name else None
        series = (body.get("series") or "").strip() or (bible.series if bible else "")
        genre = (genre_of(r.sections.get("Genre", ""))
                 or (bible.meta.get("genre", "") if bible else ""))
        b = NovellaBundle.create(cfg.get("novellas_dir") or "novellas", r.title, series,
                                 genre=genre, bible=name, length=body.get("length") or None,
                                 slug=(body.get("slug") or None),
                                 target_words=nlengths.series_target(
                                     bible, body.get("length") or None))
        b.brief_path.write_text(md)
        return {"ok": True, "form": "novella", "slug": b.slug, "path": str(b.brief_path),
                "url": f"/novellas#/n/{b.slug}"}
    name = (body.get("name") or "").strip() or slugify(r.title or "brief")
    path = _brief_path(cfg, name)
    if path.exists() and not body.get("overwrite"):
        raise ValueError(f"{path} already exists. Pick another name, or save over it.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md)
    audio_brief.read(path)               # the file `new --brief` would read; refuse if not
    return {"ok": True, "form": "audio", "name": name, "path": str(path),
            "command": f"python3 -m story_pipeline.cli new --brief {path}"}


# --------------------------------------------------------------------------- #
# The paid ideator job (audio briefs)
# --------------------------------------------------------------------------- #


def _key(name: str) -> str:
    return f"brief-{name}"


def job(cfg: dict, name: str) -> dict:
    _brief_path(cfg, name)
    j = runner.status(_key(name))
    j.pop("progress", None)
    return j


def log(cfg: dict, name: str, offset: int = 0) -> dict:
    _brief_path(cfg, name)
    return runner.log_chunk(_key(name), offset)


def start_ideate(cfg: dict, name: str) -> dict:
    """Run `story_pipeline new --brief` on a saved brief. Paid: one ideator
    call. Refused, free, when the brief has a setting the flags would refuse."""
    path = _brief_path(cfg, name)
    if not path.is_file():
        raise FileNotFoundError(f"no saved brief {name}")
    found = _audio_findings(cfg, audio_brief.sections(path.read_text()))
    bad = [f for f in found if f["error"]]
    if bad:
        raise ValueError("Fix the brief first: " + "; ".join(
            f"{f['where']}: {f['message']}" for f in bad))
    argv = [sys.executable, "-m", "story_pipeline.cli",
            "--config", cfg.get("_config_path", "config.yaml"),
            "new", "--brief", str(path)]
    runner.start_command(_key(name), "ideate", argv, pipeline=PIPELINE,
                         busy=f"{name} already has the ideator running.", brief=name)
    return {"ok": True, "job": job(cfg, name)}


def cancel(cfg: dict, name: str) -> dict:
    _brief_path(cfg, name)
    runner.cancel(_key(name))
    return {"ok": True, "job": job(cfg, name)}


# --------------------------------------------------------------------------- #
# The paid sort job (unplaced text -> template sections)
# --------------------------------------------------------------------------- #


def _sort_key(slug: str) -> str:
    if not _NAME.fullmatch(slug or ""):
        raise ValueError(f"not a brief name: {slug!r} (lowercase letters, digits and -)")
    return f"brief-sort-{slug}"


def _sort_files(slug: str) -> tuple[Path, Path]:
    d = runner.runs_dir() / _sort_key(slug)
    return d / "request.json", d / "suggestions.json"


def start_sort(cfg: dict, body: dict) -> dict:
    """Ask the model to sort the form's unplaced text. Paid: one call. Refused,
    free, when there is nothing to sort."""
    try:
        req = brief_sort.request_from(body)
    except brief_sort.SortError as e:
        raise ValueError(str(e)) from None
    if not _NAME.fullmatch(req["slug"]):
        req["slug"] = slugify(req["slug"]) or "brief"
    request, out = _sort_files(req["slug"])
    key = _sort_key(req["slug"])
    current = runner.latest(key)
    if current and current.get("status") == "running":
        raise ValueError(f"{req['slug']} already has a sort running.")
    request.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    request.write_text(json.dumps(req, indent=2))
    argv = [sys.executable, "-m", "novella_pipeline.cli",
            "--config", cfg.get("_config_path", "config.yaml"),
            "sort-brief", str(request), "--out", str(out)]
    runner.start_command(key, "sort", argv, pipeline=PIPELINE,
                         busy=f"{req['slug']} already has a sort running.", brief=req["slug"])
    return {"ok": True, "slug": req["slug"], "job": sort_job(cfg, req["slug"])}


def sort_job(cfg: dict, slug: str) -> dict:
    j = runner.status(_sort_key(slug))
    j.pop("progress", None)
    return j


def sort_result(cfg: dict, slug: str) -> dict:
    """The vetted suggestions of the last sort, once the job has written them."""
    _, out = _sort_files(slug)
    if not out.is_file():
        raise FileNotFoundError(f"no suggestions for {slug} yet")
    return json.loads(out.read_text())


def sort_accept(cfg: dict, slug: str, body: dict) -> dict:
    """Accept one suggestion into the form as the page holds it. Free; writes
    nothing (the form is saved by Save, as ever)."""
    request, _ = _sort_files(slug)
    if not request.is_file():
        raise FileNotFoundError(f"no sort for {slug}")
    req = json.loads(request.read_text())
    try:
        return brief_sort.accept(req, body.get("fields") or {}, body.get("unplaced") or [],
                                 body.get("suggestion") or {})
    except brief_sort.SortError as e:
        raise ValueError(str(e)) from None


# --------------------------------------------------------------------------- #
# Routing
# --------------------------------------------------------------------------- #

_JOB = re.compile(r"^/api/brief/saved/(?P<name>[^/]+)/(?P<what>job|log|cancel|run)$")
_SORT = re.compile(r"^/api/brief/sort/(?P<name>[^/]+)/(?P<what>job|log|cancel|result|accept)$")


def _answer(handler, fn) -> bool:
    """Run fn and send its result; map our errors to 400/404 instead of a 500."""
    try:
        handler._json(fn())
    except FileNotFoundError as e:
        handler._json({"error": str(e) or "not found"}, 404)
    except (ValueError, KeyError) as e:
        handler._json({"error": str(e)}, 400)
    return True


def handle_get(handler, cfg: dict, path: str) -> bool:
    if path in ("/briefs", "/briefs.html"):
        handler._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        return True
    if path == "/api/brief":
        return _answer(handler, lambda: options(cfg))
    if path == "/api/brief/committed":
        return _answer(handler, lambda: committed(cfg))
    m = _SORT.match(path)
    if m and m["what"] in ("job", "log", "result"):
        name = unquote(m["name"])
        if m["what"] == "job":
            return _answer(handler, lambda: sort_job(cfg, name))
        if m["what"] == "result":
            return _answer(handler, lambda: sort_result(cfg, name))
        q = parse_qs(urlparse(handler.path).query)
        return _answer(handler, lambda: runner.log_chunk(
            _sort_key(name), int((q.get("from") or ["0"])[0] or 0)))
    m = _JOB.match(path)
    if not m or m["what"] not in ("job", "log"):
        return False
    name = unquote(m["name"])
    if m["what"] == "job":
        return _answer(handler, lambda: job(cfg, name))
    q = parse_qs(urlparse(handler.path).query)
    return _answer(handler, lambda: log(cfg, name, int((q.get("from") or ["0"])[0] or 0)))


def handle_post(handler, cfg: dict, path: str, body: dict) -> bool:
    routes = {"/api/brief/parse": parse, "/api/brief/check": check,
              "/api/brief/save": save, "/api/brief/import": import_brief,
              "/api/brief/sort": start_sort}
    if path in routes:
        return _answer(handler, lambda: routes[path](cfg, body))
    m = _SORT.match(path)
    if m and m["what"] == "accept":
        name = unquote(m["name"])
        return _answer(handler, lambda: sort_accept(cfg, name, body))
    if m and m["what"] == "cancel":
        name = unquote(m["name"])
        return _answer(handler, lambda: (runner.cancel(_sort_key(name)),
                                         {"ok": True, "job": sort_job(cfg, name)})[1])
    m = _JOB.match(path)
    if not m or m["what"] not in ("run", "cancel"):
        return False
    name = unquote(m["name"])
    if m["what"] == "run":
        return _answer(handler, lambda: start_ideate(cfg, name))
    return _answer(handler, lambda: cancel(cfg, name))
