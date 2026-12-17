"""The optional `novella:` bible block (issue #10's sibling, #11): validated by
bibles.validate, ignored by the story pipeline, read by the novella agents.
Bibles here are written by the tests; the real drafts are never read."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from story_pipeline import bible_promote as bp
from story_pipeline import bibles
from story_pipeline.agents import text

BASE = {
    "series": "Glass Roads", "genre": "fantasy",
    "canon": ["The glass road cracks every winter."],
    "recurring_cast": [{"name": "Garret Vane", "gender": "male", "age": 30,
                        "appearance": "tall", "dress": "grey coat"}],
}
NOVELLA = {
    "series_arc": "The road is failing; across three books the wardens learn who laid it.",
    "book_order": ["Glasswood", "The Hollin Ferry", "Sea Glass"],
    "pov_tense": "Close third on one warden per book, past tense.",
    "word_target": 55000,
    "timeline": ["Year 1, winter: the first crack.", "Year 2, spring: the ferry sinks."],
    "voice_notes": "Quiet, weathered, a little wry.",
}


def write(root: Path, name="glass", novella=None, extra=None) -> Path:
    meta = dict(BASE, **(extra or {}))
    if novella is not None:
        meta["novella"] = novella
    p = root / "bibles" / name / f"{name}.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\n"
                 "## Premise\n\nA road of glass that remembers who walks it.\n")
    return p


def problems(p):
    return [(x.fatal, x.where, x.message) for x in bibles.validate(p)]


# ------------------------------------------------------------------ validate


def test_full_block_validates(repo_root):
    found = problems(write(repo_root, novella=NOVELLA))
    assert not [x for x in found if x[1].startswith("novella")], found


def test_every_field_is_optional(repo_root):
    found = problems(write(repo_root, novella={"pov_tense": "first person, present"}))
    assert not [x for x in found if x[1].startswith("novella")]


@pytest.mark.parametrize("block,where,msg", [
    ("close third", "novella", "must be a mapping"),
    (["series_arc"], "novella", "must be a mapping"),
    ({"pov": "first"}, "novella.pov", "is not a novella field"),
    ({"series_arc": ""}, "novella.series_arc", "must be text"),
    ({"series_arc": ["a"]}, "novella.series_arc", "must be text"),
    ({"book_order": "Glasswood"}, "novella.book_order", "must be a list"),
    ({"book_order": []}, "novella.book_order", "must be a list"),
    ({"book_order": ["A", ""]}, "novella.book_order[1]", "not a non-empty string"),
    ({"book_order": ["A", "a"]}, "novella.book_order", "listed twice"),
    ({"timeline": [3]}, "novella.timeline[0]", "not a non-empty string"),
    ({"word_target": "55k"}, "novella.word_target", "not a whole number"),
    ({"word_target": -5}, "novella.word_target", "not a whole number"),
    ({"word_target": True}, "novella.word_target", "not a whole number"),
])
def test_malformed_block_is_an_error(repo_root, block, where, msg):
    found = problems(write(repo_root, novella=block))
    assert any(f and w == where and msg in m for f, w, m in found), found


def test_word_target_outside_every_length_warns(repo_root):
    found = problems(write(repo_root, novella={"word_target": 9000}))
    hit = [x for x in found if x[1] == "novella.word_target"]
    assert hit and not hit[0][0] and "fits no book length" in hit[0][2]


# ------------------------------------------------------------------ story pipeline ignores it


def test_story_prompts_unchanged(repo_root):
    plain = bibles.load("glass") if write(repo_root) else None
    write(repo_root, name="glass2", novella=NOVELLA)
    with_block = bibles.load("glass2")
    assert with_block.prompt_block() == plain.prompt_block()
    assert with_block.prompt_block(ideator=True) == plain.prompt_block(ideator=True)
    from story_pipeline import genres
    g = genres.load("fantasy")
    kw = dict(n="1", title="T", subgenre="romance", tropes="a", target_words="450",
              length_floor="360", length_ceiling="540")
    assert text._render("writer", g, with_block, spec=text.length_spec(15), **kw) == \
        text._render("writer", g, plain, spec=text.length_spec(15), **kw)
    assert "Novella series notes" not in with_block.prompt_block()


# ------------------------------------------------------------------ the novella view


def test_novella_block_text(repo_root):
    b = bibles.load("glass") if write(repo_root, novella=NOVELLA) else None
    t = b.novella_block()
    assert t.startswith("## Novella series notes")
    assert "1. Glasswood\n2. The Hollin Ferry\n3. Sea Glass" in t
    assert "- Year 2, spring: the ferry sinks." in t
    assert "Close third on one warden per book, past tense. (The series default." in t
    assert "the brief wins" in t and "Quiet, weathered" in t
    assert "55000" not in t and "55,000" not in t    # the target is a default, not a prompt


def test_no_block_no_text(repo_root):
    write(repo_root)
    assert bibles.load("glass").novella_block() == "" and bibles.load("glass").novella == {}


# ------------------------------------------------------------------ promote keeps it


DRAFT = ("# Glass Roads (Working Draft)\n\nGenre: fantasy\nSeries: Glass Roads\n\n"
         "## Premise\n\nA road of glass.\n\n## Canon\n\n- The road cracks every winter.\n\n"
         "## Recurring Cast\n\n### Garret Vane (road warden)\n\n- Gender: male\n\nWalks it.\n")


def test_promote_keeps_the_block_of_the_promoted_bible(repo_root):
    write(repo_root, novella=NOVELLA)
    (repo_root / "bibles" / "glass" / "glass.draft.md").write_text(DRAFT)
    pv = bp.preview("glass")
    assert pv.meta["novella"] == NOVELLA and pv.preserved.get("novella")


def test_promote_takes_the_block_from_draft_frontmatter(repo_root):
    write(repo_root, novella=NOVELLA)
    mine = {"pov_tense": "First person, past."}
    (repo_root / "bibles" / "glass" / "glass.draft.md").write_text(
        "---\n" + yaml.safe_dump({"novella": mine}) + "---\n" + DRAFT)
    assert bp.preview("glass").meta["novella"] == mine
