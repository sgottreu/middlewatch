"""Committed briefs (novella_pipeline/brief_file.py): the format, the voice
template and `parse-brief --check`. Briefs are written for the test; free."""
from __future__ import annotations

import re

import pytest

from novella_pipeline import brief_file, brief_parse
from novella_pipeline import cli as ncli
from story_pipeline import brief as audio_brief

NOVELLA = """---
form: novella
length: novella
created: 2026-12-17
source: voice chat
---
# Mirrorvale: Story Brief

## Premise

A glassmaker's apprentice finds a mirror that shows tomorrow.

## Genre

## Setting

A hill town of kilns.
"""

AUDIO = """---
form: audio
created: 2026-12-17
---
# The Ferryman: Story Brief

## Genre

regency

## Premise

A ferryman's last crossing.

## Tone
"""


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return p


def run(capsys, *argv):
    try:
        ncli.main(["parse-brief", *argv])
        code = 0
    except SystemExit as e:
        code = e.code
    out = capsys.readouterr()
    return code, out.out, out.err


# ------------------------------------------------------------------ format


def test_reads_header_and_body(tmp_path):
    b = brief_file.read(write(tmp_path, "mirrorvale.md", NOVELLA))
    assert b.ok and b.slug == "mirrorvale" and b.form == "novella"
    assert (b.length, b.created, b.title, b.bible) == ("novella", "2026-12-17", "Mirrorvale", "")
    r = b.parse()
    assert r.form == "novella" and not r.guessed
    assert r.sections["Setting"] == "A hill town of kilns." and r.sections["Genre"] == ""


@pytest.mark.parametrize("text,problem", [
    ("# T\n\n## Premise\n\nx\n", "no header"),
    ("---\nform: book\ncreated: 2026-12-17\n---\n## Premise\n", "form must be novella or audio"),
    ("---\ncreated: 2026-12-17\n---\n## Premise\n", "form must be novella or audio"),
    ("---\nform: novella\ncreated: 2026-12-17\n---\n## Premise\n", "a novella's length"),
    ("---\nform: novella\nlength: epic\ncreated: 2026-12-17\n---\n## Premise\n", "a novella's length"),
    ("---\nform: audio\nlength: 30\ncreated: 2026-12-17\n---\n## Premise\n", "no length in its header"),
    ("---\nform: audio\nbible: x\ncreated: 2026-12-17\n---\n## Premise\n", "no bible in its header"),
    ("---\nform: audio\n---\n## Premise\n", "created must be a date"),
    ("---\nform: audio\ncreated: soon\n---\n## Premise\n", "created must be a date"),
    ("---\nform: audio\ncreated: 2026-12-17\ncolour: red\n---\n## Premise\n", "unknown header key"),
    ("---\nform: [audio\n---\n## Premise\n", "not valid YAML"),
    ("---\n- audio\n---\n## Premise\n", "key: value"),
    ("---\nform: audio\ncreated: 2026-12-17\n---\n# Just a title\n", "no ## sections"),
])
def test_bad_header(tmp_path, text, problem):
    b = brief_file.read(write(tmp_path, "x.md", text))
    assert not b.ok and any(problem in p for p in b.problems), b.problems
    with pytest.raises(brief_file.BriefFileError):
        b.parse()


def test_file_name_must_be_a_slug(tmp_path):
    b = brief_file.read(write(tmp_path, "Mirror Vale.md", NOVELLA))
    assert not b.ok and "not a slug" in b.problems[0]


def test_dump_round_trips(tmp_path):
    r = brief_parse.parse_file(write(tmp_path, "a.md", NOVELLA))
    text = brief_file.dump(r, "2026-12-17", length="short-novel", bible="amberlight",
                           source="voice chat")
    assert text.startswith("---\nform: novella\nlength: short-novel\nbible: amberlight\n")
    b = brief_file.read(write(tmp_path, "mirrorvale.md", text))
    assert b.ok and b.length == "short-novel" and b.bible == "amberlight"
    assert b.parse().sections == r.sections


def test_committed_skips_readme_and_subfolders(tmp_path):
    d = tmp_path / "briefs"
    (d / "sub").mkdir(parents=True)
    (d / "README.md").write_text("# About\n")
    (d / "sub" / "x.md").write_text(AUDIO)
    (d / "ferry.md").write_text(AUDIO)
    assert [b.slug for b in brief_file.committed(d)] == ["ferry"]
    assert brief_file.committed(tmp_path / "none") == []


