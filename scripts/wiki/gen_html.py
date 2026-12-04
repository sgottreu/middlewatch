import os, sys, subprocess, html, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kinds import kinds
from collections import defaultdict
sys.argv = [sys.argv[0], sys.argv[1]]
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gen.py')).read()
# reuse desc / filters from gen.py without writing markdown
src = src.split("out = ['# Middle Watch wiki'")[0]
ns = {"__name__": "gen", "__file__": os.path.abspath(__file__)}
exec(compile(src, 'gen.py', 'exec'), ns)
desc, ignored, mds, top, by, skip_dirs = ns['desc'], ns['ignored'], ns['mds'], ns['top'], ns['by'], ns['skip_dirs']
e = html.escape
def title_of(p):
    try:
        with open(p, encoding='utf-8', errors='replace') as f:
            for line in f:
                if line.startswith('# '):
                    return line[2:].strip()
    except OSError:
        pass
    return ''
def file_li(p, base):
    rel = os.path.relpath(p, base) if base else p
    t = title_of(p)
    t_html = f'<span class="t">{e(t)}</span>' if t else ''
    return f'<li><a href="{e(p)}"><code>{e(rel)}</code></a>{t_html}</li>'
def inline_md(s):
    out, parts = [], s.split('`')
    for i, part in enumerate(parts):
        out.append(f'<code>{e(part)}</code>' if i % 2 else e(part))
    return ''.join(out)
