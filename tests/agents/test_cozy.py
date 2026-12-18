"""Cozy guidance (issue #10): a subgenre with its own guide file,
story_pipeline/prompts/genres/subgenres/cozy.md, joined to fantasy and sci-fi."""
from __future__ import annotations

import re

import pytest

from story_pipeline import genres
from story_pipeline.agents import text

COZY = genres.SUBGENRES_DIR / "cozy.md"


def test_cozy_file_follows_the_genre_file_format():
    g = genres._parse(COZY)
    assert set(g.meta) == {"label", "genres", "note", "tropes"}
    assert g.meta["genres"] == ["fantasy", "scifi"]
    assert all(t["name"] and t["note"] for t in g.tropes)
    assert g.guide.startswith("# Cozy voice")
    heads = re.findall(r"^## ", g.guide, re.M)
    assert 4 <= len(heads) <= 6
    lines = COZY.read_text().count("\n")
    sizes = [p.read_text().count("\n") for p in genres.GENRES_DIR.glob("*.md")]
    assert min(sizes) * 0.6 <= lines <= max(sizes)


def test_subgenre_files_are_not_genres():
    assert genres.available() == ["fantasy", "regency", "scifi"]


@pytest.mark.parametrize("name", ["fantasy", "scifi"])
def test_cozy_joins_fantasy_and_scifi_last(name):
    g = genres.load(name)
    assert g.subgenres[-1] == "cozy" and g.subgenres[0] != "cozy"
    assert g.subgenre_note("cozy").startswith("Low stakes, high warmth.")
    g.validate_subgenre("cozy")


def test_regency_has_no_cozy():
    g = genres.load("regency")
    assert "cozy" not in g.subgenres
    assert genres.load("regency", "cozy").guide == g.guide


def test_plain_load_is_the_genre_file_unchanged():
    for name in genres.available():
        g = genres.load(name)
        raw = (genres.GENRES_DIR / f"{name}.md").read_text()
        assert g.guide == raw.split("---", 2)[2].strip()
        assert "Cozy voice" not in g.guide


def test_cozy_load_adds_guide_tropes_and_label():
    base, cozy = genres.load("fantasy"), genres.load("fantasy", "cozy")
    assert cozy.guide.startswith(base.guide) and "# Cozy voice" in cozy.guide
    assert cozy.meta["label"] == "Cozy fantasy"
    assert genres.load("scifi", ["cozy"]).meta["label"] == "Cozy science fiction"
    names = [t["name"] for t in cozy.tropes]
    assert names[:len(base.tropes)] == [t["name"] for t in base.tropes]
    assert "Mending as plot" in names
    # a subgenre with no file of its own changes nothing
    assert genres.load("fantasy", "mystery").guide == base.guide


def test_subgenres_named():
    g = genres.load("fantasy")
    assert g.subgenres_named("cozy mystery") == ["cozy", "mystery"]
    assert g.subgenres_named("a cozy, slice of life book") == ["cozy", "slice_of_life"]
    assert g.subgenres_named("epic") == []


def test_series_view_keeps_cozy_when_the_bible_lists_it():
    g = genres.load("fantasy").for_series({"subgenres": ["cozy", "mystery"]})
    assert g.subgenres == ["cozy", "mystery"]


# ------------------------------------------------------------------ story agents


class FakeStory:
    def __init__(self, genre, subgenre):
        self.o = {"genre": genre, "subgenre": subgenre}

    def outline(self):
        return self.o


def test_story_writer_and_editor_get_cozy_guide():
    g = text._genre_of(FakeStory("fantasy", "cozy"))
    out = text._render("writer", g, None, spec=text.length_spec(15), n="1", title="T",
                       subgenre="cozy", tropes="a", target_words="450",
                       length_floor="360", length_ceiling="540")
    assert "# Cozy voice" in out and "Magic has a price list" in out
    plain = text._genre_of(FakeStory("fantasy", "mystery"))
    assert "# Cozy voice" not in plain.guide
