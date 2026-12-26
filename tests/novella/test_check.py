"""`novella_pipeline.cli check`: what a bundle still needs before the bible and
the writer. Free: the fake LLM is installed to prove no call is made. Bibles
are the fake glass bible and the synthetic salt / broken drafts."""
import pytest

from novella_pipeline import check, cli
from novella_pipeline.bundle import BRIEF_SECTIONS, Bundle, brief_md

FULL = {
    "Premise": "A warden walks the glass road the winter it starts to sing.",
    "Genre": "fantasy / cozy mystery",
    "Promise to the Reader": "A quiet road mystery with a warm ending.",
    "Central Conflict and Stakes": "Garret must find who cracked the road before the thaw.",
    "Main Characters": ("- **Garret Vane** (protagonist, age 30, road warden) — recurring "
                        "(series bible)\n  - Wants: a quiet winter\n"
                        "- **Mira Thorn** (ally, age 27, ferrier)\n  - Wants: the truth"),
    "Setting": "Hollin and the glass road to the sea.",
    "World Rules": "The road cracks every winter; no one can mend it by magic.",
    "Tone": "Warm and wry.",
    "Point of View and Tense": "Close third on Garret, past tense.",
    "Intended Ending": "The road is mended by hand, and Garret stays.",
}


def fill(b, **over):
    secs = {**FULL, **over}
    b.brief_path.write_text(brief_md(b.title, secs))


def plan(b, n=12, words=2500, beats=3):
    for i in range(1, n + 1):
        b.save_plan(i, f"Chapter {i}", words,
                    "\n".join(f"- beat {i}.{j}" for j in range(1, beats + 1)))


@pytest.fixture
def complete(book):
    fill(book)
    plan(book)
    return book


def errors(found):
    return [f"{f.where}: {f.message}" for f in found if f.error]


def run(*argv):
    cli.main(["check", *map(str, argv)])


# ------------------------------------------------------------------ complete


def test_complete_bundle_passes(cfg, complete, fake_llm, capsys):
    r = check.check(complete, cfg)
    assert not r.blocked, errors(r.bible + r.writer)
    assert r.bible == [] and "exists" in r.bible_note
    run(complete.root)                          # no SystemExit: exit 0
    out = capsys.readouterr().out
    assert "Before a bible can be created" in out and "Before the writer can start" in out
    assert "nothing blocks" in out
    assert fake_llm.calls == []


def test_check_writes_nothing(cfg, complete, repo_root):
    before = {p: p.stat().st_mtime_ns for p in repo_root.rglob("*") if p.is_file()}
    check.check(complete, cfg)
    after = {p: p.stat().st_mtime_ns for p in repo_root.rglob("*") if p.is_file()}
    assert before == after


# ------------------------------------------------------------------ the bible


def test_no_bible_reports_both_groups_and_exits_nonzero(cfg, repo_root, fake_llm, capsys):
    b = Bundle.create(cfg["novellas_dir"], "Mirrorvale", "Mirrorvale", genre="fantasy")
    fill(b)
    plan(b)
    r = check.check(b, cfg)
    assert "built from this brief" in r.bible_note
    assert errors(r.bible) == ["canon: the brief has no canon facts for the bible"]
    # bible_missing's recommended cast fields come through as warnings
    assert any(f.where == "cast" and "Garret Vane" in f.message and "gender" in f.message
               for f in r.bible if not f.error)
    # sections the brief has nothing for, as `bible new --example` lays them out
    assert any("What each story does on its own" in f.message for f in r.bible)
    assert "bible: no bible is pinned" in errors(r.writer)
    with pytest.raises(SystemExit) as e:
        run(b.root)
    assert e.value.code == 1
    out = capsys.readouterr().out
    assert "ERROR" in out and "→" in out and "blocked" in out
    assert fake_llm.calls == []


def test_brief_bible_takes_only_recurring_cast(cfg):
    secs = check.brief_sections(brief_md("X", FULL))
    b = Bundle.create(cfg["novellas_dir"], "X", "Glass Roads", genre="fantasy")
    text = check.draft_from_brief(b, secs)
    assert "**Garret Vane**" in text and "Mira Thorn" not in text
    assert "  - Age: 30" in text and "  - Station: road warden" in text
    assert "Genre: fantasy" in text and "## What must stay consistent" in text


def test_brief_bible_flags_placeholder_name_and_unknown_genre(cfg):
    b = Bundle.create(cfg["novellas_dir"], "Salt", "Salt Roads")       # no genre pinned
    fill(b, Genre="cozy mystery",
         **{"Main Characters": "- **Juniper's father** (mentor, age 60, carter)",
            "Setting": ""})
    plan(b)
    r = check.check(b, cfg)
    errs = errors(r.bible)
    assert "genre: the brief names no installed genre" in errs
    assert any(e.startswith("cast \"Juniper's father\"") and "placeholder" in e for e in errs)
    assert any("brief's ## Setting is empty" in f.message for f in r.bible)


