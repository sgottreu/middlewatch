"""Novella command line. Run from the repo root:

    python3 -m novella_pipeline.cli new --series "Broken Edges" --title "Glasswood" --bible NAME [--length short-novel]
    python3 -m novella_pipeline.cli expand stories/<arc>/<slug> [--series S]      # free
    python3 -m novella_pipeline.cli outline <bundle> [--note "..."]               # paid
    python3 -m novella_pipeline.cli beats <bundle> --chapter 1 --title T --beats-file F
    python3 -m novella_pipeline.cli draft <bundle> --chapter 1 [--note "..."]     # paid
    python3 -m novella_pipeline.cli review <bundle> --chapter 1                   # paid
    python3 -m novella_pipeline.cli approve <bundle> --chapter 1 --summary-file F [--details-file F]
    python3 -m novella_pipeline.cli send-back <bundle> --chapter 1 --to outlined
    python3 -m novella_pipeline.cli status <bundle>
    python3 -m novella_pipeline.cli check <bundle>                            # free
    python3 -m novella_pipeline.cli check <brief.md> [--section S] [--bible NAME] [--length L]
    python3 -m novella_pipeline.cli parse-brief <brief.md> [--section S] [--form novella|audio] [--render|--json]  # free
    python3 -m novella_pipeline.cli parse-brief --check briefs/<slug>.md        # free: a committed brief's format
    python3 -m novella_pipeline.cli parse-brief --voice-template novella|audio  # free
    python3 -m novella_pipeline.cli sort-brief REQUEST.json --out SUGGESTIONS.json  # paid: the Briefs page's sort job

<bundle> is a path (novellas/<series>/<slug>) or a bare slug. outline, draft and review
stream the model's text to stdout as it arrives, which is what the review
page's job log shows.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from story_pipeline import bibles
from story_pipeline import config as cfgmod

from . import brief_file, brief_parse, brief_sort
from . import check as checkmod
from . import expand as expandmod
from . import outliner, stages
from . import lengths
from .bundle import Bundle, resolve
from .parsing import bullets
from .workflow import NEXT_ACTION, Stage


def _progress(**fields) -> None:
    """One marker line for the review server (runner.MARKER), only under MW_PROGRESS."""
    if os.environ.get("MW_PROGRESS"):
        print("::progress " + json.dumps(fields), flush=True)


def _open(args, cfg) -> Bundle:
    return Bundle.open(resolve(cfg.get("novellas_dir") or "novellas", args.bundle))


def _stream(piece: str) -> None:
    sys.stdout.write(piece)
    sys.stdout.flush()


def _read_file(path: str | None) -> str:
    return Path(path).read_text() if path else ""


def cmd_new(args, cfg) -> None:
    bible = None
    if args.bible:
        bible = bibles.load(args.bible, cfg.get("bibles_dir") or "bibles")
    series = args.series or (bible.series if bible else "")
    genre = args.genre or (bible.meta.get("genre", "") if bible else "")
    b = Bundle.create(cfg.get("novellas_dir") or "novellas", args.title, series,
                      genre=genre, bible=args.bible or "", slug=args.slug,
                      target_words=args.target_words
                      or lengths.series_target(bible, args.length),
                      length=args.length)
    print(f"created {b.root}")
    _warn_target(b)
    print("next: write brief.md and outline.md, then add chapter beats "
          "(cli beats, or the Novellas page)")


def _warn_target(b: Bundle) -> None:
    """A pinned target outside the book's length is allowed, but say so."""
    s = lengths.of(b)
    tw = b.pinned("target_words")
    if not s["words_min"] <= tw <= s["words_max"]:
        print(f"note: {tw:,} words is outside a {s['label']}'s "
              f"{s['words_min']:,}-{s['words_max']:,}; the outliner plans to "
              f"{tw:,} in {s['chapters_min']}-{s['chapters_max']} chapters")


def cmd_expand(args, cfg) -> None:
    b = expandmod.expand(cfg, args.story, series=args.series, title=args.title,
                         slug=args.slug, target_words=args.target_words,
                         length=args.length)
    print(f"created {b.root} from {args.story}")
    _warn_target(b)
    print("next: read and fill in brief.md (tone, point of view), then run "
          f"`python3 -m novella_pipeline.cli outline {b.root}` (paid)")


