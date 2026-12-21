"""The Briefs page and its API (story_pipeline/review/brief_api.py) through the
real review server. Briefs are written for the test; no model is called."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from novella_pipeline.bundle import Bundle
from story_pipeline import brief as audio_brief
from story_pipeline import cli as story_cli
from story_pipeline import genres
from story_pipeline.review import brief_api, server

PAGE = Path(server.__file__).with_name("briefs.html")

# One book's section, pasted whole: its own ## heading wraps ### sections.
NOVELLA = """## Lanternfold (in development)

A standalone cozy fantasy novel, about 50,000 to 60,000 words in 15 to 20 chapters.

### Premise

A glassblower restores a town's broken lanterns over one autumn.

### The world's magic

Lanterns hold the light of whoever last carried them.

### Cast

| Character | Role |
| --- | --- |
| Odile | Glassblower |
| Bram Tolley | Lamplighter |

### Ending

The last lantern is lit by the whole town.

### The lantern list

- the chapel lantern
"""

NOTES_FILE = "# Ideas\n\nIntro.\n\n" + NOVELLA + "\n## Possible ideas\n\n### Other\n\nA 30-minute episode.\n"

AUDIO = """# The Ferryman

A 30-minute narrated story.

## Genre

regency / slice_of_life

## Premise

A ferryman carries the same passenger across every evening for a week.

## Tone

Quiet, a little eerie.

## Music cues