def test_unpromoted_draft_counts_as_missing(cfg, sample_draft, repo_root):
    b = Bundle.create(cfg["novellas_dir"], "Tides", "Salt Roads", genre="fantasy",
                      bible=sample_draft)
    fill(b)
    plan(b)
    r = check.check(b, cfg)
    assert "is a draft" in r.bible_note and "bible missing" in r.bible_note
    assert any("has not been promoted" in e for e in errors(r.writer))
    assert r.blocked
    # never promoted
    assert not (repo_root / "bibles" / sample_draft / f"{sample_draft}.md").exists()


def test_broken_draft_reports_its_blocking_items(cfg, broken_draft):
    b = Bundle.create(cfg["novellas_dir"], "Tides", "Salt Roads", bible=broken_draft)
    fill(b)
    plan(b)
    r = check.check(b, cfg)
    errs = errors(r.bible)
    assert any("Genre" in e for e in errs)
    assert any("Ada's father" in e and "placeholder" in e for e in errs)


def test_bible_errors_reach_the_writer_group(cfg, complete, repo_root):
    p = repo_root / "bibles" / "glass" / "glass.md"
    p.write_text(p.read_text().replace("genre: fantasy", "genre: western"))
    r = check.check(complete, cfg)
    assert any(e.startswith("bible 'glass' genre") for e in errors(r.writer))


# ------------------------------------------------------------------ the brief


def test_empty_writer_section_is_an_error(cfg, complete):
    fill(complete, Tone="")
    r = check.check(complete, cfg)
    assert errors(r.writer) == ["brief: ## Tone is empty"]
    fill(complete, **{"Promise to the Reader": ""})
    r = check.check(complete, cfg)
    assert not r.blocked
    assert any(f.message == "## Promise to the Reader is empty" for f in r.writer)


def test_missing_section_heading_is_an_error(cfg, complete):
    complete.brief_path.write_text(
        complete.brief_path.read_text().replace("## Intended Ending", "## Finale"))
    assert "brief: no ## Intended Ending section" in errors(check.check(complete, cfg).writer)


def test_writer_sections_are_brief_sections():
    names = [h for h, _ in BRIEF_SECTIONS]
    assert all(s in names for s in check.WRITER_SECTIONS + check.OPTIONAL_SECTIONS)


def test_every_example_bible_part_is_mapped():
    for part in check.bible_parts():
        assert part in check.BIBLE_SOURCES or part in check.BIBLE_SKIP, part


# ------------------------------------------------------------------ outline


def test_outline_outside_limits(cfg, book):
    fill(book)
    plan(book, n=5, words=7000, beats=2)
    errs = errors(check.check(book, cfg).writer)
    assert "outline: 5 chapters; a novella wants 10-16" in errs
    assert any("targets 7,000 words" in e for e in errs)
    assert any("has 2 beats" in e for e in errs)
    assert any("sum to 35,000" in e for e in errs)        # 30,000 pinned, 10% allowed


def test_no_chapters_and_no_chapter_one(cfg, repo_root, bible):
    b = Bundle.create(cfg["novellas_dir"], "Empty", "Glass Roads", genre="fantasy",
                      bible=bible)
    fill(b)
    errs = errors(check.check(b, cfg).writer)
    assert "outline: no chapters yet" in errs
    assert "chapter 1: there is no chapter 1" in errs


def test_chapter_one_without_beats(cfg, complete):
    complete.beats_path(1).write_text("")
    errs = errors(check.check(complete, cfg).writer)
    assert "chapter 1: has no beats" in errs


def test_chapter_gap(cfg, complete):
    m = complete.manifest()
    m["chapters"] = [c for c in m["chapters"] if c["n"] != 4]
    complete.write_manifest(m)
    assert any("no gaps" in e for e in errors(check.check(complete, cfg).writer))


# ------------------------------------------------------------------ lengths


def test_mirrorvale_lengths(cfg, complete):
    fill(complete, Premise="A standalone cozy fantasy novel, about 50,000 to 60,000 "
                           "words in 15 to 20 chapters.")
    r = check.check(complete, cfg)
    assert errors(r.writer) == ["length: the brief asks for 15 to 20 chapters; a "
                                "novella is planned at 10 to 16"]
    assert "--length short-novel" in next(f.fix for f in r.writer if f.error)
    # 50-60k fits the outliner, but not the 30,000 the book is pinned at
    assert any(f.where == "length" and "pinned at 30,000" in f.message
               for f in r.writer if not f.error)