def cmd_outline(args, cfg) -> None:
    b = _open(args, cfg)
    note = args.note or _read_file(args.note_file)
    outliner.check_ready(b, cfg)
    _progress(event="start", stage="outline", total=1, done=0)
    print(f"Outlining {b.title}…\n", flush=True)

    def retry(problems):
        print("\n\nThe outline was rejected; asking once more:\n"
              + "\n".join(f"- {x}" for x in problems) + "\n", flush=True)
        _progress(event="retry", stage="outline", problems=problems, total=1, done=0)

    res = outliner.outline(cfg, b, note=note, on_text=_stream, on_retry=retry)
    print("\n\n" + outliner.summary_line(res), flush=True)
    if res.written:
        print(f"chapters written: {', '.join(map(str, res.written))}", flush=True)
    if res.skipped:
        print(f"skipped (past Outlined, beats left as drafted): "
              f"{', '.join(map(str, res.skipped))}", flush=True)
    if res.extra:
        print(f"not in this outline, left alone: {', '.join(map(str, res.extra))}",
              flush=True)
    _progress(event="done", stage="outline", version=res.version,
              chapters=len(res.outline["chapters"]), written=res.written,
              skipped=res.skipped, total=1, done=1)


def cmd_beats(args, cfg) -> None:
    b = _open(args, cfg)
    beats = _read_file(args.beats_file) if args.beats_file else None
    ch = b.save_plan(args.chapter, args.title or "", args.target_words, beats)
    print(f"chapter {ch['n']}: {ch.get('title') or 'untitled'} "
          f"({ch['target_words']:,} words) — {ch['stage']}")


def cmd_draft(args, cfg) -> None:
    b = _open(args, cfg)
    note = args.note or _read_file(args.note_file)
    _progress(event="start", stage="draft", n=args.chapter, total=1, done=0)
    print(f"Drafting chapter {args.chapter} of {b.title}…\n", flush=True)
    v, result = stages.draft(cfg, b, args.chapter, note=note, on_text=_stream)
    print(f"\n\nSaved as version {v} ({len(result.text.split()):,} words).", flush=True)
    if not result.parsed:
        print("warning: the reply did not follow the format; the whole reply was "
              "kept as the draft.", flush=True)
    _progress(event="done", stage="draft", n=args.chapter, version=v,
              words=len(result.text.split()), parsed=result.parsed, total=1, done=1)


def cmd_review(args, cfg) -> None:
    b = _open(args, cfg)
    _progress(event="start", stage="review", n=args.chapter, total=1, done=0)
    print(f"Reviewing chapter {args.chapter} of {b.title}…\n", flush=True)
    r = stages.review(cfg, b, args.chapter, on_text=_stream)
    lint = r.get("lint") or {}
    print(f"\n\nReview saved. Linter: {lint.get('errors', 0)} errors, "
          f"{lint.get('total', 0)} findings in all.", flush=True)
    _progress(event="done", stage="review", n=args.chapter,
              lint_errors=lint.get("errors", 0), lint_total=lint.get("total", 0),
              total=1, done=1)


def cmd_approve(args, cfg) -> None:
    b = _open(args, cfg)
    summary = _read_file(args.summary_file)
    details = bullets(_read_file(args.details_file)) if args.details_file else []
    if args.details_file and not details:
        # A details file of plain lines rather than bullets.
        details = [l.strip() for l in _read_file(args.details_file).splitlines() if l.strip()]
    out = stages.approve(cfg, b, args.chapter, summary, details, author=args.author)
    print(f"chapter {args.chapter} approved")
    if out["changelog"]:
        print(f"{len(out['details'])} new detail(s) logged in {out['changelog']}")


def cmd_send_back(args, cfg) -> None:
    b = _open(args, cfg)
    st = b.send_back(args.chapter, args.to)
    print(f"chapter {args.chapter} is now {st.label}")


