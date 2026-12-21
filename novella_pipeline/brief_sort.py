"""The Briefs page's one optional paid step besides the ideator: ask a model to
sort a brief's unplaced text (headings that matched no template section) into
the template's sections.

It moves Scott's words; it never writes new ones. The reply is checked
(`vet`): every suggested piece must be found in the unplaced text, or it is
rejected and shown as such. A suggestion never replaces a section: accepting
one on the page adds its text after whatever the section holds. Text the model
can't place stays unplaced.

One `llm.complete_json` call (`models.brief_sorter`), run as a job by the
review server:

    python3 -m novella_pipeline.cli sort-brief REQUEST.json --out SUGGESTIONS.json

Spend: a brief is not a bundle yet, so there is no manifest to count tokens
in. The call is recorded with `spend.record_llm` against `BriefSpend`, whose
ledger rows are kept apart from story and novella spend: pipeline "brief",
stage "brief_sort", the slug and title the book or story will get, and the
form in the notes. The token counts also go into the suggestions file.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from story_pipeline import llm, spend
from story_pipeline.bibles import AUTHOR_NOTES
from story_pipeline.bundle import slugify

from . import brief_parse

STAGE = "brief_sort"
PIPELINE = "brief"          # ledger.PIPELINES: brief spend, kept apart

SYSTEM = """You sort the text of a story brief into the sections of a template.

You move the author's words. You never write new ones: no summaries, no
rewording, no filling gaps. Every piece you return must be copied exactly,
character for character, from the UNPLACED TEXT you are given. You may split a
block into pieces and put each piece in a different section.

Never replace what a section already holds. A piece you give a section that
already has text is added after it; prefer sections that are empty. Leave out
anything that fits no section: it stays where it is.

Reply with one JSON object and nothing else:

{"suggestions": [{"section": "<a section heading from the template, exactly>",
                  "from": <the number of the unplaced block it comes from>,
                  "text": "<the piece, copied exactly>",
                  "why": "<a few words on why it belongs there>"}]}
"""


class SortError(ValueError):
    pass


# --------------------------------------------------------------------------- #
# The request
# --------------------------------------------------------------------------- #


def request_from(body: dict) -> dict:
    """The page's edited form, as what the job needs: the form, title, the
    template's sections with their notes and current text, and the unplaced
    blocks. Refuses when there is nothing to sort."""
    form = body.get("form")
    if form not in brief_parse.FORMS:
        raise SortError("form must be novella or audio")
    fields = body.get("fields") or {}
    if not isinstance(fields, dict):
        raise SortError("fields must be an object of section -> text")
    from .brief_file import GUIDES
    sections = [{"heading": h, "guide": GUIDES[form][h],
                 "text": str(fields.get(h) or "").replace("\r\n", "\n").strip()}
                for h in brief_parse.TEMPLATES[form] if h != AUTHOR_NOTES]
    unplaced = [{"heading": str(u.get("heading") or "").strip(),
                 "text": str(u.get("text") or "").replace("\r\n", "\n").strip()}
                for u in (body.get("unplaced") or []) if isinstance(u, dict)]
    unplaced = [u for u in unplaced if u["text"]]
    if not unplaced:
        raise SortError("Nothing to sort: there is no unplaced text.")
    if all(s["text"] for s in sections):
        raise SortError("Nothing to sort into: every section is filled.")
    title = str(body.get("title") or "").strip()
    return {"form": form, "title": title,
            "slug": str(body.get("slug") or "").strip() or slugify(title or "brief"),
            "genre": str(body.get("genre") or "").strip(),
            "series": str(body.get("series") or "").strip(),
            "sections": sections, "unplaced": unplaced}


def prompt(req: dict) -> str:
    what = "a novella" if req["form"] == "novella" else "a narrated audio story"
    out = [f"The brief is for {what}" + (f", titled {req['title']}." if req["title"] else "."),
           "", "TEMPLATE SECTIONS (heading, what goes there, and what it holds now):"]
    for s in req["sections"]:
        out += ["", f"## {s['heading']}", f"Guidance: {s['guide']}",
                "Holds now: " + (s["text"] if s["text"] else "(empty)")]
    out += ["", "UNPLACED TEXT (each block numbered, with the heading it had):"]
    for i, u in enumerate(req["unplaced"]):
        out += ["", f"[{i}] " + (f"## {u['heading']}" if u["heading"] else "(no heading)"),
                u["text"]]
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- #
# Checking the reply
# --------------------------------------------------------------------------- #


def _norm(s: str) -> str:
    """For finding a piece in the brief: whitespace and Markdown list or
    emphasis marks don't count, letters and punctuation do."""
    s = re.sub(r"(?m)^\s*(?:[-*+]|\d+[.)])\s+", "", s or "")
    s = s.replace("**", "").replace("__", "")
    return re.sub(r"\s+", " ", s).strip().casefold()