Strings at the end.
"""

PLAIN = "# Something\n\n## Premise\n\nTwo people meet at a bus stop.\n"


@pytest.fixture
def no_paid(fake_llm, started):
    """Nothing here may call a model or start a job: fake_llm has no replies
    (a call would fail) and `started` records any job."""
    yield
    assert fake_llm.calls == [] and started == []


def nothing_written(repo_root):
    assert not list((repo_root / "novellas").glob("*/*/manifest.json")) \
        if (repo_root / "novellas").exists() else True
    assert not (repo_root / "audio-briefs").exists()


def fields_of(parsed: dict) -> dict:
    return {f["heading"]: f["text"] for f in parsed["fields"]}


def edit(parsed: dict, **settings) -> dict:
    return {"form": parsed["form"], "title": parsed["title"], "intro": parsed["intro"],
            "fields": fields_of(parsed), "unplaced": parsed["unplaced"], **settings}


def flag_error(capsys, *argv) -> str:
    """The last line argparse prints for `story_pipeline <argv>`."""
    with pytest.raises(SystemExit):
        story_cli.main(list(argv))
    return capsys.readouterr().err.strip().splitlines()[-1]


# ------------------------------------------------------------------ page


def test_registered_and_served(client):
    assert brief_api in server.PLUGINS and server.RELEASERS["brief"] is brief_api.release
    r = client.get("/briefs")
    assert r.status == 200 and "text/html" in r.header("Content-Type")
    t = r.text
    for s in ('href="/common.css"', 'src="/common.js"', 'MW.nav($("pages"), "Briefs")',
              'name="viewport"', 'rel="manifest"', "armed(", "Confirm — paid call"):
        assert s in t
    assert client.get("/briefs.html").status == 200


def test_tab_listed():
    js = (Path(server.__file__).with_name("common.js")).read_text()
    assert '["Briefs", "/briefs"]' in js


def test_every_api_url_on_the_page_is_a_route(client, no_paid):
    urls = set(re.findall(r"`(/api/brief[^`]*)`", PAGE.read_text()))
    assert len(urls) >= 7
    for url in urls:
        real = url.replace("${saved}", "nope").replace("${sortSlug}", "nope")
        post = any(real.endswith(x) for x in ("/parse", "/check", "/save", "/import", "/run",
                                              "/cancel", "/sort", "/accept"))
        r = client.post(real, {}) if post else client.get(real)
        assert not (r.status == 404 and r.json == {"error": "not found"}), url
        assert r.status != 500, (url, r.text)


def test_options(client, bible):
    d = client.get("/api/brief").json
    assert bible in d["bibles"] and "regency" in d["genres"]
    assert [x["value"] for x in d["novella_lengths"]] == ["novella", "short-novel"]
    assert d["audio_lengths"] == [15, 30] and d["saved"] == []
    assert d["audio_briefs_dir"] == "audio-briefs" and "briefs_dir" not in d


# ------------------------------------------------------------------ parse


def test_parse_pasted_section_guesses_novella(client, repo_root, no_paid):
    d = client.post("/api/brief/parse", {"text": NOVELLA}).json
    assert d["form"] == "novella" and d["guessed"] and d["title"] == "Lanternfold"
    assert d["verdict"].startswith("Guessed novella: '50,000 to 60,000 words', "
                                   "'15 to 20 chapters'")
    assert d["settings"]["length"] == "short-novel" and d["settings"]["genre"] == "fantasy"
    f = {x["heading"]: x for x in d["fields"]}
    for h in ("Premise", "Main Characters", "World Rules", "Intended Ending"):
        assert f[h]["text"], h
    assert f["Main Characters"]["found_as"] == "Cast"
    assert f["World Rules"]["found_as"] == "The world's magic"
    assert all(f[h]["guide"] for h in f)
    empty = {h for h, x in f.items() if not x["text"]}
    assert empty == {"Promise to the Reader", "Central Conflict and Stakes", "Setting", "Tone",
                     "Point of View and Tense", "Open Questions This Book May Settle",
                            "Chapter Ideas", "Story Items", "Author's Notes"}
    assert d["unplaced"] == [{"heading": "The lantern list", "text": "- the chapel lantern"}]
    c = d["check"]
    assert c["form"] == "novella" and c["blocked"]
    assert any("## Setting is empty" in x["message"] for x in c["writer"])
    assert any(x["message"] == "no bible named" for x in c["writer"])
    assert "## World Rules\n\nLanterns hold" in c["markdown"]
    nothing_written(repo_root)


def test_parse_one_section_of_a_notes_file(client, no_paid):
    d = client.post("/api/brief/parse", {"text": NOTES_FILE, "section": "Lanternfold"}).json
    assert d["form"] == "novella" and d["title"] == "Lanternfold"
    assert "episode" not in str(d["clues"])          # the other idea is not read
    r = client.post("/api/brief/parse", {"text": NOTES_FILE, "section": "Nope"})
    assert r.status == 400 and "no heading starting 'Nope'" in r.json["error"]


def test_parse_audio(client, no_paid):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    assert d["form"] == "audio" and "settings" not in d
    f = fields_of(d)
    assert list(f) == [h for h, _ in audio_brief.BRIEF_SECTIONS]
    assert f["Genre"] == "regency / slice_of_life" and f["Length"] == "30"
    assert d["unplaced"] == [{"heading": "Music cues", "text": "Strings at the end."}]
    c = d["check"]
    assert c["form"] == "audio" and not c["blocked"]
    assert {x["where"] for x in c["findings"]} >= {"Main Characters", "Setting"}


def test_couldnt_tell_then_pick(client, no_paid):
    d = client.post("/api/brief/parse", {"text": PLAIN}).json
    assert d["form"] is None and d["fields"] == [] and "check" not in d
    assert d["verdict"].startswith("Couldn't tell novella from audio story")
    d = client.post("/api/brief/parse", {"text": PLAIN, "form": "audio"}).json
    assert d["form"] == "audio" and not d["guessed"] and d["verdict"] == "audio, as named"
    assert fields_of(d)["Premise"] == "Two people meet at a bus stop."


def test_switch_resorts_into_the_other_template(client, no_paid):
    novella = client.post("/api/brief/parse", {"text": NOVELLA}).json
    audio = client.post("/api/brief/parse", {"text": NOVELLA, "form": "audio"}).json
    assert audio["form"] == "audio" and not audio["guessed"]
    assert list(fields_of(audio)) == [h for h, _ in audio_brief.BRIEF_SECTIONS]
    assert fields_of(audio)["Main Characters"] == fields_of(novella)["Main Characters"]
    # World Rules has no place in the audio template, so it comes back unplaced
    assert {"heading": "The world's magic",
            "text": "Lanterns hold the light of whoever last carried them."} in audio["unplaced"]
    back = client.post("/api/brief/parse", {"text": NOVELLA, "form": "novella"}).json
    assert fields_of(back) == fields_of(novella)


def test_parse_refuses_empty_and_bad_form(client, no_paid):
    assert client.post("/api/brief/parse", {"text": "  "}).status == 400
    r = client.post("/api/brief/parse", {"text": PLAIN, "form": "poem"})
    assert r.status == 400 and "novella, audio" in r.json["error"]


# ------------------------------------------------------------------ check


def test_check_novella_follows_edits(client, bible, no_paid):
    d = client.post("/api/brief/parse", {"text": NOVELLA}).json
    body = edit(d, bible=bible, length="short-novel")
    before = client.post("/api/brief/check", body).json
    assert any("## Setting is empty" in x["message"] for x in before["writer"])
    body["fields"]["Setting"] = "A hill town in autumn."
    after = client.post("/api/brief/check", body).json
    assert not any("## Setting is empty" in x["message"] for x in after["writer"])
    assert not any(x["message"] == "no bible named" for x in after["writer"])
    assert "## Setting\n\nA hill town in autumn." in after["markdown"]
    assert "## The lantern list" in after["markdown"]
    bad = client.post("/api/brief/check", {**body, "length": "epic"})
    assert bad.status == 400 and "no book length" in bad.json["error"]


@pytest.mark.parametrize("field,value,argv", [
    ("Genre", "nonsense", ("new", "--genre", "nonsense")),
    ("Length", "45", ("new", "--length", "45")),
    ("Length", "half an hour", ("new", "--length", "half an hour")),
])
def test_check_audio_bad_setting_gets_the_flags_error(client, capsys, no_paid, field, value, argv):
    want = flag_error(capsys, *argv)
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    body = edit(d)
    body["fields"][field] = value
    c = client.post("/api/brief/check", body).json
    errs = [x["message"] for x in c["findings"] if x["error"]]
    assert errs == [want.removeprefix("story_pipeline new: error: ")] and c["blocked"]


def test_check_audio_empty_genre_needs_a_bible(client, bible, no_paid):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    body = edit(d)
    body["fields"]["Genre"] = ""
    c = client.post("/api/brief/check", body).json
    assert "need a --genre, or a --bible that declares one" in \
        [x["message"] for x in c["findings"] if x["error"]]
    body["fields"]["Series Bible"] = bible
    assert not client.post("/api/brief/check", body).json["blocked"]
    body["fields"]["Series Bible"] = "nope"
    c = client.post("/api/brief/check", body).json
    assert any(x["where"] == "Series Bible" and x["error"] for x in c["findings"])


def test_check_audio_unknown_subgenre(client, no_paid):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    body = edit(d)
    body["fields"]["Genre"] = "regency / space_opera"
    c = client.post("/api/brief/check", body).json
    with pytest.raises(ValueError) as e:
        genres.load("regency").validate_subgenre("space_opera")
    assert [x["message"] for x in c["findings"] if x["error"]] == [str(e.value)]


# ------------------------------------------------------------------ save


def test_save_novella_creates_the_book(client, cfg, bible, repo_root, no_paid):
    d = client.post("/api/brief/parse", {"text": NOVELLA}).json
    body = edit(d, bible=bible, length="short-novel", series="")
    body["fields"]["Tone"] = "Warm and unhurried."
    r = client.post("/api/brief/save", body).json
    assert r["form"] == "novella" and r["slug"] == "lanternfold"
    assert r["url"] == "/novellas#/n/lanternfold"
    b = Bundle.open(repo_root / "novellas" / "glass-roads" / "lanternfold")
    assert b.pinned("length") == "short-novel" and b.pinned("bible") == bible
    assert b.pinned("series") == "Glass Roads" and b.pinned("genre") == "fantasy"
    md = b.brief_path.read_text()
    assert md == client.post("/api/brief/check", body).json["markdown"]
    assert "## Tone\n\nWarm and unhurried." in md and "## The lantern list" in md
    again = client.post("/api/brief/save", body)
    assert again.status == 400 and "already exists" in again.json["error"]
    # and it is on the Novellas board
    assert client.get("/api/novella").json["series"][0]["novellas"][0]["slug"] == "lanternfold"


def test_save_novella_needs_a_series(client, no_paid):
    d = client.post("/api/brief/parse", {"text": NOVELLA}).json
    r = client.post("/api/brief/save", edit(d, bible="", length="novella"))
    assert r.status == 400 and "series" in r.json["error"]


def test_save_audio_writes_a_brief_new_reads(client, repo_root, monkeypatch, capsys, no_paid):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    body = edit(d)
    body["fields"]["Setting"] = "A river crossing in November."
    r = client.post("/api/brief/save", body).json
    assert r["form"] == "audio" and r["name"] == "the-ferryman"
    path = repo_root / "audio-briefs" / "the-ferryman.md"
    assert r["path"] == "audio-briefs/the-ferryman.md"
    assert r["command"] == "python3 -m story_pipeline.cli new --brief audio-briefs/the-ferryman.md"
    flags, notes = audio_brief.read(path)
    assert flags == ["--genre", "regency", "--subgenre", "slice_of_life", "--length", "30"]
    assert "A river crossing in November." in notes and "### Music cues" in notes
    # story_pipeline new --brief accepts it (ideator faked)
    seen = {}
    monkeypatch.setattr(story_cli.text, "ideate", lambda cfg, sd, g, s, n, b, length_min=None: (
        seen.update(genre=g, length=length_min, notes=n), (_ for _ in ()).throw(RuntimeError("stop")))[1])
    with pytest.raises(RuntimeError):
        story_cli.main(["new", "--brief", str(path)])
    assert seen["genre"] == "regency" and seen["length"] == 30 and "ferryman" in seen["notes"]
    assert client.get("/api/brief").json["saved"] == ["the-ferryman"]


def test_save_audio_will_not_overwrite_unasked(client, repo_root, no_paid):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    body = edit(d, name="ferry")
    assert client.post("/api/brief/save", body).status == 200
    body["fields"]["Tone"] = "Changed."
    r = client.post("/api/brief/save", body)
    assert r.status == 400 and "already exists" in r.json["error"]
    assert "Changed." not in (repo_root / "audio-briefs" / "ferry.md").read_text()
    assert client.post("/api/brief/save", {**body, "overwrite": True}).status == 200
    assert "Changed." in (repo_root / "audio-briefs" / "ferry.md").read_text()


@pytest.mark.parametrize("name", ["../ferry", "Ferry", "a/b", ".hidden", "x" * 90])
def test_save_audio_refuses_bad_names(client, repo_root, no_paid, name):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    r = client.post("/api/brief/save", edit(d, name=name))
    assert r.status == 400 and "not a brief name" in r.json["error"]
    assert not list(repo_root.rglob("ferry.md"))


def test_save_needs_a_form(client, no_paid):
    r = client.post("/api/brief/save", {"form": "", "fields": {}})
    assert r.status == 400 and "form must be" in r.json["error"]


# ------------------------------------------------------------------ the paid ideator


def test_run_ideator_starts_a_job(client, repo_root, fake_llm, started):
    d = client.post("/api/brief/parse", {"text": AUDIO}).json
    client.post("/api/brief/save", edit(d, name="ferry"))
    assert started == []                                # saving started nothing
    r = client.post("/api/brief/saved/ferry/run", {})
    assert r.status == 200 and r.json["ok"]
    [j] = started
    assert j["key"] == "brief-ferry" and j["stage"] == "ideate"
    assert j["argv"][1:3] == ["-m", "story_pipeline.cli"]
    assert j["argv"][-3:] == ["new", "--brief", "audio-briefs/ferry.md"]
    assert j["extra"]["pipeline"] == "brief"
    assert fake_llm.calls == []                         # the job, not the server, pays


def test_run_ideator_refused_free(client, repo_root, no_paid):
    (repo_root / "audio-briefs").mkdir()
    (repo_root / "audio-briefs" / "bad.md").write_text("# Bad\n\n## Genre\n\nnonsense\n")
    r = client.post("/api/brief/saved/bad/run", {})
    assert r.status == 400 and "Fix the brief first: Genre: argument --genre" in r.json["error"]
    assert client.post("/api/brief/saved/missing/run", {}).status == 404
    assert client.post("/api/brief/saved/..%2Fx/run", {}).status == 400


def test_job_log_cancel_routes(client, runs_dir, no_paid):
    assert client.get("/api/brief/saved/ferry/job").json["state"] == "none"
    assert client.get("/api/brief/saved/ferry/log?from=0").status == 200
    r = client.post("/api/brief/saved/ferry/cancel", {})
    assert r.status == 400 and "nothing is running for brief-ferry" in r.json["error"]
    assert client.get("/api/brief/saved/..%2Fx/job").status == 400


def test_intro_typed_on_the_page_reaches_new_briefs_notes(client, repo_root, monkeypatch, no_paid):
    """What Scott types under the title is saved above the sections, and
    `story_pipeline new --brief` hands it to the ideator."""
    text = ("# Lantern\n\nA lamplighter's last winter, told in one night.\n\n"
            "## Genre\n\nfantasy\n\n## Length\n\n30\n\n## Premise\n\nA lamplighter.\n")
    d = client.post("/api/brief/parse", {"text": text, "form": "audio"}).json
    assert d["intro"] == "A lamplighter's last winter, told in one night."
    body = edit(d, name="lantern")
    body["intro"] += "\nNo dragons."                       # edited on the page
    assert client.post("/api/brief/save", body).status == 200
    path = repo_root / "audio-briefs" / "lantern.md"
    seen = {}
    monkeypatch.setattr(story_cli.text, "ideate", lambda cfg, sd, g, s, n, b, length_min=None: (
        seen.update(notes=n), (_ for _ in ()).throw(RuntimeError("stop")))[1])
    with pytest.raises(RuntimeError):
        story_cli.main(["new", "--brief", str(path)])
    assert seen["notes"].startswith("A lamplighter's last winter, told in one night.\nNo dragons.")
    assert "### Premise\n\nA lamplighter." in seen["notes"]


# ------------------------------------------------------------------ committed briefs (briefs/)

COMMITTED_NOVELLA = """---
form: novella
length: short-novel
bible: {bible}
created: 2026-12-10
source: voice chat
---
# Lanternfold: Story Brief