def cmd_status(args, cfg) -> None:
    b = _open(args, cfg)
    m = b.manifest()
    p = m.get("pinned", {})
    print(f"{p.get('title')}  [{p.get('series')}]  bible: {p.get('bible') or '-'}  "
          f"genre: {p.get('genre') or '-'}  length: {lengths.of(b)['label']}")
    print(f"{b.word_count():,} of {p.get('target_words', 0):,} words")
    for c in b.chapters():
        st = Stage(c["stage"])
        v = b.current(c["n"])
        print(f"  {c['n']:>2}. {c.get('title') or 'untitled':<32} {st.label:<16} "
              f"v{v or 0}  next: {NEXT_ACTION[st]}")
    if m.get("spend"):
        print("spend: " + ", ".join(f"{k}={v}" for k, v in sorted(m["spend"].items())))


def cmd_check(args, cfg) -> None:
    path = Path(args.bundle)
    if path.is_file():
        b = checkmod.PlainBrief(path, args.section, args.bible or "", args.length)
    else:
        if args.section or args.bible or args.length:
            raise ValueError("--section, --bible and --length are for a plain brief "
                             "file; a bundle uses the bible and length it pinned")
        b = _open(args, cfg)
    r = checkmod.check(b, cfg)
    print(checkmod.format_report(r))
    if r.blocked:
        raise SystemExit(1)


def cmd_parse_brief(args, cfg) -> None:
    if args.voice_template:
        if args.file:
            raise ValueError("--voice-template takes no brief file")
        print(brief_file.voice_template(args.voice_template,
                                        cfg.get("bibles_dir") or "bibles"), end="")
        return
    if not args.file:
        raise ValueError("give a brief file (or --voice-template novella|audio)")
    if args.check:
        if args.section or args.form:
            raise ValueError("--check reads a committed brief whole: its header "
                             "names the form")
        ok, report = brief_file.check_report(args.file, cfg)
        print(report, end="")
        if not ok:
            raise SystemExit(1)
        return
    r = brief_parse.parse_file(args.file, args.section, args.form)
    if args.json:
        print(json.dumps(r.to_dict(), indent=2))
    elif args.render:
        if not r.form:
            raise ValueError(r.verdict + " Pass --form novella or --form audio.")
        print(brief_parse.render(r), end="")
    else:
        print(brief_parse.format_report(r), end="")


def cmd_sort_brief(args, cfg) -> None:
    _progress(event="start", stage="sort", total=1, done=0)
    print("Sorting the unplaced text into the template…\n", flush=True)
    out = brief_sort.run_file(cfg, args.request, args.out, on_text=_stream)
    print(f"\n\n{len(out['suggestions'])} suggestion(s), "
          f"{len(out['rejected'])} rejected.", flush=True)
    for r in out["rejected"]:
        print(f"  rejected ({r['section'] or '?'}): {r['problem']}", flush=True)
    _progress(event="done", stage="sort", suggestions=len(out["suggestions"]),
              rejected=len(out["rejected"]), total=1, done=1)


