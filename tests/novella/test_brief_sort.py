"""The Briefs page's paid sort step (novella_pipeline/brief_sort.py and its
routes). The model is faked; nothing here is a paid call."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from novella_pipeline import brief_parse, brief_sort
from novella_pipeline import cli as ncli
from story_pipeline import config
from story_pipeline.review import server

PAGE = Path(server.__file__).with_name("briefs.html")

AUDIO = """# The Ferryman

## Genre

regency / slice_of_life

## Premise

A ferryman carries the same passenger across every evening for a week.

## Who's in it

- Tobias Reed, the ferryman, sixty, says little.
- The passenger, never named.

## Sounds

The river at night, and a bell on the far bank.
"""


def draft(client, text=AUDIO, **extra):
    d = client.post("/api/brief/parse", {"text": text, "form": "audio"}).json
    return {"form": d["form"], "title": d["title"], "intro": d["intro"],
            "fields": {f["heading"]: f["text"] for f in d["fields"]},
            "unplaced": d["unplaced"], **extra}


def request(form="audio", fields=None, unplaced=None, title="The Ferryman"):
    heads = brief_parse.TEMPLATES[form]
    fields = fields or {}
    return brief_sort.request_from({
        "form": form, "title": title, "fields": {h: fields.get(h, "") for h in heads},
        "unplaced": unplaced or [{"heading": "Who's in it",
                                  "text": "- Tobias Reed, the ferryman, sixty, says little."},
                                 {"heading": "Sounds", "text": "The river at night."}]})


REPLY = {"suggestions": [
    {"section": "Main Characters", "from": 0,
     "text": "Tobias Reed, the ferryman, sixty, says little.", "why": "a character"},
    {"section": "Setting", "from": 1, "text": "The river at night.", "why": "place"},
]}


# ------------------------------------------------------------------ request and prompt


def test_request_carries_sections_notes_and_unplaced():
    r = request(fields={"Premise": "A ferryman."})
    assert r["slug"] == "the-ferryman" and r["form"] == "audio"
    by = {s["heading"]: s for s in r["sections"]}
    assert by["Premise"]["text"] == "A ferryman." and by["Tone"]["text"] == ""
    assert by["Tone"]["guide"].startswith("The mood and register")
    p = brief_sort.prompt(r)
    assert "Holds now: A ferryman." in p and "Holds now: (empty)" in p
    assert "[1] ## Sounds\nThe river at night." in p
    assert "never write new ones" in brief_sort.SYSTEM and "Never replace" in brief_sort.SYSTEM


def test_nothing_to_sort_is_refused():
    with pytest.raises(brief_sort.SortError, match="no unplaced text"):
        request(unplaced=[{"heading": "x", "text": "  "}])
    full = {h: "x" for h in brief_parse.TEMPLATES["audio"]}
    with pytest.raises(brief_sort.SortError, match="every section is filled"):
        request(fields=full)


# ------------------------------------------------------------------ vetting the reply


def test_vet_offers_pieces_from_the_brief():
    v = brief_sort.vet(request(), REPLY)
    assert [s["section"] for s in v["suggestions"]] == ["Main Characters", "Setting"]
    assert v["rejected"] == []


def test_vet_rejects_text_not_from_the_brief():
    reply = {"suggestions": [
        {"section": "Tone", "from": 1, "text": "Hushed and melancholy.", "why": "invented"},
        {"section": "Setting", "from": 1, "text": "The river at night, in winter.", "why": "padded"},
    ]}
    v = brief_sort.vet(request(), reply)
    assert v["suggestions"] == []
    assert all("not from the brief" in r["problem"] for r in v["rejected"])


def test_vet_rejects_unknown_sections_and_bad_replies():
    v = brief_sort.vet(request(), {"suggestions": [
        {"section": "Music", "from": 1, "text": "The river at night."}, "junk"]})
    assert v["suggestions"] == [] and "no section called 'Music'" in v["rejected"][0]["problem"]
    with pytest.raises(brief_sort.SortError):
        brief_sort.vet(request(), {"sections": {}})


def test_vet_forgives_whitespace_and_list_marks_and_a_wrong_block_number():
    v = brief_sort.vet(request(), {"suggestions": [
        {"section": "Main Characters", "from": 1,
         "text": "Tobias Reed,  the ferryman,\nsixty, says little."}]})
    assert v["suggestions"][0]["from"] == 0 and not v["rejected"]


def test_vet_flags_additions_to_filled_sections():
    v = brief_sort.vet(request(fields={"Setting": "A river."}), REPLY)
    by = {s["section"]: s for s in v["suggestions"]}
    assert by["Setting"]["adds_to_filled"] and not by["Main Characters"]["adds_to_filled"]


# ------------------------------------------------------------------ accepting


def test_accept_adds_never_overwrites():
    req = request(fields={"Setting": "A river crossing."})
    form = {h: s["text"] for h, s in ((s["heading"], s) for s in req["sections"])}
    r = brief_sort.accept(req, form, req["unplaced"], REPLY["suggestions"][1])
    assert r["fields"]["Setting"] == "A river crossing.\n\nThe river at night."
    assert [u["heading"] for u in r["unplaced"]] == ["Who's in it"]   # block emptied, gone
    r = brief_sort.accept(req, form, req["unplaced"], REPLY["suggestions"][0])
    assert r["fields"]["Main Characters"] == "Tobias Reed, the ferryman, sixty, says little."
    assert r["fields"]["Setting"] == "A river crossing."               # untouched
    assert r["unplaced"][0]["text"] == "-"                              # the list mark stays


def test_accept_refuses_text_not_from_the_brief():
    req = request()
    with pytest.raises(brief_sort.SortError, match="not from the brief"):
        brief_sort.accept(req, {}, req["unplaced"],
                          {"section": "Tone", "from": 0, "text": "Gloomy."})


# ------------------------------------------------------------------ the paid call (faked)


def costs(repo_root):
    p = repo_root / "ledger" / "costs.csv"
    return list(csv.DictReader(p.open())) if p.exists() else []


def test_sort_records_spend_and_vets(repo_root, cfg, fake_llm):
    fake_llm.replies.append(json.dumps({"suggestions": REPLY["suggestions"] + [
        {"section": "Tone", "from": 1, "text": "Eerie.", "why": "made up"}]}))
    out = brief_sort.sort(cfg, request())
    assert fake_llm.calls[0]["model"] == cfg["models"]["brief_sorter"]
    assert len(out["suggestions"]) == 2 and out["rejected"][0]["text"] == "Eerie."
    assert out["spend"] == {"anthropic_input_tokens": 1000, "anthropic_output_tokens": 500}
    rows = costs(repo_root)
    assert {r["stage"] for r in rows} == {"brief_sort"} and len(rows) == 2
    assert {(r["pipeline"], r["story_slug"], r["story_title"], r["notes"]) for r in rows} == \
        {("brief", "the-ferryman", "The Ferryman", "audio brief")}
    assert all(float(r["cost_usd"]) > 0 for r in rows)


def test_novella_sort_is_a_brief_row(repo_root, cfg, fake_llm):
    fake_llm.replies.append(json.dumps({"suggestions": []}))
    brief_sort.sort(cfg, request(form="novella", title="Lanternfold",
                                 unplaced=[{"heading": "Cast", "text": "Odile, glassblower."}]))
    assert {(r["pipeline"], r["story_slug"], r["notes"]) for r in costs(repo_root)} == \
        {("brief", "lanternfold", "novella brief")}


def test_cli_job_writes_the_suggestions(repo_root, fake_llm, tmp_path, capsys):
    fake_llm.replies.append(json.dumps(REPLY))
    req = tmp_path / "request.json"
    req.write_text(json.dumps(request()))
    out = tmp_path / "suggestions.json"
    ncli.main(["sort-brief", str(req), "--out", str(out)])
    data = json.loads(out.read_text())
    assert len(data["suggestions"]) == 2 and data["slug"] == "the-ferryman"
    assert "2 suggestion(s), 0 rejected." in capsys.readouterr().out


# ------------------------------------------------------------------ routes


@pytest.fixture
def no_paid(fake_llm, started):
    yield
    assert fake_llm.calls == []


def test_sort_route_starts_a_job(client, repo_root, runs_dir, started, no_paid):
    r = client.post("/api/brief/sort", draft(client)).json
    assert r["slug"] == "the-ferryman"
    (call,) = started
    assert call["key"] == "brief-sort-the-ferryman" and call["stage"] == "sort"
    assert call["extra"]["pipeline"] == "brief"
    argv = call["argv"]
    assert argv[1:3] == ["-m", "novella_pipeline.cli"] and "sort-brief" in argv
    req = json.loads(Path(argv[argv.index("sort-brief") + 1]).read_text())
    assert [u["heading"] for u in req["unplaced"]] == ["Who's in it", "Sounds"]
    assert argv[-1].endswith("brief-sort-the-ferryman/suggestions.json")


def test_sort_route_refuses_when_nothing_to_sort(client, started, no_paid):
    d = draft(client, text="# T\n\n## Premise\n\nx\n")
    r = client.post("/api/brief/sort", d)
    assert r.status == 400 and "Nothing to sort" in r.json["error"] and started == []


def test_result_then_accept_and_reject(client, runs_dir, started, no_paid):
    d = draft(client)
    client.post("/api/brief/sort", d)
    assert client.get("/api/brief/sort/the-ferryman/result").status == 404
    # the job's output, as the CLI writes it
    req = json.loads((runs_dir / "brief-sort-the-ferryman" / "request.json").read_text())
    reply = {"suggestions": [
        {"section": "Main Characters", "from": 0, "text": "Tobias Reed, the ferryman, sixty, says little."},
        {"section": "Setting", "from": 1, "text": "The river at night, and a bell on the far bank."},
        {"section": "Tone", "from": 1, "text": "Lonely and still."}]}
    (runs_dir / "brief-sort-the-ferryman" / "suggestions.json").write_text(
        json.dumps(brief_sort.vet(req, reply)))
    res = client.get("/api/brief/sort/the-ferryman/result").json
    assert [s["section"] for s in res["suggestions"]] == ["Main Characters", "Setting"]
    assert res["rejected"][0]["section"] == "Tone"
    # Showing the suggestions changed nothing; accept one, reject (skip) the other.
    a = client.post("/api/brief/sort/the-ferryman/accept",
                    {"fields": d["fields"], "unplaced": d["unplaced"],
                     "suggestion": res["suggestions"][1]}).json
    assert a["fields"]["Setting"] == "The river at night, and a bell on the far bank."
    assert a["fields"]["Main Characters"] == "" and a["fields"]["Premise"] == d["fields"]["Premise"]
    assert [u["heading"] for u in a["unplaced"]] == ["Who's in it"]
    bad = client.post("/api/brief/sort/the-ferryman/accept",
                      {"fields": a["fields"], "unplaced": a["unplaced"],
                       "suggestion": res["rejected"][0]})
    assert bad.status == 400 and "not from the brief" in bad.json["error"]


@pytest.mark.parametrize("path", ["/api/brief/sort/..%2Fx/result", "/api/brief/sort/Bad/job"])
def test_sort_routes_refuse_bad_names(client, path, no_paid):
    assert client.get(path).status == 400


def test_page_arms_the_sort_and_marks_it_paid():
    t = PAGE.read_text()
    assert "/api/brief/sort" in t and "Sort it with the model" in t
    i = t.index("function showSortGo")
    body = t[i:t.index("async function startSort")]
    assert 'armed(ev.currentTarget, "Confirm — paid call", startSort)' in body and "Paid" in body
    assert "emptySections()" in body and "P.unplaced.some" in body
    assert "/accept`" in t
