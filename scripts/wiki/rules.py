"""Shared rules for the wiki: folder descriptions and which docs get linked.

Imported by gen_html.py; writes nothing itself."""
import os, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kinds import kinds
from collections import defaultdict
root = sys.argv[1]
os.chdir(root)
skip_dirs = {'.git', '.venv', 'venv', 'node_modules', '__pycache__', '.pytest_cache'}
desc = {
 'ambience_pipeline': 'Code for the ambience pipeline: long-form soundscapes. Procedural synth recipes, the streamed mix with a loudness gate, bundling and the CLI.',
 'assets': 'Generated media shared across projects. `sfx_cache/` holds generated sound effects keyed by prompt hash (gitignored, back it up outside git).',
 'auditions': 'Local audio auditions: synth layers and TTS voice checks. Gitignored, local only.',
 'bibles': 'Series canon: each series bible, its draft, changelog and notes, plus shared cast portraits. Resolves against the working directory.',
 'brand': 'Brand reference, not code: launch checklist, merch reference, messaging guide and the icon.',
 'casting': 'Casting workspace (currently empty).',
 'docs': 'Documentation for each pipeline and for side projects. `docs/story/index.md` and `docs/ambience/index.md` are the pipeline wikis; `docs/ops/` covers the Lightsail agent server.',
 'ledger': 'Shared spend and revenue for both pipelines: per-call API costs, YouTube revenue import, break-even reports.',
 'novella_pipeline': 'Kindle novella pipeline: chapter stages, numbered drafts, writer and editor prompts.',
 'runs': 'Review UI job state: one folder per run with its stage log and meta.json. Gitignored, local to the machine that ran the stage.',
 'scripts': 'Operations: deploy, backup and review-server scripts, asset sync, casting auditions and the review app launcher.',
 'site': 'The middlewatch.co landing page (one file, no build step) and the landing-page design options and briefs.',
 'stories': 'Story bundles by series: each story\'s outline, chapters, ideator questions and revision notes. Text is tracked as approval history; audio, images and video are gitignored.',
 'story_pipeline': 'Code for the story pipeline: agents, prompts (house, genres, ideator, writer, editor, designer) and the review UI.',
 'tests': 'Test suite, one folder per area: agents, ambience, bibles, deploy, ledger, novella, pipeline, review.',
 'working': 'Scratch and handoff bundles from earlier sessions, plus revision notes. Gitignored, local only.',
}
ignored = set()
for d in desc:
    if subprocess.run(['git','check-ignore','-q',d]).returncode == 0:
        ignored.add(d)
mds = []
for dp, dns, fns in os.walk('.'):
    dns[:] = sorted(d for d in dns if d not in skip_dirs)
    for f in fns:
        if f.endswith('.md'):
            p = os.path.relpath(os.path.join(dp, f))
            mds.append(p)
def is_doc(p):
    if p.startswith(('stories/', 'bibles/', 'working/')):
        return False
    if '/prompts/' in p:
        return False
    if 'archive' in p.split('/')[:-1]:
        return False
    return True
mds = sorted(p for p in mds if is_doc(p))
top = sorted(d for d in os.listdir('.') if os.path.isdir(d) and d not in skip_dirs and d != 'working' and not d.startswith('.'))
by = defaultdict(list)
for p in mds:
    by[p.split('/')[0] if '/' in p else ''].append(p)
def link(p, base=None):
    label = os.path.relpath(p, base) if base else p
    return f'[{label}]({p})'
