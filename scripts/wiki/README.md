# Wiki generator

Rebuilds `WIKI.html` at the repo root from the repo's current contents.

Run from the repo root:

    python3 scripts/wiki/gen_html.py .

- `rules.py` holds the folder descriptions and the rules for which docs are linked (story files, bibles, agent prompts, anything under an `archive/` folder and `working/` are left out).
- `gen_html.py` writes `WIKI.html`.
- `kinds.py` builds each folder's "Contains" list.
