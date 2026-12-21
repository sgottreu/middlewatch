# Novellas in middlewatch — plan (2026-11-24)

Kindle novellas move out of the `kindle-novellas` FastAPI app and into this
repo as a third pipeline, beside `story_pipeline` and `ambience_pipeline`, with
its own page in the review UI. The ambience page is planned separately in
[docs/ambience/review-ui.md](../ambience/review-ui.md).

## Decisions

- **No FastAPI.** The novella UI is a page in the existing review server
  (`story_pipeline/review/`), so it gets the same sign-in, phone layout and job
  runner. The kindle repo becomes an archive once its work is imported.
- **Namespaces.** Novellas live in `novellas/<series>/<slug>/`, never under
  `stories/` (`bundle_roots` globs `stories/*/*/manifest.json` and would pick
  them up). Jobs run under `runs/novella-<slug>/`. Ledger rows carry
  `pipeline="novella"`. Ambience is the same shape: `ambience/<slug>/`,
  `runs/ambience-<slug>/`, `pipeline="ambience"`.
- **Bibles are read in place** with `bibles.load()`. Development and tests use
  **amberlight** (already promoted). Drafts are not promoted until Scott says
  so; wiring a draft bible in is deferred until then.
- **Tests use fake bibles** (`sample_draft` / `broken_draft` fixtures in
  `tests/conftest.py`). No test reads the in-progress broken-edges or
  north-star drafts.
- **No git from the server.** Versioning is numbered drafts
  (`drafts/04.2.md` + `04.2.review.json`), as stories do; `mw-commit-stories`
  is extended to cover `novellas/`. Kindle's commit-per-step is dropped.

## Package: `novella_pipeline/`

| From kindle `storyflow/` | Becomes |
|---|---|
| `workflow.py` (stages, redraft rule, send back) | `bundle.py` stages `outline → draft → author_edit → review → approve` (`export` later) |
| `store.py` + `status.json` | Bundle-style `manifest.json`, pinned fields, `ledger_story()` |
| `prompts.py`, `parsing.py` | ported; the bible block comes from `Bible.prompt_block()` |
| `agents/draft-writer.md`, `editor.md` | `novella_pipeline/prompts/`, built from `house.md`, `ai-tells.md`, `boundaries.md`, `authors/scott-voice.md`, `genres/*.md` |
| `agents.py` | deleted; everything goes through `story_pipeline.llm` |
| `gitops.py`, `canon_sources.py` | dropped |

Kindle's approve bug (writes before checking the bible exists,
`store.py:282`) is fixed in the port: validate everything, then write.

## CLI and jobs

`python3 -m novella_pipeline.cli outline|draft|review <bundle> [--chapter N]`,
launched from `review/novella_api.py` through
`runner.start_command("novella-<slug>", …)`. The CLI writes model text to the
job log as it streams, so the existing 1.5 s log poll shows the chapter forming.

## Page: `review/novellas.html`

- **Board:** series → novellas → chapters with stage.
- **Chapter:** beats → draft → author edit (textarea, saved via
  `POST /api/novella/<slug>/chapter/<n>`) → review (editor notes beside
  `lint.py` AI-tell findings) → approve. Keep the prompt preview.
- **Canon:** the bible, read-only; approved new details go to the bible's
  changelog via `bible_api`.

Shared `review/common.css` + `common.js` (tabs, job polling, log pane) are
pulled out first so the ambience and novella pages don't copy `app.html`.

## Novella-specific agents

