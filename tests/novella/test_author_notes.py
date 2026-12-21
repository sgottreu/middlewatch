"""Author's Notes travel with a brief everywhere and reach no agent."""
from __future__ import annotations

import pytest

from novella_pipeline import brief_file, brief_parse, brief_sort, check, outliner, prompts
from novella_pipeline.bundle import Bundle, agent_brief, brief_md
from story_pipeline import bible_promote, bibles
from story_pipeline import brief as audio_brief

SECRET = "The midwife's notebook, maybe for book two."
HEADINGS = ["Author's Notes", "Author\u2019s Notes", "Author Notes", "Author's Notes (private)"]


@pytest.mark.parametrize("heading", HEADINGS)
def test_agent_brief_drops_the_notes_and_nothing_else(heading):
    text = f"# B\n\n## Premise\n\nA.\n\n## {heading}\n\n{SECRET}\n\n### More\n\nx\n\n## Tone\n\nWarm.\n"
    out = agent_brief(text)
    assert "midwife" not in out and "More" not in out and "Notes" not in out
    assert "## Premise" in out and "Warm." in out


@pytest.mark.parametrize("form", brief_parse.FORMS)
def test_notes_survive_parse_and_render(form):
    text = f"# B: Story Brief\n\n## Premise\n\nA.\n\n## Author's Notes\n\n{SECRET}\n"
    r = brief_parse.parse(text, form)
    assert r.sections["Author's Notes"] == SECRET and not r.unplaced
    again = brief_parse.parse(brief_parse.render(r), form)
    assert again.sections["Author's Notes"] == SECRET


def test_outliner_and_writer_prompts_have_no_notes(cfg):
    b = Bundle.create(cfg["novellas_dir"], "Notes", "Glass Roads", genre="fantasy")
    b.brief_path.write_text(brief_md("Notes", {"Premise": "A ferry.", "Story Items": "### A map",
                                               "Author's Notes": SECRET}))
    for text in (outliner.user_prompt(b, cfg), prompts.canon_block(b, cfg)):
        assert "A ferry." in text and "### A map" in text
        assert "midwife" not in text and "Author's Notes" not in text


def test_a_brief_of_only_notes_is_not_written_yet(cfg):
    b = Bundle.create(cfg["novellas_dir"], "Only", "Glass Roads", genre="fantasy")
    b.brief_path.write_text(brief_md("Only", {"Author's Notes": SECRET}))
    with pytest.raises(outliner.NovellaError, match="Write the brief first"):
        outliner.check_ready(b, cfg)


def test_audio_notes_for_the_ideator_have_no_author_notes():
    secs = audio_brief.sections(audio_brief.brief_md("B", {"Premise": "A.", "Author's Notes": SECRET}))
    assert secs["Author's Notes"] == SECRET
    assert "midwife" not in audio_brief.notes(secs)


def test_sorter_never_sees_the_notes():
    req = brief_sort.request_from({"form": "novella", "fields": {"Author's Notes": SECRET},
                                   "unplaced": [{"heading": "X", "text": "y"}]})
    assert "midwife" not in brief_sort.prompt(req) and "Author's Notes" not in brief_sort.prompt(req)


def test_voice_template_asks_for_them():
    for form in brief_parse.FORMS:
        assert "## Author's Notes" in brief_file.voice_template(form)


def test_notes_reach_the_bible_draft_and_stop_there(cfg, tmp_path):
    b = Bundle.create(cfg["novellas_dir"], "Draft", "Glass Roads", genre="fantasy")
    secs = {"Premise": "A ferry.", "Author's Notes": SECRET}
    p = bible_promote.draft_path("glass", tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text(check.draft_from_brief(b, secs))
    assert SECRET in p.read_text()
    pv = bible_promote.build("glass", tmp_path)
    assert "midwife" not in pv.text
    assert {"title": "Author's Notes", "reason": "working-only"} in pv.dropped


def test_notes_hand_added_to_a_bible_stay_out_of_the_prompt():
    b = bibles.Bible(name="x", meta={"series": "X"}, path=None,
                     guide=f"# X\n\nkeep\n\n## Author's Notes\n\n{SECRET}")
    assert "keep" in b.prompt_block() and "midwife" not in b.prompt_block(ideator=True)
