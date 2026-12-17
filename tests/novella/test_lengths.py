"""Book length: novella (10-16 chapters) and short novel (15-20), chosen at
`new` / `expand`, pinned, and read by the outliner, the prompts and status.
A bundle made before the setting existed is a novella and behaves as before.
Fake bible (bibles/glass) and the amberlight story copy; llm.complete is faked."""
import pytest

from novella_pipeline import cli, expand, lengths, outliner, prompts
from novella_pipeline.bundle import Bundle

from .test_outliner import make_outline, reply


def plain(n, words):
    """An outline with no cast, for the validator without a bible."""
    return make_outline(n=n, words=words, cast=[])


def run(*argv):
    cli.main([str(a) for a in argv])


@pytest.fixture
def short(cfg, bible):
    b = Bundle.create(cfg["novellas_dir"], "Mirrorvale", "Glass Roads",
                      genre="fantasy", bible=bible, length="short-novel")
    b.brief_path.write_text("# Mirrorvale: Story Brief\n\nBRIEF-MARKER\n")
    return b


@pytest.fixture
def legacy(book):
    """The book fixture as a bundle made before lengths existed: no `length`."""
    m = book.manifest()
    m["pinned"].pop("length")
    book.write_manifest(m)
    return book


# ------------------------------------------------------------------ the setting


def test_spec_defaults_and_unknown():
    assert lengths.spec()["name"] == lengths.spec(None)["name"] == "novella"
    assert lengths.spec("short-novel")["chapters_max"] == 20
    with pytest.raises(ValueError, match="no book length"):
        lengths.spec("epic")


def test_new_pins_length_and_its_default_target(bible, repo_root, capsys):
    run("new", "--title", "Mirrorvale", "--bible", bible, "--length", "short-novel")
    b = Bundle.open(repo_root / "novellas" / "glass-roads" / "mirrorvale")
    assert b.pinned("length") == "short-novel" and b.pinned("target_words") == 55000
    run("new", "--title", "Glasswood", "--bible", bible)
    g = Bundle.open(repo_root / "novellas" / "glass-roads" / "glasswood")
    assert g.pinned("length") == "novella" and g.pinned("target_words") == 30000
    assert "note:" not in capsys.readouterr().out


def test_new_notes_a_target_outside_its_length(bible, repo_root, capsys):
    run("new", "--title", "Odd", "--bible", bible, "--length", "short-novel",
        "--target-words", 30000)
    assert "outside a short novel's 50,000-60,000" in capsys.readouterr().out


def test_new_rejects_an_unknown_length(bible, repo_root):
    with pytest.raises(SystemExit):
        run("new", "--title", "X", "--bible", bible, "--length", "epic")
    assert not (repo_root / "novellas").exists()


def test_expand_takes_length(cfg, real_story, real_bibles, repo_root):
    rel = str(real_story.relative_to(repo_root))
    b = expand.expand(cfg, rel, length="short-novel")
    assert b.pinned("length") == "short-novel" and b.pinned("target_words") == 55000
    run("expand", rel, "--slug", "beam-novella")
    n = Bundle.open(b.root.parent / "beam-novella")
    assert n.pinned("length") == "novella" and n.pinned("target_words") == 30000


def test_status_shows_length(short, legacy, capsys):
    run("status", short.root)
    assert "length: short novel" in capsys.readouterr().out
    run("status", legacy.root)
    assert "length: novella" in capsys.readouterr().out


# ------------------------------------------------------------------ the outliner


def test_short_novel_outliner_accepts_15_to_20():
    s = lengths.spec("short-novel")
    for n in (15, 20):
        assert outliner.validate(plain(n, 55000 // n), 55000, spec=s) == []
    problems = outliner.validate(plain(21, 2600), 55000, spec=s)
    assert "21 chapters; a short novel wants 15-20" in problems


def test_short_novel_sum_within_ten_percent():
    s = lengths.spec("short-novel")
    assert outliner.validate(plain(18, 3300), 55000, spec=s) == []   # 59,400
    problems = outliner.validate(plain(18, 3500), 55000, spec=s)    # 63,000
    assert any("sum to 63,000" in p for p in problems)


def test_novella_still_accepts_only_10_to_16():
    s = lengths.spec("novella")
    assert outliner.validate(plain(16, 1875), 30000, spec=s) == []
    problems = outliner.validate(plain(17, 1800), 30000, spec=s)
    assert "17 chapters; a novella wants 10-16" in problems
    # no spec means a novella
    assert outliner.validate(plain(17, 1800), 30000) == problems


def test_short_novel_outline_run(cfg, short, fake_llm):
    fake_llm.replies = [reply(make_outline(n=18, words=3000))]
    res = outliner.outline(cfg, short)
    assert len(res.outline["chapters"]) == 18 and res.attempts == 1
    u = fake_llm.calls[0]["user"]
    assert "Outline this short novel: 15 to 20 chapters" in u and "55,000 words" in u


def test_short_novel_outline_of_21_is_sent_back(cfg, short, fake_llm):
    fake_llm.replies = [reply(make_outline(n=21, words=2600)),
                        reply(make_outline(n=18, words=3000))]
    res = outliner.outline(cfg, short)
    assert res.attempts == 2
    assert "21 chapters; a short novel wants 15-20" in fake_llm.calls[1]["user"]


# ------------------------------------------------------------------ the prompts


@pytest.mark.parametrize("name", ["outliner", "writer", "editor"])
def test_short_novel_prompts_state_its_size(short, name):
    text = prompts.agent_system(name, short)
    assert "short novel of 15 to 20 chapters and about 55,000 words" in text
    assert "This is a short novel for Kindle" in text
    assert "10 to 16" not in text and "{book}" not in text and "{structure}" not in text


@pytest.mark.parametrize("name", ["outliner", "writer", "editor"])
def test_novella_prompts_unchanged_without_a_setting(book, legacy, name):
    text = prompts.agent_system(name, legacy)
    assert "novella of 10 to 16 chapters and about 30,000 words" in text
    assert "This is a novella for Kindle" in text
    assert "15 to 20" not in text


def test_legacy_bundle_is_a_novella(cfg, legacy, fake_llm):
    assert lengths.of(legacy)["name"] == "novella"
    assert outliner.target_words(legacy) == 30000
    fake_llm.replies = [reply(make_outline(n=12, words=2500))]
    outliner.outline(cfg, legacy)
    assert "Outline this novella: 10 to 16 chapters" in fake_llm.calls[0]["user"]
    assert "length" not in legacy.manifest()["pinned"]          # nothing rewritten


def test_structure_block_default_total():
    assert "25,000 to 40,000 words" in prompts.structure_block(None)
    assert "50,000 to 60,000 words" in prompts.structure_block(
        None, lengths.spec("short-novel"))


def test_page_row_shows_length(cfg, short, legacy):
    from story_pipeline.review import novella_api
    rows = {r["slug"]: r for s in novella_api.board(cfg)["series"] for r in s["novellas"]}
    assert rows["mirrorvale"]["length"] == "short-novel"
    assert rows["glasswood"]["length"] == "novella"
