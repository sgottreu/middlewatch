"""A cozy fantasy book's agents get the cozy guide (issue #10): the brief's
Genre line names the subgenre; story_pipeline/prompts/genres/subgenres/cozy.md."""
from __future__ import annotations

import pytest

from novella_pipeline import prompts


# ------------------------------------------------------------------ novella agents


def _brief(book, genre_line):
    md = book.brief_path.read_text()
    book.brief_path.write_text(md + f"\n## Genre\n\n{genre_line}\n- found family\n")


@pytest.mark.parametrize("kind", ["outliner", "writer", "editor"])
def test_cozy_fantasy_book_agents_get_cozy_guidance(book, kind):
    _brief(book, "fantasy / cozy slice of life")
    s = prompts.agent_system(kind, book)
    assert "# Cozy voice" in s and "Magic has a price list" in s
    assert "Cozy fantasy" in s


def test_book_without_cozy_gets_genre_alone(book):
    _brief(book, "fantasy / mystery")
    s = prompts.agent_system("writer", book)
    assert "# Cozy voice" not in s and "# Genre: Fantasy" in s


def test_brief_edit_reaches_the_next_call(book):
    assert "# Cozy voice" not in prompts.agent_system("writer", book)
    _brief(book, "fantasy / cozy")
    assert "# Cozy voice" in prompts.agent_system("writer", book)
