# Middle Watch wiki

Map of the repo: every top-level folder with a short description and its subfolders, plus links to the documentation (design docs, plans, research, references, runbooks).

Left out: story files, series bibles, agent prompts, archived docs and the working folder. 58 docs linked. Links are relative to the repo root. Folders marked *local only* are gitignored, so their links work in a local checkout but not on the remote.

## Folders

- [ambience_pipeline/](#ambience_pipeline)
- [assets/](#assets)
- [auditions/](#auditions) (local only)
- [bibles/](#bibles)
- [brand/](#brand)
- [casting/](#casting)
- [docs/](#docs)
- [ledger/](#ledger)
- [novella_pipeline/](#novella_pipeline)
- [runs/](#runs) (local only)
- [scripts/](#scripts)
- [site/](#site)
- [stories/](#stories)
- [story_pipeline/](#story_pipeline)
- [tests/](#tests)

## Root files

- [CLAUDE.md](CLAUDE.md)
- [README.md](README.md)
- [WHERE-THINGS-GO-bundle-2026-08-27.md](WHERE-THINGS-GO-bundle-2026-08-27.md)
- [WHERE-THINGS-GO-files1-2026-08-27.md](WHERE-THINGS-GO-files1-2026-08-27.md)
- [app-monetization-notes.md](app-monetization-notes.md)
- [clean-up.md](clean-up.md)

## ambience_pipeline

Code for the ambience pipeline: long-form soundscapes. Procedural synth recipes, the streamed mix with a loudness gate, bundling and the CLI.

**Contains:** Python files (13) · agent prompts (1)

**Subfolders**

- `prompts/`
- `synth/`
- `tests/`

**Docs**

- none

## assets

Generated media shared across projects. `sfx_cache/` holds generated sound effects keyed by prompt hash (gitignored, back it up outside git).

**Contains:** nothing yet

**Subfolders**

- `sfx_cache/`

**Docs**

- none

## auditions

Local audio auditions: synth layers and TTS voice checks. Gitignored, local only.

**Contains:** audio files (13)

**Subfolders**

- none

**Docs**

- none

## bibles

Series canon: each series bible, its draft, changelog and notes, plus shared cast portraits. Resolves against the working directory.

**Contains:** images (5) · bible changelogs (2) · series bibles (2) · bible drafts (2) · bible notes (1)

**Subfolders**

- `amberlight/`
- `broken-edges/`
- `north-star/`

**Docs**

- none

## brand

Brand reference, not code: launch checklist, merch reference, messaging guide and the icon.

**Contains:** images (6) · docs (3) · HTML pages (1)

**Subfolders**

- `icon/`

**Docs**

- [launch-checklist.md](brand/launch-checklist.md)
- [merch-reference.md](brand/merch-reference.md)
- [messaging.md](brand/messaging.md)

## casting

Casting workspace (currently empty).

**Contains:** nothing yet

**Subfolders**

- none

**Docs**

- none

## docs

Documentation for each pipeline and for side projects. `docs/story/index.md` and `docs/ambience/index.md` are the pipeline wikis.

**Contains:** docs (44)

**Subfolders**

- `ambience/`
- `devlog/`
- `novella/`
- `side-ventures/`
- `story/`

**Docs**

- [ambience/calibration.md](docs/ambience/calibration.md)
- [ambience/index.md](docs/ambience/index.md)
- [ambience/music.md](docs/ambience/music.md)
- [ambience/pipeline-design.md](docs/ambience/pipeline-design.md)
- [ambience/pipeline-session-2026-11-14.md](docs/ambience/pipeline-session-2026-11-14.md)
- [ambience/review-ui-plan-2026-11-24.md](docs/ambience/review-ui-plan-2026-11-24.md)
- [ambience/synth.md](docs/ambience/synth.md)
- [devlog/devlog-ideas-2026-11-14.md](docs/devlog/devlog-ideas-2026-11-14.md)
- [devlog/season-1-plan-2026-12-03.md](docs/devlog/season-1-plan-2026-12-03.md)
- [novella/fiction-side-income-plan.md](docs/novella/fiction-side-income-plan.md)
- [novella/plan-2026-11-24.md](docs/novella/plan-2026-11-24.md)
- [novella/story-workflow-ui-plan.md](docs/novella/story-workflow-ui-plan.md)
- [side-ventures/game-ideas-2026-12-04.md](docs/side-ventures/game-ideas-2026-12-04.md)
- [side-ventures/review-ui-product-ideas-2026-12-04.md](docs/side-ventures/review-ui-product-ideas-2026-12-04.md)
- [side-ventures/script-first-ebook-outline-2026-12-04.md](docs/side-ventures/script-first-ebook-outline-2026-12-04.md)
- [side-ventures/upwork-research-2026-12-04.md](docs/side-ventures/upwork-research-2026-12-04.md)
- [story/amberlight-review-2026-11-10.md](docs/story/amberlight-review-2026-11-10.md)
- [story/architecture.md](docs/story/architecture.md)
- [story/aws.md](docs/story/aws.md)
- [story/bible-format.md](docs/story/bible-format.md)
- [story/bible-promote-checklist.md](docs/story/bible-promote-checklist.md)
- [story/bible-promote-ui-plan-2026-11-19.md](docs/story/bible-promote-ui-plan-2026-11-19.md)
- [story/bible-template-plan-2026-11-14.md](docs/story/bible-template-plan-2026-11-14.md)
- [story/bibles.md](docs/story/bibles.md)
- [story/boundaries.md](docs/story/boundaries.md)
- [story/calibration.md](docs/story/calibration.md)
- [story/casting.md](docs/story/casting.md)
- [story/continuity.md](docs/story/continuity.md)
- [story/cost.md](docs/story/cost.md)
- [story/deploy.md](docs/story/deploy.md)
- [story/elevenlabs-api-key-permissions-2026-11-14.md](docs/story/elevenlabs-api-key-permissions-2026-11-14.md)
- [story/ideation.md](docs/story/ideation.md)
- [story/index.md](docs/story/index.md)
- [story/narration.md](docs/story/narration.md)
- [story/quick-reference.md](docs/story/quick-reference.md)
- [story/review-ui-handoff-2026-09-13.md](docs/story/review-ui-handoff-2026-09-13.md)
- [story/review-ui-roadmap.md](docs/story/review-ui-roadmap.md)
- [story/review-ui.md](docs/story/review-ui.md)
- [story/running.md](docs/story/running.md)
- [story/setup.md](docs/story/setup.md)
- [story/solo-narration-runbook.md](docs/story/solo-narration-runbook.md)
- [story/style.md](docs/story/style.md)
- [story/troubleshooting.md](docs/story/troubleshooting.md)
- [story/voices.md](docs/story/voices.md)

## ledger

Shared spend and revenue for both pipelines: per-call API costs, YouTube revenue import, break-even reports.

**Contains:** Python files (6) · docs (1) · JSON files (1) · CSV files (1)

**Subfolders**

- none

**Docs**

- [README.md](ledger/README.md)

## novella_pipeline

Kindle novella pipeline: chapter stages, numbered drafts, writer and editor prompts.

**Contains:** Python files (10) · agent prompts (3)

**Subfolders**

- `prompts/`

**Docs**

- none

## runs

Review UI job state: one folder per run with its stage log and meta.json. Gitignored, local to the machine that ran the stage. *Local only.*

**Contains:** job logs (23) · JSON files (23)

**Subfolders**

- `_casting-amberlight/`
- `the-cracked-beam/`
- `the-oakmere-will/`

**Docs**

- none

## scripts

Operations: deploy, backup and review-server scripts, asset sync, casting auditions and the review app launcher.

**Contains:** files with no extension (mostly scripts) (10) · Python files (6) · systemd units (5) · shell scripts (2) · JSON files (1) · Automator workflows (1) · macOS config files (1) · icon files (1) · .car files (1) · macOS localisation files (1) · docs (1)

**Subfolders**

- `deploy/`
- `review.app/`
- `wiki/`

**Docs**

- [wiki/README.md](scripts/wiki/README.md)

## site

The middlewatch.co landing page (one file, no build step) and the landing-page design options and briefs.

**Contains:** HTML pages (9) · docs (3) · JSON files (1)

**Subfolders**

- `landing-options/`

**Docs**

- [landing-options/README.md](site/landing-options/README.md)
- [landing-options/briefs/round1-brief.md](site/landing-options/briefs/round1-brief.md)
- [landing-options/briefs/round2-brief.md](site/landing-options/briefs/round2-brief.md)

## stories

Story bundles by series: each story's outline, chapters, ideator questions and revision notes. Text is tracked as approval history; audio, images and video are gitignored.

**Contains:** JSON files (281) · images (77) · audio files (53) · chapter drafts (39) · story outlines (10) · revision notes (6) · ideator Q&A logs (3) · subtitle files (2) · video files (2) · casting notes (1) · HTML pages (1)

**Subfolders**

- `amberlight/`
- `broken-edges/`

**Docs**

- none

## story_pipeline

Code for the story pipeline: agents, prompts (house, genres, ideator, writer, editor, designer) and the review UI.

**Contains:** Python files (34) · agent prompts (12) · HTML pages (5) · images (5) · stylesheets (1) · JavaScript files (1)

**Subfolders**

- `agents/`
- `prompts/`
- `review/`
- `tests/`

**Docs**

- none

## tests

Test suite, one folder per area: agents, ambience, bibles, deploy, ledger, novella, pipeline, review.

**Contains:** Python files (86)

**Subfolders**

- `agents/`
- `ambience/`
- `ambience_pipeline/`
- `bibles/`
- `deploy/`
- `ledger/`
- `novella/`
- `pipeline/`
- `review/`

**Docs**

- none
