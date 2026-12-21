"""The audio-story brief: template, `brief new`, and `new --brief`. The
ideator is always faked; nothing here makes a paid call."""
from __future__ import annotations

import pytest

from story_pipeline import brief, cli
from story_pipeline.agents import text

FILLED = """# The Lamplighter: Story Brief

## Genre

regency / slice_of_life

## Length

15 minutes

## Series Bible

<!-- The bible's name, or leave empty for a standalone story. -->

## Premise

A lamplighter keeps a market town's lamps through one winter.

## Main Characters

- **Ada Finch** (protagonist, age 31) — wants the lamps kept; brisk and dry

## Setting

<!-- Where and when. -->

## Tone

Warm and wry.

## Weather

Snow, all of it.
"""


def write(repo_root, body, name="brief.md"):
    p = repo_root / name
    p.write_text(body)
    return p


def run(*argv):
    return cli.main(list(argv))


def exit_code(*argv):
    with pytest.raises(SystemExit) as e:
        cli.main(list(argv))
    return e.value.code


@pytest.fixture
def ideate(monkeypatch, mini):
    """`text.ideate` replaced: records what it was asked for, returns `mini`."""
    seen = {}

    def fake(cfg, stories_dir, genre, subgenre, notes, bible, length_min=None):
        seen.update(genre=genre, subgenre=subgenre, notes=notes, bible=bible,
                    length=length_min)
        return mini

    monkeypatch.setattr(cli.text, "ideate", fake)
    return seen


# ------------------------------------------------------------------ template


def test_template_sections_and_guidance():
    headings = [h for h, _ in brief.BRIEF_SECTIONS]
    assert headings == ["Genre", "Length", "Series Bible", "Premise", "Promise to the Reader",
                        "Main Characters", "Setting", "Tone", "Intended Ending",
                        "Author's Notes"]
    assert all(g.strip() for _, g in brief.BRIEF_SECTIONS)
    md = brief.brief_md()
    for h, g in brief.BRIEF_SECTIONS:
        assert f"## {h}\n\n<!-- {g} -->" in md


def test_shared_headings_match_the_novella_template():
    from novella_pipeline.bundle import BRIEF_SECTIONS as NOVELLA
    novella = {h for h, _ in NOVELLA}
    shared = {h for h, _ in brief.NOTE_SECTIONS}
    assert shared <= novella
    assert "Genre" in novella                     # same heading, same "genre / subgenre" line


def test_blank_brief_reads_as_nothing():
    secs = brief.sections(brief.brief_md())
    assert brief.settings(secs) == [] and brief.notes(secs) is None


def test_template_lengths_are_the_dial():
    # the guidance names the lengths LENGTHS offers, so it cannot drift silently
    guide = dict(brief.BRIEF_SECTIONS)["Length"]
    assert all(str(m) in guide for m in text.LENGTHS)


# ------------------------------------------------------------------ brief new


def test_brief_new_writes_a_blank(repo_root, capsys):
    run("brief", "new", "briefs/lamp.md", "--title", "Lamp")
    p = repo_root / "briefs" / "lamp.md"
    assert p.read_text() == brief.brief_md("Lamp")
    assert "new --brief briefs/lamp.md" in capsys.readouterr().out


def test_brief_new_will_not_overwrite(repo_root, capsys):
    p = write(repo_root, "mine")
    assert exit_code("brief", "new", str(p)) == f"{p} already exists; not overwriting it"
    assert p.read_text() == "mine"


def test_brief_new_is_free(repo_root, monkeypatch):
    monkeypatch.setattr(cli.text, "ideate", lambda *a, **k: pytest.fail("paid call"))
    run("brief", "new", "x.md")


# ------------------------------------------------------------------ parsing


def test_settings_and_notes():
    secs = brief.sections(FILLED)
    assert brief.settings(secs) == ["--genre", "regency", "--subgenre", "slice_of_life",
                                    "--length", "15"]
    notes = brief.notes(secs)
    assert notes.startswith("### Premise\n\nA lamplighter")
    assert "### Main Characters\n\n- **Ada Finch**" in notes and "### Tone\n\nWarm and wry." in notes
    assert "### Weather\n\nSnow" in notes                 # a section of its own is kept
    assert "Setting" not in notes and "Series Bible" not in notes     # empty ones are not
    assert "regency" not in notes and "15" not in notes               # settings are not notes


@pytest.mark.parametrize("written,flag", [("30", "30"), ("30 min", "30"), ("30 minutes.", "30"),
                                          ("half an hour", "half an hour")])
def test_length_forms(written, flag):
    assert brief.settings({"Length": written}) == ["--length", flag]


def test_bible_setting():
    assert brief.settings({"Series Bible": "amberlight\n\nsomething else"}) == ["--bible", "amberlight"]


# ------------------------------------------------------------------ new --brief


