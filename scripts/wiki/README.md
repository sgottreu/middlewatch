# Wiki generator

Rebuilds `WIKI.md` and `WIKI.html` at the repo root from the repo's current contents.

Run from the repo root:

    python3 scripts/wiki/gen.py .
    python3 scripts/wiki/gen_html.py .

- `gen.py` writes `WIKI.md` and holds the folder descriptions and the rules for which docs are linked (story files, bibles, agent prompts, anything under an `archive/` folder and `working/` are left out).
- `gen_html.py` writes `WIKI.html` from the same rules.
- `kinds.py` builds each folder's "Contains" line.
