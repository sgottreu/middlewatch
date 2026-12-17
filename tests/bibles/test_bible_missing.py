"""bible_missing.py and `cli bible missing`: what a draft still lacks, grouped
as the promote checklist groups it. Fake drafts only (sample_draft,
broken_draft and drafts written here), never the real in-progress ones."""

from __future__ import annotations

import pytest

from story_pipeline import bible_missing as bm
from story_pipeline import cli, llm

from ..conftest import BROKEN_NAME, SAMPLE_NAME


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    """Any model call fails the test: the report is free."""
    def boom(*a, **k):
        raise AssertionError("bible missing called a model")
    for fn in ("complete", "complete_json"):
        monkeypatch.setattr(llm, fn, boom)


def put(repo_root, name, text):
    p = repo_root / "bibles" / name / f"{name}.draft.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return name


def exit_code(*argv):
    try:
        cli.main(list(argv))
    except SystemExit as e:
        return 0 if e.code is None else e.code
    return 0


# --------------------------------------------------------------------------- #
# report()
# --------------------------------------------------------------------------- #

def test_sample_draft_has_nothing_blocking(sample_draft):
    r = bm.report(sample_draft)
    assert not r.blocked and r.items[bm.BLOCKING] == []
    rec = r.items[bm.RECOMMENDED]
    assert "`## Story Engine` section" in rec and "`## Not This Series` section" in rec
    assert "`Subgenres:` line under the title" in rec
    assert "`## Premise` section" not in rec and "`## Story Ideas` section" not in rec
    assert not any("Series:" in i for i in rec)              # the draft sets it
    assert list(r.cast) == ["Ada Penrose", "Hal Venn", "Ottoline Shaw"]  # draft order
    assert r.cast["Ada Penrose"][bm.RECOMMENDED] == ["age", "station", "dress"]
    assert r.cast["Hal Venn"][bm.RECOMMENDED] == ["age", "station", "appearance", "dress"]
    assert r.cast["Hal Venn"][bm.OPTIONAL] == ["region"]     # role comes from the heading
    opt = r.items[bm.OPTIONAL]
    assert "`## Regions` section" not in opt and "`## Institutions` section" in opt
    assert "map image beside the draft (salt.map.jpg)" in opt


def test_broken_draft_is_blocked(broken_draft):
    r = bm.report(broken_draft)
    assert r.blocked
    assert any(i.startswith("`Genre:` line") for i in r.items[bm.BLOCKING])
    assert any("too similar" in i for i in r.items[bm.BLOCKING])
    father = r.cast["Ada's father"]
    assert any("placeholder" in i for i in father[bm.BLOCKING])
    assert father[bm.RECOMMENDED][0] == "gender (only guessed)"  # inferred is not written
    assert any(i.startswith("`Series:` line") for i in r.items[bm.RECOMMENDED])


def test_validate_errors_on_a_character_are_blocking(repo_root):
    name = put(repo_root, "fog", (
        "# Fog\n\nGenre: fantasy\nSeries: Fog\n\n## Canon\n\n- Fog every morning.\n\n"
        "## Recurring Cast\n\n### Mira Holt\n\n- Gender: lady\n- Age: mid-forties\n\n"
        "Keeps the lamps.\n"))
    r = bm.report(name)
    errs = r.cast["Mira Holt"][bm.BLOCKING]
    assert any("gender" in e for e in errs) and any("age" in e for e in errs)


def test_no_canon_and_no_cast(repo_root):
    name = put(repo_root, "bare", "# Bare\n\nGenre: regency\n\n## Premise\n\nA town.\n")
    r = bm.report(name)
    assert "`## Canon` section with at least one bullet" in r.items[bm.BLOCKING]
    assert any("Recurring Cast" in i for i in r.items[bm.RECOMMENDED])
    assert r.items[bm.OPTIONAL][0].startswith("`## Setting` section")


def test_setting_subsections(repo_root):
    name = put(repo_root, "sub", (
        "# Sub\n\nGenre: fantasy\n\n## Canon\n\n- A fact.\n\n"
        "## Setting\n\n### Magic\n\nRare.\n\n### Travel and Trade\n\nBy barge.\n"))
    opt = bm.report(name).items[bm.OPTIONAL]
    assert "`### Technology` under Setting" in opt and "`### Flora and Fauna` under Setting" in opt
    assert not any("Magic" in i or "Travel" in i for i in opt)


@pytest.mark.parametrize("name,placeholder", [
    ("Unnamed", True), ("Unnamed (her mother)", True), ("Juniper's father", True),
    ("Juniper’s mother", True), ("TBD", True), ("???", True), ("Mother Agnes", False),
    ("Ada Penrose", False), ("Sonny Brennick", False)])
def test_is_placeholder(name, placeholder):
    assert bm.is_placeholder(name) is placeholder


def test_report_never_writes(sample_draft, repo_root):
    before = {p: p.read_bytes() for p in (repo_root / "bibles").rglob("*") if p.is_file()}
    bm.report(sample_draft)
    after = {p: p.read_bytes() for p in (repo_root / "bibles").rglob("*") if p.is_file()}
    assert after == before


# --------------------------------------------------------------------------- #
# The CLI
# --------------------------------------------------------------------------- #

def test_cli_one_draft_prints_groups(sample_draft, capsys):
    assert exit_code("bible", "missing", sample_draft) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"{SAMPLE_NAME}: Salt Roads [fantasy]")
    assert "Blocking (0): nothing missing" in out
    assert out.index("Blocking") < out.index("Recommended") < out.index("Optional")
    assert "      Hal Venn: age, station, appearance, dress" in out


def test_cli_blocked_draft_exits_nonzero(broken_draft, capsys):
    code = exit_code("bible", "missing", broken_draft)
    assert code not in (0, None)
    assert "Ada's father: a real name" in capsys.readouterr().out


def test_cli_no_name_checks_every_draft(sample_draft, broken_draft, capsys):
    code = exit_code("bible", "missing")
    out = capsys.readouterr().out
    assert f"{SAMPLE_NAME}: Salt Roads" in out and f"{BROKEN_NAME}: Salt Roads" in out
    assert code not in (0, None) and BROKEN_NAME in str(code)


def test_cli_no_name_all_clear(sample_draft, capsys):
    assert exit_code("bible", "missing") == 0


def test_cli_no_drafts(capsys):
    assert exit_code("bible", "missing") == 0
    assert "No drafts" in capsys.readouterr().out


def test_cli_unknown_draft(capsys):
    code = exit_code("bible", "missing", "ghost")
    assert code not in (0, None) and "no draft" in str(code)