@pytest.mark.parametrize("text,chapters,words", [
    ("about 50,000 to 60,000 words in 15 to 20 chapters", [(15, 20)], [(50000, 60000)]),
    ("50-60k words, 12 chapters", [(12, 12)], [(50000, 60000)]),
    ("a 30,000 words book", [], [(30000, 30000)]),
    ("<!-- 99 chapters --> nothing", [], []),
])
def test_asked_lengths(text, chapters, words):
    assert check.asked_lengths(text) == (chapters, words)


def test_pinned_target_outside_limits(cfg, complete):
    m = complete.manifest()
    m["pinned"]["target_words"] = 120000
    complete.write_manifest(m)
    assert any(e.startswith("length: the book is pinned at 120,000")
               for e in errors(check.check(complete, cfg).writer))


# ------------------------------------------------------------------ plain briefs

MIRRORVALE = """# Kindle Story Ideas

Intro to the ideas file.

## Mirrorvale (in development)

A standalone cozy fantasy novel, about 50,000 to 60,000 words in 15 to 20 chapters.

### Premise

Wren mends a village's books for a winter.

### Cast

| Character | Role |
| --- | --- |
| Wren | Travelling bookbinder |
| Hester Doyle | Innkeeper |

### Ending

The wizard walks back into the library.

## Possible ideas

### The clockmaker (gaslamp fantasy mystery)

Not this one: 40 chapters.
"""


@pytest.fixture
def ideas_file(repo_root):
    p = repo_root / "ideas.md"
    p.write_text(MIRRORVALE)
    return p


def test_plain_brief_section(cfg, ideas_file, fake_llm):
    b = check.PlainBrief(ideas_file, "Mirrorvale")
    assert b.title == "Mirrorvale" and "clockmaker" not in b.text
    r = check.check(b, cfg)
    # genre named in the opening line; Cast and Ending stand in for the template's
    assert "genre: the brief names no installed genre" not in errors(r.bible)
    assert any("Wren, Hester Doyle" in f.message for f in r.bible if f.where == "cast")
    errs = errors(r.writer)
    assert "brief: no ## Genre section" in errs
    assert not any("Main Characters" in e or "Intended Ending" in e for e in errs)
    assert "bible: no bible named" in errs
    assert "outline: no bundle yet, so no outline and no chapter 1" in errs
    assert ("length: the brief asks for 15 to 20 chapters; a novella is planned at "
            "10 to 16" in errs)
    assert not any("pinned" in f.message for f in r.writer)   # no bundle, no target
    assert fake_llm.calls == []


def test_plain_template_brief_with_a_bible(cfg, bible, repo_root):
    p = repo_root / "glasswood.md"
    p.write_text(brief_md("Glasswood", FULL))
    r = check.check(check.PlainBrief(p, bible=bible), cfg)
    assert r.title == "Glasswood" and "exists" in r.bible_note and r.bible == []
    assert errors(r.writer) == ["outline: no bundle yet, so no outline and no chapter 1"]


def test_plain_brief_with_a_draft_bible(cfg, sample_draft, repo_root):
    p = repo_root / "tides.md"
    p.write_text(brief_md("Tides", FULL))
    r = check.check(check.PlainBrief(p, bible=sample_draft), cfg)
    assert "is a draft" in r.bible_note
    assert any("has not been promoted" in e for e in errors(r.writer))
    assert not (repo_root / "bibles" / sample_draft / f"{sample_draft}.md").exists()


def test_cli_plain_brief(ideas_file, capsys):
    with pytest.raises(SystemExit) as e:
        run(ideas_file, "--section", "mirrorvale")
    assert e.value.code == 1
    out = capsys.readouterr().out
    assert out.startswith("Mirrorvale  (plain brief, no bundle)")


def test_cli_unknown_section(ideas_file, capsys):
    with pytest.raises(SystemExit) as e:
        run(ideas_file, "--section", "Nowhere")
    assert e.value.code == 1
    err = capsys.readouterr().err
    assert "no heading starting 'Nowhere'" in err and "Mirrorvale (in development)" in err


def test_cli_brief_options_refused_for_a_bundle(complete, capsys):
    with pytest.raises(SystemExit):
        run(complete.root, "--bible", "glass")
    assert "plain brief" in capsys.readouterr().err


def test_sections_at_any_level_and_aliases():
    secs = check.brief_sections("# T\n\n### Cast\n\nA\n\n#### Sub\n\nB\n\n### Ending\n\nC\n")
    assert set(secs) == {"Cast", "Ending"} and "#### Sub" in secs["Cast"]
    assert check.section(secs, "Main Characters").startswith("A")
    assert check.section(secs, "Intended Ending") == "C"
    both = check.brief_sections("## Main Characters\n\nown\n\n## Cast\n\nalias\n")
    assert check.section(both, "Main Characters") == "own"


