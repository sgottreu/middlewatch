"""The free brief parser: guess novella or audio, sort into the template.
Every brief here is written for the test; nothing reads the ideas doc."""
from __future__ import annotations

import json

import pytest

from novella_pipeline import brief_parse, brief_text, check, cli
from story_pipeline import brief as audio_brief

NOTES = """# Ideas

Intro to the notes file.

## Lanternfold (in development)

A standalone cozy fantasy novel, about 45,000 to 50,000 words in 14 to 18 chapters.
Kindle first.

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
- the ferry lantern

### Still to decide

Whether Bram has a sister.

## Possible ideas

### Something else

Not this one: a 30-minute narrated episode.
"""

AUDIO = """# The Ferryman: notes

A 30-minute narrated story for the channel.

## Genre

regency / slice_of_life

## Bible

amberlight

## Premise

A ferryman carries the same passenger across every evening for a week.

## Cast

- **Tom Wake** (protagonist, age 40) — wants to know who she is; slow and plain

## Tone

Quiet, a little eerie.

## Music cues

Strings at the end.
"""

PLAIN = """# Something

## Premise

Two people meet at a bus stop.

## Setting

A wet Tuesday.
"""


@pytest.fixture
def notes_file(repo_root):
    p = repo_root / "ideas.md"
    p.write_text(NOTES)
    return p


def lines_of(text: str) -> list[str]:
    return [l.strip() for l in text.splitlines() if l.strip()]


# ------------------------------------------------------------------ novella


def test_novella_section_guessed_with_its_clues(notes_file):
    r = brief_parse.parse_file(notes_file, "Lanternfold")
    assert r.form == "novella" and r.guessed and r.title == "Lanternfold"
    assert r.clues["novella"] == ["45,000 to 50,000 words", "14 to 18 chapters", "novel",
                                  "Kindle"]
    assert r.clues["audio"] == []                      # the other idea's minutes are not read
    assert r.verdict.startswith("Guessed novella: '45,000 to 50,000 words', '14 to 18 chapters'")


def test_novella_section_sorted_into_the_template(notes_file):
    r = brief_parse.parse_file(notes_file, "Lanternfold")
    assert list(r.sections) == brief_parse.TEMPLATES["novella"]
    assert r.sections["Premise"].startswith("A glassblower")
    assert "| Odile | Glassblower |" in r.sections["Main Characters"]
    assert r.sections["Intended Ending"] == "The last lantern is lit by the whole town."
    assert r.sections["World Rules"].startswith("Lanterns hold the light")
    assert r.found_as == {"Premise": "Premise", "Main Characters": "Cast",
                          "World Rules": "The world's magic", "Intended Ending": "Ending"}
    assert r.sections["Genre"] == "fantasy" and r.derived == {"Genre": "named in the text"}
    assert set(r.empty) == {"Promise to the Reader", "Central Conflict and Stakes", "Setting",
                            "Tone", "Point of View and Tense",
                            "Open Questions This Book May Settle",
                            "Chapter Ideas", "Story Items", "Author's Notes"}
    assert r.unplaced == [("The lantern list", "- the chapel lantern\n- the ferry lantern"),
                          ("Still to decide", "Whether Bram has a sister.")]
    assert r.intro.startswith("A standalone cozy fantasy novel")


def test_novella_render_keeps_everything(notes_file):
    r = brief_parse.parse_file(notes_file, "Lanternfold")
    md = brief_parse.render(r)
    assert md.startswith("# Lanternfold: Story Brief\n\nA standalone cozy fantasy novel")
    assert "## Main Characters\n\n| Character | Role |" in md
    assert "## World Rules\n\nLanterns hold" in md
    assert "## The lantern list\n\n- the chapel lantern" in md
    _, body = brief_text.extract_section(NOTES, "Lanternfold", notes_file)
    for line in lines_of(body):
        if not line.startswith("#"):
            assert line in md, line
    # and the checker reads the rendered brief as the same book
    secs = check.brief_sections(md)
    assert check.section(secs, "World Rules").startswith("Lanterns hold")
    assert check.section(secs, "Main Characters").startswith("| Character")


# ------------------------------------------------------------------ audio


def test_audio_brief_guessed_and_fills_the_audio_template(repo_root):
    r = brief_parse.parse(AUDIO, title="The Ferryman")
    assert r.form == "audio" and r.guessed
    assert r.clues["audio"] == ["30-minute", "narrated"] and r.clues["novella"] == []
    assert list(r.sections) == [h for h, _ in audio_brief.BRIEF_SECTIONS]
    assert r.sections["Genre"] == "regency / slice_of_life"
    assert r.sections["Length"] == "30" and r.derived == {"Length": "stated in the text"}
    assert r.sections["Series Bible"] == "amberlight" and r.found_as["Series Bible"] == "Bible"
    assert r.sections["Main Characters"].startswith("- **Tom Wake**")
    assert r.sections["Tone"] == "Quiet, a little eerie."
    assert r.unplaced == [("Music cues", "Strings at the end.")]


def test_audio_render_reads_back_with_new_brief(repo_root):
    """The rendered brief is one `story_pipeline new --brief` accepts."""
    r = brief_parse.parse(AUDIO, title="The Ferryman")
    p = repo_root / "ferry.md"
    p.write_text(brief_parse.render(r))
    flags, notes = audio_brief.read(p)
    assert flags == ["--genre", "regency", "--subgenre", "slice_of_life", "--length", "30",
                     "--bible", "amberlight"]
    assert "A ferryman carries" in notes and "### Music cues\n\nStrings at the end." in notes


def test_a_length_section_is_an_audio_clue():
    r = brief_parse.parse("# X\n\n## Runtime\n\n15\n\n## Premise\n\nA fox.\n")
    assert r.form == "audio" and r.clues["audio"] == ["Runtime: 15"]
    assert r.sections["Length"] == "15" and r.found_as["Length"] == "Runtime"