def test_new_brief_runs_the_ideator_with_its_settings_and_notes(repo_root, ideate, capsys):
    p = write(repo_root, FILLED)
    run("new", "--brief", str(p))
    assert (ideate["genre"], ideate["subgenre"], ideate["length"], ideate["bible"]) == \
        ("regency", "slice_of_life", 15, None)
    assert ideate["notes"] == brief.notes(brief.sections(FILLED))
    assert "Mini" in capsys.readouterr().out


def test_new_brief_notes_reach_the_ideator_prompt(repo_root, monkeypatch, cfg):
    """Through the real build_outline, with the model call faked."""
    seen = {}

    def fake_json(model, system, ask, max_tokens=None):
        seen["system"] = system
        raise RuntimeError("stop before the bundle")

    monkeypatch.setattr(text.llm, "complete_json", fake_json)
    p = write(repo_root, FILLED)
    with pytest.raises(RuntimeError, match="stop before"):
        run("new", "--brief", str(p))
    assert "## Notes from the person commissioning this" in seen["system"]
    assert "A lamplighter keeps a market town's lamps" in seen["system"]


def test_command_line_flag_wins(repo_root, ideate):
    p = write(repo_root, FILLED)
    run("new", "--brief", str(p), "--length", "30", "--subgenre", "comedy")
    assert ideate["length"] == 30 and ideate["subgenre"] == "comedy" and ideate["genre"] == "regency"


def test_all_takes_a_brief_too(repo_root, monkeypatch, mini):
    seen = {}
    monkeypatch.setattr(cli.text, "ideate", lambda cfg, sd, g, s, n, b, length_min=None: (
        seen.update(genre=g, notes=n), (_ for _ in ()).throw(RuntimeError("stop")))[1])
    p = write(repo_root, FILLED)
    with pytest.raises(RuntimeError):
        run("all", "--brief", str(p))
    assert seen["genre"] == "regency" and "lamplighter" in seen["notes"]


@pytest.mark.parametrize("extra", [["--notes", "x"], ["--notes-file", "n.md"]])
def test_brief_refused_with_notes(repo_root, ideate, capsys, extra):
    p = write(repo_root, FILLED)
    assert exit_code("new", "--brief", str(p), *extra) == 2
    assert "--brief replaces --notes and --notes-file" in capsys.readouterr().err
    assert ideate == {}


@pytest.mark.parametrize("section,value,flag", [
    ("Genre", "nonsense", ["--genre", "nonsense"]),
    ("Length", "45", ["--length", "45"]),
    ("Length", "half an hour", ["--length", "half an hour"]),
])
def test_bad_setting_gets_the_flags_error(repo_root, ideate, capsys, section, value, flag):
    exit_code("new", *flag)
    want = capsys.readouterr().err.strip().splitlines()[-1]
    body = FILLED.replace("regency / slice_of_life" if section == "Genre" else "15 minutes", value)
    p = write(repo_root, body)
    assert exit_code("new", "--brief", str(p)) == 2
    assert capsys.readouterr().err.strip().splitlines()[-1] == want
    assert ideate == {}


def test_empty_genre_gets_the_flags_error(repo_root, monkeypatch, cfg):
    """Empty in the brief is the flag left out: with no bible either, the
    ideator's own check refuses, before any model call."""
    monkeypatch.setattr(text.llm, "complete_json", lambda *a, **k: pytest.fail("paid call"))
    with pytest.raises(ValueError) as flags:
        run("new")
    p = write(repo_root, brief.brief_md())
    with pytest.raises(ValueError) as from_brief:
        run("new", "--brief", str(p))
    assert str(from_brief.value) == str(flags.value) == "need a --genre, or a --bible that declares one"


def test_empty_length_uses_the_default(repo_root, ideate):
    p = write(repo_root, FILLED.replace("15 minutes", ""))
    run("new", "--brief", str(p))
    assert ideate["length"] is None                   # as if --length were left out


def test_missing_or_sectionless_brief(repo_root, ideate, capsys):
    assert exit_code("new", "--brief", "nope.md") == 2
    assert "no brief at nope.md" in capsys.readouterr().err
    p = write(repo_root, "just some text\n")
    assert exit_code("new", "--brief", str(p)) == 2
    assert "has no ## sections" in capsys.readouterr().err
    assert ideate == {}


def test_text_under_the_title_leads_the_notes(repo_root):
    p = write(repo_root, FILLED.replace("# The Lamplighter: Story Brief\n",
                                        "# The Lamplighter: Story Brief\n\nOne winter, one town.\n"
                                        "<!-- a guidance note, not notes -->\n"))
    flags, notes = brief.read(p)
    assert notes.startswith("One winter, one town.\n\n### Premise")
    assert "guidance" not in notes
    assert flags[:2] == ["--genre", "regency"]


def test_intro_alone_is_notes(repo_root):
    p = write(repo_root, "# T\n\nJust a pitch.\n\n## Genre\n\nregency\n")
    assert brief.read(p) == (["--genre", "regency"], "Just a pitch.")
    assert brief.intro(brief.brief_md()) == ""                # the blank template has none