WORLD_BRIEF = """# Story notes

## Lamplight

A cozy fantasy novella.

### Premise

A lamplighter keeps a town's lamps.

### {heading}

Every lamp remembers the last hand that lit it.

### Setting

A hill town in winter.
"""


@pytest.mark.parametrize("heading", [
    "World Rules", "The world's magic", "The world\u2019s magic", "THE WORLD'S MAGIC",
    "The  world's   magic", "Magic", "The magic", "Magic system", "The magic system",
    "How magic works", "How the magic works", "Rules of the world", "The world's rules",
])
def test_world_rules_found_under_other_headings(cfg, repo_root, heading):
    p = repo_root / "lamplight.md"
    p.write_text(WORLD_BRIEF.format(heading=heading))
    b = check.PlainBrief(p, "Lamplight")
    secs = check.brief_sections(b.text)
    assert check.section(secs, "World Rules").startswith("Every lamp remembers")
    draft = check.draft_from_brief(b, secs)
    assert "## What must stay consistent\n\nEvery lamp remembers" in draft
    r = check.check(b, cfg)
    assert not any("World Rules" in f.message for f in r.bible + r.writer)


@pytest.mark.parametrize("heading", ["World", "The world", "Worldbuilding", "Magic shop"])
def test_world_rules_not_found_under_broader_headings(heading):
    secs = check.brief_sections(f"# T\n\n### {heading}\n\nA place.\n")
    assert check.section(secs, "World Rules") is None


def test_world_rules_own_heading_wins_over_an_alias():
    secs = check.brief_sections("## Magic\n\nalias\n\n## World Rules\n\nown\n")
    assert check.section(secs, "World Rules") == "own"


def test_world_rules_alias_in_the_ideas_file_shape(cfg, ideas_file):
    ideas_file.write_text(MIRRORVALE.replace(
        "### Cast", "### The world's magic\n\nBooks remember their readers.\n\n### Cast"))
    r = check.check(check.PlainBrief(ideas_file, "Mirrorvale"), cfg)
    assert not any("World Rules" in f.message for f in r.bible + r.writer)


# ------------------------------------------------------------------ book length


def test_short_novel_bundle_reads_its_own_limits(cfg, bible):
    b = Bundle.create(cfg["novellas_dir"], "Mirrorvale", "Glass Roads", genre="fantasy",
                      bible=bible, length="short-novel")
    fill(b, Premise="A cozy fantasy novel, about 50,000 to 60,000 words in 15 to 20 "
                    "chapters.")
    plan(b, n=18, words=3000)                       # 54,000 against 55,000 pinned
    r = check.check(b, cfg)
    assert not r.blocked, errors(r.writer)
    assert not any(f.where == "length" for f in r.writer)


def test_short_novel_outline_over_twenty(cfg, bible):
    b = Bundle.create(cfg["novellas_dir"], "Mirrorvale", "Glass Roads", genre="fantasy",
                      bible=bible, length="short-novel")
    fill(b)
    plan(b, n=21, words=2600)
    assert "outline: 21 chapters; a short novel wants 15-20" in errors(check.check(b, cfg).writer)


def test_plain_brief_length(cfg, ideas_file):
    r = check.check(check.PlainBrief(ideas_file, "Mirrorvale", length="short-novel"), cfg)
    assert not any(f.where == "length" for f in r.writer)
    assert any("--length short-novel" in f.fix for f in r.writer if f.where == "outline")


def _new_command(r) -> str:
    fix = next(f.fix for f in r.writer if f.where == "outline")
    return fix.split("`")[1]


def test_new_command_with_a_bible_leaves_the_series_to_it(cfg, bible, ideas_file):
    """The bible's series names the folder; the book's title must not (#43)."""
    r = check.check(check.PlainBrief(ideas_file, "Mirrorvale", bible=bible,
                                     length="short-novel"), cfg)
    assert _new_command(r) == ("python3 -m novella_pipeline.cli new --title "
                               f'"Mirrorvale" --bible {bible} --length short-novel')


def test_new_command_without_a_bible_names_the_series(cfg, ideas_file):
    r = check.check(check.PlainBrief(ideas_file, "Mirrorvale", length="short-novel"), cfg)
    assert _new_command(r) == ("python3 -m novella_pipeline.cli new --title "
                               '"Mirrorvale" --series "Mirrorvale" --length short-novel')


def test_cli_length_refused_for_a_bundle(complete, capsys):
    with pytest.raises(SystemExit):
        run(complete.root, "--length", "short-novel")
    assert "plain brief" in capsys.readouterr().err
