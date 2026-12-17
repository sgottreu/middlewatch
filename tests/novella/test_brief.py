"""The story brief template (issue #4): one set of sections for the blank brief
`new` writes and the brief `expand` seeds, guidance that never counts as body
and never reaches an agent."""
import re

import pytest

from novella_pipeline import bundle as nb
from novella_pipeline import cli, expand, outliner, prompts
from novella_pipeline.bundle import BRIEF_SECTIONS, Bundle, NovellaError

ADDED = ["Genre", "Promise to the Reader", "Central Conflict and Stakes",
         "Main Characters", "World Rules", "Open Questions This Book May Settle"]


def headings(text):
    return re.findall(r"^## (.+)$", text, re.M)


def sections(text):
    """{heading: body} for each ## section."""
    out, cur = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


@pytest.fixture
def story(real_story, real_bibles):
    return real_story


@pytest.fixture
def blank(cfg, bible, repo_root):
    cli.main(["new", "--title", "Glasswood", "--bible", bible])
    return Bundle.open(repo_root / "novellas" / "glass-roads" / "glasswood")


def test_new_brief_has_every_section(blank):
    text = blank.brief_path.read_text()
    assert text.startswith("# Glasswood: Story Brief")
    assert headings(text) == [h for h, _ in BRIEF_SECTIONS]
    for h in ADDED:
        assert h in headings(text), h


def test_new_brief_guidance(blank):
    s = sections(blank.brief_path.read_text())
    for field in ("role", "age", "station", "Wants:", "Hiding:", "Voice:",
                  "recurring (series bible)"):
        assert field in s["Main Characters"], field
    assert "technology, magic and period" in s["World Rules"]
    assert "tropes" in s["Genre"]
    # Every section holds only its guidance comment.
    for h, body in s.items():
        assert body.startswith("<!--") and body.endswith("-->"), h
    assert "Pinned genre: fantasy" in blank.brief_path.read_text()


def test_unfilled_new_brief_still_refused(cfg, blank, fake_llm):
    assert not outliner._has_body(blank.brief_path.read_text())
    with pytest.raises(NovellaError, match="Write the brief first"):
        outliner.check_ready(blank, cfg)
    assert fake_llm.calls == []


def test_filled_section_counts_as_body(cfg, blank):
    text = blank.brief_path.read_text().replace(
        "## Tone\n", "## Tone\n\nWarm and wry.\n", 1)
    blank.brief_path.write_text(text)
    assert outliner._has_body(text)
    outliner.check_ready(blank, cfg)


def test_text_written_inside_a_comment_is_not_body():
    assert not nb.brief_body("# T\n\n## Premise\n\n<!-- a\nmulti-line\nnote -->\n")
    assert nb.brief_body("# T\n\n## Premise\n\n<!-- note --> A real line.\n")


def test_guidance_never_reaches_the_agents(cfg, blank):
    text = blank.brief_path.read_text().replace(
        "## Premise\n", "## Premise\n\nPREMISE-MARKER\n", 1)
    blank.brief_path.write_text(text)
    for block in (prompts.canon_block(blank, cfg), outliner.user_prompt(blank, cfg)):
        assert "PREMISE-MARKER" in block and "## World Rules" in block
        assert "<!--" not in block and "Pinned genre" not in block


def test_expand_brief_uses_the_same_sections(cfg, story, repo_root):
    b = expand.expand(cfg, str(story.relative_to(repo_root)))
    text = b.brief_path.read_text()
    assert headings(text) == [h for h, _ in BRIEF_SECTIONS] + ["Source Story Beats"]
    s = sections(text)
    # Supplied by the story:
    for h in ("Premise", "Genre", "Promise to the Reader", "Main Characters",
              "Setting", "Intended Ending"):
        assert s[h] and not s[h].startswith("<!--"), h
    # Not supplied: left empty, with only the guidance note.
    for h in ("Central Conflict and Stakes", "World Rules", "Tone",
              "Point of View and Tense", "Open Questions This Book May Settle"):
        assert not nb.brief_body(s[h]), h
    assert outliner._has_body(text)