def main(argv=None):
    p = argparse.ArgumentParser(prog="novella_pipeline", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", default="config.yaml")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("new", help="create a novella bundle; free")
    s.add_argument("--title", required=True)
    s.add_argument("--series", help="defaults to the bible's series")
    s.add_argument("--bible", help="series bible, read in place from bibles/")
    s.add_argument("--genre", help="defaults to the bible's genre")
    s.add_argument("--slug")
    s.add_argument("--length", choices=list(lengths.LENGTHS), default=lengths.DEFAULT_LENGTH,
                   help="novella (10-16 chapters, 25-40k words) or short-novel "
                        "(15-20 chapters, 50-60k); pinned")
    s.add_argument("--target-words", type=int,
                   help="defaults to the length's (30,000 novella, 55,000 short novel)")
    s.set_defaults(fn=cmd_new)

    s = sub.add_parser("expand", help="seed a novella from a story bundle; free")
    s.add_argument("story", help="stories/<arc>/<slug>")
    s.add_argument("--series", help="defaults to the story's bible's series")
    s.add_argument("--title", help="defaults to the story's title")
    s.add_argument("--slug")
    s.add_argument("--length", choices=list(lengths.LENGTHS), default=lengths.DEFAULT_LENGTH,
                   help="novella or short-novel; pinned")
    s.add_argument("--target-words", type=int, help="defaults to the length's")
    s.set_defaults(fn=cmd_expand)

    s = sub.add_parser("outline", help="plan the chapters from the brief; PAID")
    s.add_argument("bundle")
    s.add_argument("--note", default="")
    s.add_argument("--note-file")
    s.set_defaults(fn=cmd_outline)

    s = sub.add_parser("beats", help="add a chapter or set its title, length and beats; free")
    s.add_argument("bundle")
    s.add_argument("--chapter", type=int, required=True)
    s.add_argument("--title")
    s.add_argument("--target-words", type=int)
    s.add_argument("--beats-file")
    s.set_defaults(fn=cmd_beats)

    s = sub.add_parser("draft", help="run the writer on one chapter; PAID")
    s.add_argument("bundle")
    s.add_argument("--chapter", type=int, required=True)
    s.add_argument("--note", default="")
    s.add_argument("--note-file")
    s.set_defaults(fn=cmd_draft)

    s = sub.add_parser("review", help="run the editor on your edit; PAID")
    s.add_argument("bundle")
    s.add_argument("--chapter", type=int, required=True)
    s.set_defaults(fn=cmd_review)

    s = sub.add_parser("approve", help="lock a reviewed chapter; free")
    s.add_argument("bundle")
    s.add_argument("--chapter", type=int, required=True)
    s.add_argument("--summary-file", required=True)
    s.add_argument("--details-file", help="new details, one bullet each, for the bible's changelog")
    s.add_argument("--author")
    s.set_defaults(fn=cmd_approve)

    s = sub.add_parser("send-back", help="move a chapter to an earlier stage; free")
    s.add_argument("bundle")
    s.add_argument("--chapter", type=int, required=True)
    s.add_argument("--to", required=True, choices=[x.value for x in Stage])
    s.set_defaults(fn=cmd_send_back)

    s = sub.add_parser("status", help="chapters and stages; free")
    s.add_argument("bundle")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("check", help="what is missing before the bible and the writer; free")
    s.add_argument("bundle", help="a bundle, or a plain Markdown brief file")
    s.add_argument("--section", help="brief file only: the heading of one book in it")
    s.add_argument("--bible", help="brief file only: the bible it would use")
    s.add_argument("--length", choices=list(lengths.LENGTHS),
                   help="brief file only: the book length it would be (default novella)")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("parse-brief", help="guess novella or audio story and sort a brief "
                                           "into its template; free")
    s.add_argument("file", nargs="?", help="a Markdown brief, in any shape")
    s.add_argument("--section", help="the heading of one book in the file")
    s.add_argument("--form", choices=brief_parse.FORMS,
                   help="use this template rather than guessing")
    out = s.add_mutually_exclusive_group()
    out.add_argument("--render", action="store_true",
                     help="print the brief in the template's own shape")
    out.add_argument("--json", action="store_true", help="print the whole result as JSON")
    out.add_argument("--check", action="store_true",
                     help="check a committed brief (briefs/<slug>.md) is in the format: "
                          "exits 1 if its header is wrong; lists its empty sections")
    out.add_argument("--voice-template", choices=brief_parse.FORMS, metavar="FORM",
                     help="print the template for a voice session to fill in, "
                          "novella or audio")
    s.set_defaults(fn=cmd_parse_brief)

    s = sub.add_parser("sort-brief", help="paid: sort a brief's unplaced text into its "
                                          "template (the Briefs page runs this as a job)")
    s.add_argument("request", help="the request JSON the review server wrote")
    s.add_argument("--out", required=True, help="where to write the suggestions JSON")
    s.set_defaults(fn=cmd_sort_brief)

    args = p.parse_args(argv)
    cfgmod.load_env()
    cfg = cfgmod.load(args.config)
    try:
        args.fn(args, cfg)
    except (ValueError, FileNotFoundError) as e:
        print(f"error: {e}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
