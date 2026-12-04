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
 'docs': 'Documentation for each pipeline and for side projects. `docs/story/index.md` and `docs/ambience/index.md` are the pipeline wikis.',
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
            if p != 'WIKI.md':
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
out = ['# Middle Watch wiki', '',
       'Map of the repo: every top-level folder with a short description and its subfolders, plus links to the documentation (design docs, plans, research, references, runbooks).', '',
       'Left out: story files, series bibles, agent prompts, archived docs and the working folder. ' + f'{len(mds)} docs linked. Links are relative to the repo root. Folders marked *local only* are gitignored, so their links work in a local checkout but not on the remote.', '',
       '## Folders', '']
for d in top:
    out.append(f'- [{d}/](#{d.replace("_","_")})' + (' (local only)' if d in ignored else ''))
out += ['', '## Root files', '']
out += [f'- {link(p)}' for p in by['']]
for d in top:
    out += ['', f'## {d}', '']
    out.append(desc.get(d, '') + (' *Local only.*' if d in ignored and 'local only' not in desc.get(d,'').lower() else ''))
    k = kinds(d)
    out += ['', '**Contains:** ' + (' · '.join(f'{l} ({n})' for l, n in k) if k else 'nothing yet')]
    subs = sorted(s for s in os.listdir(d) if os.path.isdir(os.path.join(d,s)) and s not in skip_dirs and s != 'archive' and not s.startswith('.'))
    out += ['', '**Subfolders**', '']
    out += [f'- `{s}/`' for s in subs] if subs else ['- none']
    files = by.get(d, [])
    out += ['', '**Docs**', '']
    if not files:
        out.append('- none')
    else:
        groups = defaultdict(list)
        for p in files:
            groups[os.path.dirname(p)].append(p)
        for g in sorted(groups):
            rel = os.path.relpath(g, d)
            items = groups[g]
            if os.path.basename(g) == 'chapters':
                out.append(f'- `{os.path.relpath(g, d)}/`: ' + ' · '.join(f'[{os.path.splitext(os.path.basename(p))[0]}]({p})' for p in items))
            else:
                for p in items:
                    out.append(f'- {link(p, d)}')
out.append('')
open('WIKI.md','w').write('\n'.join(out))
print(len(mds), 'files;', len(top), 'folders')