sections, nav = [], []
root_files = by.get('', [])
for d in top:
    local = d in ignored
    subs = sorted(s for s in os.listdir(d) if os.path.isdir(os.path.join(d, s)) and s not in skip_dirs and s != 'archive' and not s.startswith('.'))
    files = by.get(d, [])
    k = kinds(d)
    kinds_html = ''.join(f'<li>{e(l)} <span class="n">{n}</span></li>' for l, n in k) or '<li class="none">nothing yet</li>'
    badge = '<span class="badge">local only</span>' if local else ''
    nav.append(f'<li><a href="#{e(d)}">{e(d)}/</a><span class="n">{len(files) or ""}</span></li>')
    sub_html = ''.join(f'<li><code>{e(s)}/</code></li>' for s in subs) or '<li class="none">none</li>'
    groups = defaultdict(list)
    for p in files:
        groups[os.path.dirname(p)].append(p)
    doc_html = ''
    for g in sorted(groups):
        label = os.path.relpath(g, d)
        head = '' if label == '.' else f'<h4>{e(label)}/</h4>'
        doc_html += head + '<ul class="files">' + ''.join(file_li(p, g) for p in groups[g]) + '</ul>'
    if not doc_html:
        doc_html = '<p class="none">No docs.</p>'
    sections.append(f'''<section id="{e(d)}">
<h2><a href="{e(d)}/">{e(d)}/</a>{badge}</h2>
<p class="desc">{inline_md(desc.get(d, ''))}</p>
<h3>Contains</h3><ul class="kinds">{kinds_html}</ul>
<div class="cols">
<div class="subs"><h3>Subfolders</h3><ul class="chips">{sub_html}</ul></div>
<div class="docs"><h3>Docs <span class="n">{len(files)}</span></h3>{doc_html}</div>
</div>
</section>''')
today = datetime.date.today().isoformat()
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Middle Watch Wiki</title>
<style>
:root {{
  --bg: #f6f3ec; --panel: #fffdf8; --ink: #1b2433; --muted: #5b6575; --line: #e3ddcf;
  --accent: #b9741a; --accent-soft: #f3e3c6; --link: #1d3a5f; --code: #efe9dc;
  color-scheme: light;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #0e1622; --panel: #142033; --ink: #e8e3d8; --muted: #98a3b4; --line: #24344d;
    --accent: #e8a547; --accent-soft: #3a2c16; --link: #9ec3ec; --code: #1c2a40;
    color-scheme: dark;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #0e1622; --panel: #142033; --ink: #e8e3d8; --muted: #98a3b4; --line: #24344d;
  --accent: #e8a547; --accent-soft: #3a2c16; --link: #9ec3ec; --code: #1c2a40;
  color-scheme: dark;
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{ margin: 0; background: var(--bg); color: var(--ink);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }}
a {{ color: var(--link); text-decoration: none; }}
a:hover {{ text-decoration: underline; }}
code {{ font: 0.88em/1.4 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
.wrap {{ max-width: 1180px; margin: 0 auto; padding: 0 16px; display: grid; grid-template-columns: 220px 1fr; gap: 32px; }}
header {{ border-bottom: 1px solid var(--line); background: var(--panel); }}
header .inner {{ max-width: 1180px; margin: 0 auto; padding: 28px 16px 22px; }}
.eyebrow {{ color: var(--accent); font-size: 12px; letter-spacing: .14em; text-transform: uppercase; font-weight: 600; }}
h1 {{ font-family: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif; font-weight: 600; font-size: 34px; margin: 4px 0 8px; }}
.lead {{ color: var(--muted); max-width: 70ch; margin: 0; }}
.search {{ margin-top: 16px; width: 100%; max-width: 420px; padding: 9px 12px; border: 1px solid var(--line);
  border-radius: 8px; background: var(--bg); color: var(--ink); font: inherit; }}
nav {{ position: sticky; top: 0; align-self: start; padding: 24px 0; max-height: 100vh; overflow: auto; }}
nav h3 {{ margin: 0 0 8px; }}
nav ul {{ list-style: none; margin: 0; padding: 0; }}
nav li {{ display: flex; justify-content: space-between; padding: 3px 0; font-size: 14px; }}
.n {{ color: var(--muted); font-size: 12px; font-weight: 400; }}
main {{ padding: 24px 0 64px; min-width: 0; }}
section {{ background: var(--panel); border: 1px solid var(--line); border-radius: 12px; padding: 18px 20px; margin-bottom: 16px; scroll-margin-top: 12px; }}
h2 {{ margin: 0 0 4px; font-size: 19px; display: flex; align-items: center; gap: 10px; }}
h2 a {{ color: var(--ink); }}
h3 {{ font-size: 11px; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); margin: 14px 0 8px; font-weight: 600; }}
h4 {{ margin: 12px 0 4px; font-size: 13px; color: var(--accent); font-weight: 600; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }}
.desc {{ margin: 0; color: var(--muted); max-width: 80ch; }}
.desc code {{ background: var(--code); padding: 1px 5px; border-radius: 4px; }}
.badge {{ font-size: 11px; font-weight: 600; color: var(--accent); background: var(--accent-soft); padding: 2px 8px; border-radius: 99px; white-space: nowrap; }}
.cols {{ display: grid; grid-template-columns: 200px 1fr; gap: 24px; }}
.kinds {{ list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 14px; }}
.chips {{ list-style: none; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 6px; }}
.chips li code {{ display: inline-block; background: var(--code); padding: 2px 8px; border-radius: 6px; }}
.files {{ list-style: none; padding: 0; margin: 0; }}
.files li {{ padding: 5px 0; border-bottom: 1px dashed var(--line); display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: baseline; }}
.files li:last-child {{ border-bottom: 0; }}
.files .t {{ color: var(--muted); font-size: 13.5px; }}
.none {{ color: var(--muted); font-style: italic; margin: 0; }}
footer {{ color: var(--muted); font-size: 13px; padding: 0 16px 32px; max-width: 1180px; margin: 0 auto; }}
.hidden {{ display: none !important; }}
@media (max-width: 760px) {{
  .wrap {{ grid-template-columns: 1fr; gap: 0; }}
  nav {{ position: static; max-height: none; padding-bottom: 0; }}
  nav ul {{ columns: 2; }}
  .cols {{ grid-template-columns: 1fr; gap: 0; }}
  h1 {{ font-size: 28px; }}
}}
</style>
</head>
<body>
<header><div class="inner">
<div class="eyebrow">Middle Watch</div>
<h1>Repo wiki</h1>
<p class="lead">Every top-level folder with a short description and its subfolders, plus links to the documentation: design docs, plans, research, references and runbooks. Story files, series bibles, agent prompts, archived docs and the working folder are left out. {len(mds)} docs linked; folders marked <span class="badge">local only</span> are gitignored.</p>
<input class="search" id="q" type="search" placeholder="Filter docs and folders…" aria-label="Filter docs and folders">
</div></header>
<div class="wrap">
<nav aria-label="Folders"><h3>Folders</h3><ul>
<li><a href="#root">repo root</a><span class="n">{len(root_files)}</span></li>
{''.join(nav)}
</ul></nav>
<main>
<section id="root"><h2>Repo root</h2><p class="desc">Top-level notes, the README and the agent instructions.</p>
<div class="docs"><h3>Docs <span class="n">{len(root_files)}</span></h3><ul class="files">{''.join(file_li(p, None) for p in root_files)}</ul></div></section>
{''.join(sections)}
</main>
</div>
<footer>Generated {today} from the repo contents. Links are relative to the repo root, so open this file from the repo.</footer>
<script>
const q = document.getElementById('q');
q.addEventListener('input', () => {{
  const term = q.value.trim().toLowerCase();
  document.querySelectorAll('main section').forEach(sec => {{
    let any = false;
    sec.querySelectorAll('.files li').forEach(li => {{
      const hit = !term || li.textContent.toLowerCase().includes(term);
      li.classList.toggle('hidden', !hit); if (hit) any = true;
    }});
    const head = sec.querySelector('h2').textContent + ' ' + (sec.querySelector('.desc')?.textContent || '');
    const show = !term || any || head.toLowerCase().includes(term);
    if (show && !any && term) sec.querySelectorAll('.files li').forEach(li => li.classList.remove('hidden'));
    sec.classList.toggle('hidden', !show);
  }});
}});
</script>
</body>
</html>
'''
open('WIKI.html', 'w').write(page)
print('wrote WIKI.html,', len(mds), 'docs')
