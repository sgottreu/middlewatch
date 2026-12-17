# Committed briefs

One Markdown file per story brief, filled in during a voice chat and committed
here through a PR. The Briefs page (`/briefs`) lists them and imports one into its
form. Nothing writes to this folder but a PR: the review server only reads it, and
`mw-commit-stories` doesn't commit it. Briefs saved from the page go to
`audio-briefs/` (audio stories) or into a novella's bundle under `novellas/`.

## The format

`briefs/<slug>.md`: a YAML header, then the brief in its template's own shape.

```markdown
---
form: novella          # novella | audio
length: short-novel    # novella only: novella | short-novel
bible: amberlight      # novella only, optional: the series bible
created: 2026-12-17    # the day it was written, YYYY-MM-DD
source: voice chat     # optional
---
# Mirrorvale: Story Brief

## Premise

A glassmaker's apprentice finds a mirror that shows tomorrow.

## Genre

## Promise to the Reader
...
```

- **The file name is the slug**: lowercase letters, digits and hyphens. A novella
  created from the brief gets the same slug, which is how the page knows it was
  imported. An audio brief counts as imported once `audio-briefs/<slug>.md` exists.
- **`form`** is required. The parser uses it rather than guessing.
- **`length`** is required for a novella and not allowed for an audio brief, whose
  length is its `## Length` section (as is its bible, in `## Series Bible`).
- **`created`** is required. **`bible`** and **`source`** are optional; no other keys.
- **The body** has every section of the template, in order: the novella's from
  `novella_pipeline/bundle.py` `BRIEF_SECTIONS`, the audio story's from
  `story_pipeline/brief.py`. Empty sections are allowed (Scott fills them in on
  the page). Headings the template doesn't have are kept and shown apart.

## Commands (free, from the repo root)

```bash
# The template for a voice session to fill in: plain text, one section at a time.
python3 -m novella_pipeline.cli parse-brief --voice-template novella
python3 -m novella_pipeline.cli parse-brief --voice-template audio

# Check a brief before committing it. Exits 1 if the header or file name is
# wrong; lists the empty sections, and for a novella, check's findings.
python3 -m novella_pipeline.cli parse-brief --check briefs/<slug>.md
```

The skill that commits a brief writes the file, runs `--check`, and on a pass
commits it on a branch and opens a PR.