## Premise

A glassblower restores a town's broken lanterns over one autumn.

## Genre

## Setting

A hill town of kilns.

## The lantern list

- the chapel lantern
"""

# A paste-and-guess would call this a novella ("novel"); the header says audio.
COMMITTED_AUDIO = """---
form: audio
created: 2026-12-12
---
# The Ferryman: Story Brief

Told like a novel, but short.

## Genre

regency / slice_of_life

## Length

30

## Premise

A ferryman carries the same passenger across every evening for a week.
"""


@pytest.fixture
def committed(repo_root, bible):
    d = repo_root / "briefs"
    d.mkdir()
    (d / "README.md").write_text("# Committed briefs\n\n## The format\n")
    (d / "lanternfold.md").write_text(COMMITTED_NOVELLA.format(bible=bible))
    (d / "the-ferryman.md").write_text(COMMITTED_AUDIO)
    (d / "no-header.md").write_text("# Loose\n\n## Premise\n\nx\n")
    before = {p.name: p.read_bytes() for p in d.iterdir()}
    yield d
    assert {p.name: p.read_bytes() for p in d.iterdir()} == before, "briefs/ was changed"


def test_committed_lists_briefs_without_readme(client, committed, no_paid):
    r = client.get("/api/brief/committed").json
    assert r["dir"] == "briefs"
    by = {b["slug"]: b for b in r["briefs"]}
    assert set(by) == {"lanternfold", "the-ferryman", "no-header"}
    n, a = by["lanternfold"], by["the-ferryman"]
    assert (n["title"], n["form"], n["length"], n["created"]) == \
        ("Lanternfold", "novella", "short-novel", "2026-12-10")
    assert (a["title"], a["form"], a["length"], a["created"]) == \
        ("The Ferryman", "audio", "", "2026-12-12")
    assert not n["imported"] and not a["imported"] and not n["problems"]
    assert "no header" in by["no-header"]["problems"][0]
    assert [b["slug"] for b in r["briefs"]][:2] == ["the-ferryman", "lanternfold"]  # newest first


def test_committed_does_not_list_audio_briefs(client, committed, repo_root, no_paid):
    (repo_root / "audio-briefs").mkdir()
    (repo_root / "audio-briefs" / "lamp.md").write_text(audio_brief.brief_md("Lamp"))
    slugs = [b["slug"] for b in client.get("/api/brief/committed").json["briefs"]]
    assert "lamp" not in slugs


def test_committed_empty_when_no_folder(client, no_paid):
    assert client.get("/api/brief/committed").json["briefs"] == []


def test_import_novella_uses_the_header(client, committed, bible, no_paid):
    d = client.post("/api/brief/import", {"slug": "lanternfold"}).json
    assert d["form"] == "novella" and d["guessed"] is False
    assert d["settings"]["length"] == "short-novel" and d["settings"]["bible"] == bible
    assert d["settings"]["series"] == "Glass Roads"
    assert d["imported_from"] == {"slug": "lanternfold", "path": "briefs/lanternfold.md",
                                  "created": "2026-12-10", "imported": False}
    f = fields_of(d)
    assert f["Setting"] == "A hill town of kilns." and f["Genre"] == "" and f["Tone"] == ""
    assert [u["heading"] for u in d["unplaced"]] == ["The lantern list"]
    assert d["check"]["form"] == "novella" and d["check"]["errors"]  # empty sections found
    assert "brief: ## Genre is empty" in " ".join(
        f"{x['where']}: {x['message']}" for x in d["check"]["writer"])


def test_import_audio_is_not_guessed(client, committed, no_paid):
    d = client.post("/api/brief/import", {"slug": "the-ferryman"}).json
    assert d["form"] == "audio" and d["guessed"] is False
    assert d["intro"] == "Told like a novel, but short."
    assert fields_of(d)["Length"] == "30" and "settings" not in d
    assert {x["where"] for x in d["check"]["findings"] if x["message"].startswith("empty")} \
        >= {"Setting", "Tone", "Main Characters"}


def test_import_then_save_marks_it_imported(client, committed, repo_root, no_paid):
    d = client.post("/api/brief/import", {"slug": "the-ferryman"}).json
    r = client.post("/api/brief/save", edit(d, name="the-ferryman")).json
    assert r["path"] == "audio-briefs/the-ferryman.md"
    n = client.post("/api/brief/import", {"slug": "lanternfold"}).json
    body = edit(n, **n["settings"], slug=n["imported_from"]["slug"])
    assert client.post("/api/brief/save", body).json["slug"] == "lanternfold"
    by = {b["slug"]: b for b in client.get("/api/brief/committed").json["briefs"]}
    assert by["the-ferryman"]["imported"] and by["lanternfold"]["imported"]
    assert client.post("/api/brief/import", {"slug": "lanternfold"}).json["imported_from"]["imported"]


@pytest.mark.parametrize("slug,status", [("no-header", 400), ("missing", 404), ("../x", 400),
                                         ("README", 400), ("", 400)])
def test_import_refuses(client, committed, no_paid, slug, status):
    r = client.post("/api/brief/import", {"slug": slug})
    assert r.status == status, r.json


def test_pasting_a_committed_brief_uses_its_header(client, no_paid):
    d = client.post("/api/brief/parse", {"text": COMMITTED_AUDIO}).json
    assert d["form"] == "audio" and d["guessed"] is False and "form:" not in d["intro"]


def test_page_lists_and_imports(no_paid):
    t = PAGE.read_text()
    assert "/api/brief/committed" in t and "/api/brief/import" in t and "Import again" in t