- Outliner: 10–16 chapters, 25–40k words, own validator (`_validate_outline`'s
  4–9 chapters and ~500-word chapters don't apply).
- Writer/editor: Markdown prose, 2.5–4k words per chapter, no speaker segments
  or WPM.
- "Expand to novella": seed from an existing story's `outline.json`, cast and
  beats.
- Optional `novella:` frontmatter block (series arc, book order, POV/tense,
  word target, timeline, voice notes) — allowed by `validate()`, ignored by the
  story pipeline. Built in issue #11: the novella agents get it with the series
  bible, the brief winning; `word_target` is a new book's default target.
  `docs/story/bible-format.md` documents it.

## Order

1. ~~Safety-net tests for both repos~~ (done: middlewatch `tests/`, kindle `tests/`).
2. ~~Fix bugs the refactor builds on~~ (done: `config.load` deep copy,
   `bibles._parse` fence, `cli all` force, `casting.find` raises).
3. ~~Shared library: streaming option in `llm.py`; text agents record spend
   (manifest + ledger)~~ (done: `llm` `on_text`, `story_pipeline/spend.py`).
4. ~~`review/common.css` / `common.js`; recovery guard for non-story jobs~~
   (done: served from `server.ASSETS`; `MW.api/toast/armed/nav/jobPanel`;
   `runner.start_command(pipeline=…)` + `server.RELEASERS`). New pages register
   a releaser and add themselves to `MW.PAGES` when their route exists.
5. ~~In parallel: ambience mixer → bundle/CLI → page; novella bundle/CLI → page~~
   (done 2026-11-25; pages plug in through `server.PLUGINS`).
6. ~~Ambience concept agent and story-tied mode; novella outliner and "Expand to
   novella"~~ (done 2026-11-25; the `novella:` frontmatter block followed in
   issue #11).
7. ~~Import kindle's work; archive the kindle repo~~ (done 2026-11-25). There was
   no Broken Edges novella work to import: kindle held only the 2026-11-09 copy
   of the bible, which the middlewatch draft supersedes, and no stories. Its
   two planning docs moved here (`fiction-side-income-plan.md`,
   `story-workflow-ui-plan.md`); its prompts were already adapted into
   `novella_pipeline/prompts/`. The kindle repo is marked archived in its
   README.

## What was built (step 5, novella half, 2026-11-25)

**Package `novella_pipeline/`.** `workflow.py` and `parsing.py` are kindle's,
ported unchanged (same stages, redraft only from Outlined/Drafted, send back to
any earlier stage, Markdown-heading replies). `bundle.py` keeps a book at
`novellas/<series>/<slug>/`:

```
manifest.json            pipeline "novella", slug, pinned title/series/genre/bible/target_words,
                         chapters [{n, title, target_words, stage}], spend
brief.md  outline.md     written by Scott
chapters/NN/beats.md     summary.md (approved)   details.md (approved new details)
drafts/NN.V.md           writer's draft V, never edited
drafts/NN.V.writer.json  its summary, new details, flags, model, note
drafts/NN.V.edit.md      Scott's edit of V (the working text; falls back to the draft)
drafts/NN.V.review.json  editor sections + raw reply + lint findings for that edit
```

A redraft is V+1, so sending a chapter back and redrafting keeps the old draft
and edit. `prompts.py` builds the system prompt from
`novella_pipeline/prompts/{writer,editor}.md` (adapted from kindle's agents) with
`house.md`, `boundaries.md`, `ai-tells.md`, `authors/scott-voice.md` and the genre
guide substituted in, and `{structure}` replaced by a novella length block (10–16
chapters, 2.5–4k words, no WPM). The user message is kindle's shape: bible
(`Bible.prompt_block()`, read in place), brief, outline, earlier summaries,
the chapter tag. `stages.py` calls `story_pipeline.llm.complete` with
`models.novella_writer` / `novella_editor` (both `claude-opus-5`, priced) and
records spend with `spend.record_llm` (ledger `pipeline="novella"`, stages
`draft` / `review`). `lint_md.py` runs `lint.lint_chapter` over the Markdown
(one segment per paragraph, `* * *` as a break) and the findings are stored
with the review.

**CLI.** `python3 -m novella_pipeline.cli new | beats | draft | review | approve |
send-back | status | check` (`check`: see *Brief checker* below). `<bundle>` is a path or a slug. `draft`/`review` stream the
reply to stdout and emit `::progress` start/done markers under `MW_PROGRESS`.

**Page.** `/novellas` (`review/novellas.html`, common.css/js) with the plugin
`review/novella_api.py`: Board, Book (chapters, brief, outline), Chapter
(beats → draft with prompt preview and note → author edit → review with editor
notes beside lint findings → approve with summary and picked new details,
send back, versions), Canon (prompt block + changelog, read-only). Jobs run as
`runs/novella-<slug>/` via `runner.start_command(..., pipeline="novella")`.
Add `["Novellas", "/novellas"]` to `MW.PAGES` in common.js to show the tab.

**Departures from kindle.**

- Approve validates everything (stage, summary, bible exists) before writing.
  New details go to the bible's **changelog** (`kind` novella), never the
  bible body — kindle appended a "Story Additions" section to `bible.md`.
- No git commit per step; numbered versions instead.
- No prompt caching: `llm.complete` sends one plain-text user turn, so kindle's
  `cache_control` on the canon block is gone. Worth adding to `llm.py` if
  per-chapter input cost matters.
- No server-side model fallback (kindle's beta `fallbacks`), and no
  "regenerate summary" call: the approve form starts from the writer's summary.
- Chapters are added by hand (CLI `beats` or the page) until the outliner
  (step 6) exists.
- `house.md` is written for narration; the novella prompts say to read
  "listener" as "reader" and that the novella file wins on form. The linter's
  narration rules (long sentences, clause chains, break anchoring) still run as
  warnings.

**Not done here:** outliner, "Expand to novella", the `novella:` frontmatter
block (step 6); `mw-commit-stories` does not yet cover `novellas/`; `MW.PAGES`.

## What was built (step 6, novella half, 2026-11-25)

**Outliner** (`novella_pipeline/outliner.py`, `prompts/outliner.md`). One
`llm.complete_json` call with `models.novella_outliner`. The user message is the
bible (`Bible.prompt_block(ideator=True)`, so Story Ideas reach it, as they
reach the story ideator and nothing else), `brief.md`, `outline.md` as notes when
it holds more than headings, an optional author note, and the pinned
`target_words`. Its own validator: 10–16 chapters; each with a title, a
whole-number target of 1,500–6,000 words and at least 3 non-empty beats;
targets summing to within 10% of the pinned target; title and logline present;
every cast member named with a role; a name marked recurring must be a bible
name or alias written exactly (a bible name in other capitalisation is drift;
a bible name not marked recurring is marked). All problems are collected and
sent back once; a second failure raises `OutlineError` listing them, writes
nothing to the book, and keeps the reply in `outlines/rejected.json`. Each call
is recorded (`spend.record_llm`, stage `outline`, notes `attempt N`). An
unparseable reply is retried too, but its tokens are not recorded:
`complete_json` raises before returning usage.

A valid outline is rendered to `outline.md` (Markdown, for Scott to edit) and
kept as `outlines/VV.md` + `VV.json` (the structured reply, model, note). If
`outline.md` held anything not already kept (his edits, or the hand-written
outline), it is saved as its own version first (`source: edited`), so a run
never loses text. Chapters are created or updated through `save_plan` (title,
target, beats as `- ` bullets, `POV: …` first when given). A chapter past
Outlined is **skipped and reported**; chapters beyond the new outline's count
are left alone and reported as `extra`. `manifest.outline_version` names the
current one.

**Expand to novella** (`novella_pipeline/expand.py`). Free. Reads a story
bundle's `manifest.json` + `outline.json` directly (not `Bundle.open`, which
creates folders), creates `novellas/<series>/<story-slug>/` with the story's
bible and genre pinned, series defaulting to the bible's, and writes `brief.md`
with the same sections as the blank brief `new` writes (`BRIEF_SECTIONS` in
`bundle.py`): premise (logline), genre/subgenre and tropes, promise to the
reader, cast with role, age, station, want and voice, setting and intended
ending, then every chapter's beats under *Source Story Beats*. Central conflict
and stakes, world rules, tone, point of view and open questions are left for
Scott, holding only their guidance note. Guidance notes are HTML comments: they
don't count as body for the outliner's "Write the brief first" check, and
they are stripped before the brief reaches any agent, as is the whole
*Author's Notes* section (`bundle.agent_brief`). `manifest.source_story` records
path, arc, slug, title and length. The story is never written.

**CLI.** `expand stories/<arc>/<slug> [--series --title --slug --target-words]`
and `outline <bundle> [--note | --note-file]` (streams; `::progress`
start/retry/done; prints written, skipped and extra chapters).

**Page.** Book view: *Run outliner* with a note (armed, "Confirm — paid call"),
job `novella-<slug>` kind `outline`, and outline versions (view any).
Board: *Expand a story into a novella* with a story picker. Routes:
`GET /api/novella/stories`, `POST /api/novella/expand` (`{story: "arc/slug"}`,
only a listed story), `POST /api/novella/<slug>/run-outline`,
`GET /api/novella/<slug>/outlines[?v=N]`. A novella slugged `stories` or
`expand` would be shadowed, as `new` already is.

**Still not done:** the `novella:` frontmatter block (waits for a promoted
bible); `mw-commit-stories` covering `novellas/`; step 7.

## Brief checker (issue #13, 2026-12-16)

```bash
python3 -m novella_pipeline.cli check <bundle>     # free; exits 1 when anything blocks
python3 -m novella_pipeline.cli check docs/novella/kindle-story-ideas-2026-12-09.md --section Mirrorvale
python3 -m novella_pipeline.cli check idea.md --bible glass
```

`novella_pipeline/check.py` reads the bundle and reports what is still missing,
in two groups, errors before warnings, each with a `→` fix line, as
`bible check` prints. It calls no model and writes nothing.

- **Before a bible can be created.** If the pinned bible exists, there is
  nothing to do. If it is only a draft, it shows what `bible missing` says
  the draft lacks: blocking items as errors, recommended ones as warnings.
  With no bible, it builds a draft from the brief in a temporary folder (series,
  genre, Premise, the main characters marked recurring, or all of them if none
  is, Setting, World Rules) and runs the same report, so `bibles.validate`
  decides what is fatal. Then it lists each part `bible new --example`
  scaffolds that the brief has nothing for.
- **Before the writer can start.**
  - The pinned bible must exist and pass `bible check`. An unpromoted draft
    counts as missing, and the checker never promotes it.
  - brief.md must have Premise, Genre, Main Characters, Setting, Tone, Point of
    View and Tense, and Intended Ending filled in (errors). The other sections
    give warnings when empty, except Open Questions.
  - The chapters (manifest plus each `beats.md`) must pass
    `outliner.validate`: 10–16 chapters of 1,500–6,000 words, at least 3
    beats each, summing to within 10% of the pinned target, numbered 1 to N.
  - Chapter 1 must have beats.
  - Any "N to M chapters" or "N words" in the brief must fit the outliner's
    limits (errors). A word range that disagrees with the pinned target is a
    warning.

**A plain Markdown brief** (an idea before `cli new`) gets the same two
groups. `--section NAME` takes one book's heading out of a larger file, up to
the next heading at its level. `--bible NAME` names the bible it would use, as
`--bible` does for `cli new`. Sections may be at any heading level below the
title. Cast, Ending, Point of View, Conflict and Promise are accepted for the
template's own headings, and so are "The world's magic", Magic, Magic System and
"How magic works" for World Rules (`SECTION_ALIASES` has the full list; the
template's own heading wins when both are there). The cast may be a
`| Name | Role |` table. If the
brief has no Genre section, the genre comes from an installed genre named in
its opening lines ("a cozy fantasy novel"). With no bundle, the outline,
chapter 1 and pinned-target checks become one error saying how to create it.

The limits are the book's own (*Book length* below). A plain brief is
checked as a novella unless `--length` says otherwise. When a brief asks for
more chapters or words than its length allows and the other length fits,
the fix line names it.

## Brief parser (issue #23, 2026-12-17)

`python3 -m novella_pipeline.cli parse-brief FILE [--section NAME]
[--form novella|audio] [--render | --json]` is free. It reads a brief in any
shape, guesses whether it is a novella or an audio story, and sorts it into
that template: novella `BRIEF_SECTIONS`, or the audio one in
`story_pipeline/brief.py`. The code is `novella_pipeline/brief_parse.py`.

- **The guess.**
  - Novella clues: a word count of 10,000 or more, a number of chapters,
    "novel", "novella", "Kindle".
  - Audio clues: minutes, "narration" or "narrated", "episode", "audio", a
    Length of 15 or 30.
  - More distinct clues wins, and the result names them ("Guessed novella:
    '50,000 to 60,000 words', '15 to 20 chapters', 'novel'").
  - No clues, or a tie, gives "Couldn't tell novella from audio story", with
    no form. `--form` skips the guess.
  - "narrator" is not a clue ("an unreliable narrator"), and neither is a bare
    "chapters" heading.
- **The sort.**
  - Headings match as `check` matches them.
  - `brief_sections`, `section`, `find_section`, `SECTION_ALIASES` and the
    genre and length rules now live in `novella_pipeline/brief_text.py`, which
    `check` imports.
  - Genre comes from the prose when there is no Genre section, by `check`'s
    rule. An audio brief's Length comes from "a 30-minute story".
  - Text under any other heading is returned as unplaced, with its heading,
    and the text before the first heading as the intro.
- **Output.**
  - The default is a report: filled, empty and unplaced sections.
  - `--render` prints the brief in its template's shape, intro under the
    title and unplaced sections after the template's.
  - `--json` prints the whole result for the review page (issue #24).

## Brief page (issue #24, 2026-12-17)

The **Briefs** tab of the review UI is `/briefs`: `story_pipeline/review/briefs.html`
and `brief_api.py`, a plugin like `/novellas`.

1. **Paste.** Paste a brief in any shape, optionally naming one book's section
   (as `check --section`). A book's section pasted whole, with its own `##`
   heading, is read as that book: the heading becomes the title.
2. **Guess.** `brief_parse` guesses the form and the page shows its clues,
   with a Novella / Audio story switch. "Couldn't tell" waits for a pick, and
   switching re-sorts the pasted text into the other template.
3. **Fill in.** One field per section, each with its guidance note, and empty
   ones highlighted. Unplaced text is listed apart and can be added to a
   section.
4. **Check.** A novella gets `check`'s findings, with the length the brief asks
   for preselected (Mirrorvale: short novel). An audio story gets its empty
   sections and any genre, subgenre, length or bible `new --brief` would
   refuse, in the flag's own words. The findings rerun as you edit.
5. **Save.** Nothing is written until you press Save.
   - **Novella:** created with `Bundle.create`, with the brief as `brief.md`.
     The page links to it on `/novellas`.
   - **Audio story:** written to `audio-briefs/<name>.md` (`audio_briefs_dir`), never
     under `stories/`. The page shows the `new --brief` command. **Run the ideator**
     is the page's one paid action: it is armed ("Confirm — paid call") and
     runs as a job (`brief-<name>`).

## Sorting unplaced text (issue #25, 2026-12-17)

An optional paid step on the Briefs page: a model suggests where a brief's
unplaced text goes. The code is `novella_pipeline/brief_sort.py`.

- **When.** The page offers **Sort it with the model** only when there is
  unplaced text and at least one empty section. The button is armed ("Confirm —
  paid call") and the sort runs as a job (`brief-sort-<slug>`, stage `sort`):
  `python3 -m novella_pipeline.cli sort-brief REQUEST.json --out SUGGESTIONS.json`.
  The request and suggestions files live in `runs/brief-sort-<slug>/`.
- **The call.** One `complete_json` call with `models.brief_sorter`
  (Sonnet), max 8,000 tokens. It sends the form, the template's sections with
  their guidance and current text, and the numbered unplaced blocks. The model
  is told to move Scott's words, never write new ones, and never replace a
  section's text.
- **The check.** `vet` rejects any piece that isn't found in the unplaced
  text (whitespace and list marks don't count, words and punctuation do), or
  that names no template section. Rejected pieces are shown apart and can't be
  accepted.
- **Review.** Each suggestion can be accepted or rejected, and nothing reaches
  the form until it is accepted. Accepting (`POST /api/brief/sort/<slug>/accept`,
  free) vets the piece again, adds it after whatever the section holds (never
  replacing it), and takes it off its unplaced block. Pieces left unaccepted
  stay unplaced.
- **Spend.** Kept apart from story and novella spend, as Scott chose: a
  `brief` pipeline in `ledger.PIPELINES`. Recorded with `spend.record_llm`
  against `BriefSpend`, because a brief has no manifest yet: stage
  `brief_sort`, the slug and title the book or story will get, and the form in
  the notes ("novella brief" / "audio brief"). Token counts also go into the
  suggestions file.

## Briefs from voice (issue #26, 2026-12-17)

Briefs filled in by voice are committed through a PR, one per file, and the
Briefs page imports them. `briefs/README.md` is the reference for the format;
the code is `novella_pipeline/brief_file.py`.

- **Folders.**
  - `briefs/`: committed briefs only. A PR is the only writer. The server reads
    it and `mw-commit-stories` leaves it alone.
  - `audio-briefs/`: audio briefs saved from the page (`audio_briefs_dir`;
    named `briefs_dir` until #37, and pointed at `briefs/` in #24).
    `mw-commit-stories` commits it, beside `stories/` and `novellas/`.
- **Format.** `briefs/<slug>.md`: a YAML header (`form`, `created`; `length`
  for a novella; optional `bible` for a novella and `source`), then the brief
  in `brief_parse.render`'s shape. Empty sections are allowed. The parser reads
  `form` from the header instead of guessing, in `parse-brief` and on the page,
  pasted or imported.
- **Commands** (free):
  - `parse-brief --voice-template novella|audio` prints the template as plain
    text for a voice session: no tables, comments or Markdown marks; one section
    at a time, each guidance note as the thing to ask about; the installed
    genres, lengths and bibles; and the committed format to write at the end.
    It is built from the same section lists as the parser, and the tests check
    its closing skeleton passes `--check`.
  - `parse-brief --check FILE` exits 1 on a bad file name or header and lists
    the empty sections. For a novella it adds `check`'s findings, which don't
    fail it.
- **Page.** A Committed briefs list (title, form, length, date, imported) with
  Import, which opens the brief in the same form, under the header's form, length
  and bible. Imported means a novella bundle with the slug exists, or
  `audio-briefs/<slug>.md` does. Saving an imported novella passes the slug,
  so the bundle gets it.
- **The skill** that commits a brief (outside this repo) writes the file, runs
  `--check`, and on a pass commits on a branch and opens a PR.

## Book length (issue #14, 2026-12-16)

```bash
python3 -m novella_pipeline.cli new --title "Mirrorvale" --series "Mirrorvale" --length short-novel
python3 -m novella_pipeline.cli expand stories/<arc>/<slug> --length short-novel
```

Each book has a length, chosen with `--length` on `new` and `expand` and
pinned in manifest.json as `pinned.length`, as a story pins its `--length` as
`length_min`. `status` shows it.

| `--length` | Chapters | Book | Default target | Chapter size the writer is told |
|---|---|---|---|---|
| `novella` (default) | 10–16 | 25,000–40,000 words | 30,000 | 2,500–4,000 |
| `short-novel` | 15–20 | 50,000–60,000 words | 55,000 | 2,500–4,000 |

`novella_pipeline/lengths.py` holds these numbers in one place, as `LENGTHS`
in `story_pipeline/agents/text.py` does for stories. They are read by:
- the outliner's validator (chapter count; each chapter 1,500–6,000 words;
  the sum within 10% of the pinned target);
- its prompt ("Outline this short novel: 15 to 20 chapters…");
- `prompts.structure_block`, which goes into the outliner, writer and editor
  system prompts. Those prompts also name the book ("a short novel for
  Kindle");
- `check`.

`--target-words` defaults to the length's default target. A target outside
the length's range is allowed: `new` and `expand` print a note, and `check`
gives a warning.

A bundle made before this has no `pinned.length` and is a novella: same
limits, same prompts, and its manifest is not rewritten. The `/novellas` page
still creates novellas. Its board rows now include `length`, but its forms
don't offer the choice yet.

## Known bugs

All fixed (2026-11-25): the whitespace-only segment that became a scene break,
`.jpeg`/`.webp` portraits never found again, the scaffold's unescaped quote,
and the blank `?v4=`/`?cast=` flags in middlewatch; in kindle, the approve
half-write, the 500s that should be 404s, and `/canon` on a repo with no
commits. Neither suite has any `xfail` left.
