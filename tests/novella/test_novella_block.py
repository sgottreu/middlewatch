"""The novella agents read a bible's `novella:` block (#11): its notes join
the series bible they see, and its word target is a new book's default. The
brief and an explicit target win. Bibles here are written by the tests."""
from __future__ import annotations

import yaml

from novella_pipeline import cli as ncli
from novella_pipeline import lengths, outliner, prompts
from novella_pipeline.bundle import Bundle

from .conftest import BIBLE, BIBLE_NAME

NOVELLA = {"series_arc": "Who laid the road.", "book_order": ["Glasswood", "Sea Glass"],
           "pov_tense": "Close third, past.", "word_target": 55000,
           "voice_notes": "Weathered."}


def with_block(repo_root, block=NOVELLA):
    p = repo_root / "bibles" / BIBLE_NAME / f"{BIBLE_NAME}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    head, body = BIBLE.split("---\n", 2)[1:]
    meta = yaml.safe_load(head)
    meta["novella"] = block
    p.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n" + body)
    return BIBLE_NAME


def test_writer_editor_and_outliner_see_the_notes(cfg, repo_root):
    name = with_block(repo_root)
    b = Bundle.create(cfg["novellas_dir"], "Glasswood", "Glass Roads", genre="fantasy", bible=name)
    canon = prompts.canon_block(b, cfg)
    assert "## Novella series notes" in canon and "1. Glasswood" in canon
    assert canon.index("## Novella series notes") < canon.index("</series_bible>")
    assert "the brief wins" in canon
    assert "## Novella series notes" in outliner.user_prompt(b, cfg)
    b.save_plan(1, "The Chiming", 3000, "- Garret hears the road chime")
    assert "## Novella series notes" in prompts.writer_prompt(b, cfg, 1).user
    # the editor's user prompt starts with the same canon_block


def test_without_a_block_the_bible_is_as_before(cfg, bible):
    b = Bundle.create(cfg["novellas_dir"], "Glasswood", "Glass Roads", genre="fantasy", bible=bible)
    assert "Novella series notes" not in prompts.canon_block(b, cfg)


def test_series_target_fits_the_length_or_is_ignored(repo_root):
    from story_pipeline import bibles
    with_block(repo_root)
    bib = bibles.load(BIBLE_NAME)
    assert lengths.series_target(bib, "short-novel") == 55000
    assert lengths.series_target(bib, "novella") is None       # 55k is no novella
    assert lengths.series_target(None) is None


def test_new_uses_the_series_target_unless_one_is_given(cfg, repo_root, capsys):
    with_block(repo_root)
    ncli.main(["new", "--title", "Glasswood", "--bible", BIBLE_NAME, "--length", "short-novel"])
    b = Bundle.open(next((repo_root / "novellas").glob("*/glasswood")))
    assert b.pinned("target_words") == 55000
    ncli.main(["new", "--title", "Sea Glass", "--bible", BIBLE_NAME, "--length", "short-novel",
               "--target-words", "52000"])
    b = Bundle.open(next((repo_root / "novellas").glob("*/sea-glass")))
    assert b.pinned("target_words") == 52000
    ncli.main(["new", "--title", "Third", "--bible", BIBLE_NAME])      # novella length
    b = Bundle.open(next((repo_root / "novellas").glob("*/third")))
    assert b.pinned("target_words") == lengths.spec("novella")["default_words"]