@pytest.mark.parametrize("text", ["An unreliable narrator tells it.",
                                  "About 4,500 words.", "Five chapters of trouble."])
def test_weak_words_are_not_clues(text):
    assert brief_parse.clues(text) == {"novella": [], "audio": []}


# ------------------------------------------------------------------ couldn't tell


def test_no_clues_says_so_and_sorts_against_both_templates():
    r = brief_parse.parse(PLAIN)
    assert r.form is None and r.guessed
    assert r.verdict.startswith("Couldn't tell novella from audio story")
    assert "Pick one" in r.verdict
    assert r.sections["Premise"] == "Two people meet at a bus stop."
    assert r.sections["Setting"] == "A wet Tuesday."
    assert "Series Bible" in r.sections and "World Rules" in r.sections
    with pytest.raises(ValueError, match="pick novella or audio"):
        brief_parse.render(r)


def test_a_tie_says_so_and_names_both():
    tie = brief_parse.parse("# X\n\nA novella, or a 30-minute story?\n")
    assert tie.form is None and "novella 'novella'; audio '30-minute'" in tie.verdict


@pytest.mark.parametrize("form", ["novella", "audio"])
def test_naming_the_form_overrides_the_guess(form):
    r = brief_parse.parse(AUDIO if form == "novella" else NOTES, form=form)
    assert r.form == form and not r.guessed
    assert r.verdict == f"{form}, as named"
    assert list(r.sections) == brief_parse.TEMPLATES[form]
    assert brief_parse.render(r)


def test_unknown_form_refused():
    with pytest.raises(ValueError, match="novella, audio"):
        brief_parse.parse(PLAIN, form="poem")


# ------------------------------------------------------------------ shared with check


def test_heading_matching_is_shared_with_check():
    assert check.section is brief_text.section
    assert check.brief_sections is brief_text.brief_sections
    assert check.SECTION_ALIASES is brief_text.SECTION_ALIASES
    assert check.extract_section is brief_text.extract_section
    assert check.asked_lengths is brief_text.asked_lengths


def test_find_section_prefers_the_own_heading():
    secs = {"Magic": "alias", "World Rules": "own"}
    assert brief_text.find_section(secs, "World Rules") == "World Rules"
    assert brief_text.find_section({"Cast": "x"}, "Main Characters") == "Cast"
    assert brief_text.find_section({"Cast": "x"}, "Main Characters", aliases={}) is None


# ------------------------------------------------------------------ CLI


def run(capsys, *argv):
    cli.main(list(argv))
    return capsys.readouterr().out


def test_cli_report(notes_file, capsys):
    out = run(capsys, "parse-brief", str(notes_file), "--section", "Lanternfold")
    assert out.startswith("Lanternfold\n\nGuessed novella: ")
    assert "  Main Characters  (from ## Cast)" in out
    assert "  Genre  (named in the text)" in out
    assert "Unplaced:\n  ## The lantern list  (8 words)" in out


def test_cli_render_and_json(notes_file, capsys):
    md = run(capsys, "parse-brief", str(notes_file), "--section", "Lanternfold", "--render")
    assert md.startswith("# Lanternfold: Story Brief")
    data = json.loads(run(capsys, "parse-brief", str(notes_file), "--section", "Lanternfold",
                          "--json"))
    assert data["form"] == "novella" and data["guessed"] is True
    assert data["unplaced"][0] == {"heading": "The lantern list",
                                   "text": "- the chapel lantern\n- the ferry lantern"}
    assert "Premise" in data["filled"] and "Tone" in data["empty"]


def test_cli_form_and_undecided(repo_root, capsys):
    p = repo_root / "plain.md"
    p.write_text(PLAIN)
    with pytest.raises(SystemExit) as e:
        cli.main(["parse-brief", str(p), "--render"])
    assert e.value.code == 1
    assert "Couldn't tell" in capsys.readouterr().err
    out = run(capsys, "parse-brief", str(p), "--form", "audio", "--render")
    assert out.startswith("# Something: Story Brief") and "## Series Bible" in out


def test_cli_makes_no_model_call(notes_file, capsys, monkeypatch):
    from story_pipeline import llm
    monkeypatch.setattr(llm, "complete", lambda *a, **k: pytest.fail("paid call"))
    monkeypatch.setattr(llm, "complete_json", lambda *a, **k: pytest.fail("paid call"))
    run(capsys, "parse-brief", str(notes_file), "--section", "Lanternfold", "--json")


# ------------------------------------------------------------------ pasted text


def test_a_pasted_section_is_unwrapped():
    _, body = brief_text.extract_section(NOTES, "Lanternfold", None)
    r = brief_parse.parse_pasted("## Lanternfold (in development)\n\n" + body)
    assert r.title == "Lanternfold" and r.form == "novella"
    assert r.found_as["Main Characters"] == "Cast"


@pytest.mark.parametrize("text", [
    "## Premise\n\nA fox.\n\n### Detail\n\nmore\n",          # a template section, kept
    "## Book\n\nA fox.\n\n## Other\n\nb\n",                  # two at the top level
    "Intro first.\n\n## Book\n\n### Premise\n\nA fox.\n",     # text before the heading
    "## Book\n\nA fox.\n",                                    # nothing under it
])
def test_unwrap_leaves_other_briefs_alone(text):
    assert brief_parse.unwrap(text) == ("", text)


def test_parse_pasted_section_and_crlf():
    r = brief_parse.parse_pasted(NOTES.replace("\n", "\r\n"), "Lanternfold")
    assert r.title == "Lanternfold" and r.sections["Premise"].startswith("A glassblower")