# ------------------------------------------------------------------ voice template


@pytest.mark.parametrize("form", brief_parse.FORMS)
def test_voice_template_reads_aloud(form, capsys, repo_root):
    code, out, _ = run(capsys, "--voice-template", form)
    assert code == 0
    assert "<!--" not in out and "|" not in out and "**" not in out and "`" not in out
    assert "python3" not in out
    body = out.split("When every section is done:")[0]
    assert not re.search(r"^\s*#", body, re.M)                   # no Markdown headings to read out
    assert "one at a time" in out and "Do not invent" in out and "leave it empty" in out
    heads = brief_parse.TEMPLATES[form]
    for i, h in enumerate(heads, 1):
        assert f"Section {i} of {len(heads)}: {h}." in body
    assert "Ask Scott about this" in body


@pytest.mark.parametrize("form", brief_parse.FORMS)
def test_voice_template_ends_with_the_committed_format(form, tmp_path, repo_root):
    """The skeleton it ends with is itself a brief --check passes, sorted into
    exactly the template's sections: the template can't drift from the parser."""
    t = brief_file.voice_template(form)
    skeleton = t[t.index("---\nform:"):]
    if form == "novella":
        skeleton = skeleton.replace("bible: amberlight\n", "")
    b = brief_file.read(write(tmp_path, "the-working-title.md", skeleton))
    assert b.ok, b.problems
    r = b.parse()
    assert list(r.found_as) == brief_parse.TEMPLATES[form] and not r.unplaced


def test_voice_template_follows_the_template_lists(monkeypatch):
    monkeypatch.setitem(brief_parse.TEMPLATES, "audio", ["Genre", "Premise"])
    t = brief_file.voice_template("audio")
    assert "Section 2 of 2: Premise." in t and "Tone" not in t


def test_voice_template_names_installed_choices(repo_root, bible):
    t = brief_file.voice_template("audio")
    assert "15 or 30 minutes" in t and "regency" in t and bible in t
    n = brief_file.voice_template("novella")
    assert "short novel is 50,000 to 60,000 words" in n and bible in n


def test_voice_template_takes_no_file(capsys, tmp_path):
    code, _, err = run(capsys, str(write(tmp_path, "a.md", NOVELLA)), "--voice-template", "audio")
    assert code == 1 and "takes no brief file" in err


# ------------------------------------------------------------------ --check


def test_check_passes_with_empty_sections(capsys, tmp_path, repo_root):
    code, out, _ = run(capsys, "--check", str(write(tmp_path, "mirrorvale.md", NOVELLA)))
    assert code == 0
    assert "Format: ok (novella, novella, created 2026-12-17)" in out
    empty = out.split("Empty sections:")[1].split("\n\n")[0]
    assert "  Genre\n" in empty and "Tone  (no heading)" in empty and "Premise" not in empty
    assert "check (for the page; does not fail this command):" in out
    assert "ERROR  brief: ## Genre is empty" in out


def test_check_audio(capsys, tmp_path, repo_root):
    code, out, _ = run(capsys, "--check", str(write(tmp_path, "the-ferryman.md", AUDIO)))
    assert code == 0 and "Format: ok (audio, created 2026-12-17)" in out
    assert "  Tone\n" in out and "check (" not in out


@pytest.mark.parametrize("text", ["# T\n\n## Premise\n\nx\n",
                                  NOVELLA.replace("length: novella\n", ""),
                                  NOVELLA.replace("form: novella", "form: poem")])
def test_check_fails_bad_header(capsys, tmp_path, text):
    code, out, _ = run(capsys, "--check", str(write(tmp_path, "x.md", text)))
    assert code == 1 and "Format: wrong" in out


def test_check_refuses_form_and_section(capsys, tmp_path):
    p = str(write(tmp_path, "x.md", NOVELLA))
    assert run(capsys, "--check", p, "--form", "audio")[0] == 1
    assert run(capsys, "--check", p, "--section", "x")[0] == 1


def test_parse_brief_reads_the_header_not_a_guess(capsys, tmp_path):
    # "novel" in the intro would make the guess novella; the header says audio.
    text = AUDIO.replace("# The Ferryman: Story Brief\n", "# The Ferryman: Story Brief\n\nLike a novel.\n")
    code, out, _ = run(capsys, str(write(tmp_path, "f.md", text)), "--render")
    assert code == 0 and out.startswith("# The Ferryman: Story Brief")
    assert "form:" not in out
    assert audio_brief.sections(out)["Genre"].strip() == "regency"