def vet(req: dict, reply: Any) -> dict:
    """The reply, sorted into suggestions the page may offer and ones it
    rejects, each with the reason. A piece is offered only if it names a
    template section and its text is found in the unplaced block it names
    (or, failing that, any unplaced block)."""
    heads = {s["heading"]: s for s in req["sections"]}
    blocks = [_norm(u["text"]) for u in req["unplaced"]]
    items = reply.get("suggestions") if isinstance(reply, dict) else None
    if not isinstance(items, list):
        raise SortError("the reply has no suggestions list")
    ok, rejected = [], []
    for raw in items:
        if not isinstance(raw, dict):
            continue
        s = {"section": str(raw.get("section") or "").strip(),
             "text": str(raw.get("text") or "").strip(),
             "why": str(raw.get("why") or "").strip()}
        src = raw.get("from")
        s["from"] = src if isinstance(src, int) and 0 <= src < len(blocks) else None
        n = _norm(s["text"])
        if s["section"] not in heads:
            s["problem"] = f"no section called {s['section']!r} in the template"
        elif not n:
            s["problem"] = "empty"
        elif not (s["from"] is not None and n in blocks[s["from"]]):
            hit = next((i for i, b in enumerate(blocks) if n in b), None)
            if hit is None:
                s["problem"] = "not from the brief: this text isn't in the unplaced text"
            else:
                s["from"] = hit
        if "problem" in s:
            rejected.append(s)
            continue
        s["adds_to_filled"] = bool(heads[s["section"]]["text"])
        ok.append(s)
    return {"suggestions": ok, "rejected": rejected}


def accept(req: dict, fields: dict, unplaced: list[dict], suggestion: dict) -> dict:
    """One suggestion accepted into the form: its text added after what the
    section holds (never replacing it), and taken off the unplaced block it
    came from where it is there word for word. The suggestion is vetted again
    against the request, so a piece that isn't from the brief can't get in.
    Returns the form's new fields and unplaced list; free."""
    v = vet(req, {"suggestions": [suggestion]})
    if v["rejected"]:
        raise SortError(f"not accepted: {v['rejected'][0]['problem']}")
    s = v["suggestions"][0]
    fields = {k: str(t or "") for k, t in (fields or {}).items()}
    old = fields.get(s["section"], "").strip()
    fields[s["section"]] = (old + "\n\n" + s["text"]) if old else s["text"]
    blocks = [{"heading": str(u.get("heading") or ""), "text": str(u.get("text") or "")}
              for u in (unplaced or []) if isinstance(u, dict)]
    src = req["unplaced"][s["from"]]
    order = sorted(range(len(blocks)), key=lambda i: blocks[i]["heading"] != src["heading"])
    for i in order:
        if s["text"] in blocks[i]["text"]:
            left = blocks[i]["text"].replace(s["text"], "", 1)
            blocks[i]["text"] = re.sub(r"\n{3,}", "\n\n", left).strip()
            break
    blocks = [u for u in blocks if u["text"].strip()]
    return {"fields": fields, "unplaced": blocks, "section": s["section"]}


# --------------------------------------------------------------------------- #
# The paid call
# --------------------------------------------------------------------------- #


@dataclass
class BriefSpend:
    """Stands in for a bundle in `spend.record_llm`: a brief has no manifest,
    so token counts are kept here (and written into the suggestions file), and
    the ledger row is labelled with what the brief will become."""
    req: dict
    counts: dict[str, int] = field(default_factory=dict)

    def add_spend(self, key: str, n: int) -> None:
        self.counts[key] = self.counts.get(key, 0) + int(n)

    def ledger_story(self) -> dict[str, Any]:
        r = self.req
        return {"pipeline": PIPELINE, "slug": r["slug"], "title": r["title"],
                "series": r.get("series", ""), "genre": r.get("genre", ""), "flavor": "",
                "arc_slug": "", "volume": "", "episode": ""}


def sort(cfg: dict, req: dict, on_text=None) -> dict:
    """One model call, recorded, then vetted. Paid."""
    model = cfg["models"]["brief_sorter"]
    ceiling = (cfg.get("max_tokens") or {}).get("brief_sorter", 8000)
    reply, usage = llm.complete_json(model, SYSTEM, prompt(req), max_tokens=ceiling,
                                     on_text=on_text)
    sink = BriefSpend(req)
    spend.record_llm(sink, STAGE, model, usage, notes=f"{req['form']} brief")
    out = vet(req, reply)
    out.update({"model": model, "spend": sink.counts, "form": req["form"],
                "title": req["title"], "slug": req["slug"]})
    return out


def run_file(cfg: dict, request_path: str | Path, out_path: str | Path, on_text=None) -> dict:
    """The job: read the request the server wrote, sort it, write the result."""
    req = json.loads(Path(request_path).read_text())
    out = sort(cfg, req, on_text=on_text)
    p = Path(out_path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=2))
    tmp.replace(p)
    return out
