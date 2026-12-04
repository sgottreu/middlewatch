import os
from collections import Counter
EXT={'icns':'icon files','wflow':'Automator workflows','loctable':'macOS localisation files','json':'JSON files','py':'Python files','jpg':'images','jpeg':'images','png':'images','svg':'images','webp':'images',
     'mp3':'audio files','wav':'audio files','m4a':'audio files','mp4':'video files','srt':'subtitle files','html':'HTML pages',
     'js':'JavaScript files','css':'stylesheets','log':'job logs','sh':'shell scripts','service':'systemd units','timer':'systemd units',
     'yaml':'YAML files','yml':'YAML files','csv':'CSV files','txt':'text files','plist':'macOS config files','zip':'zip archives'}
SKIP={'__pycache__','.venv','venv','node_modules','.pytest_cache'}
def label(p):
    parts=p.split('/'); b=parts[-1]; ext=b.rsplit('.',1)[1].lower() if '.' in b else ''
    if b in ('.gitkeep','.DS_Store'): return None
    if ext=='md':
        if 'chapters' in parts: return 'chapter drafts'
        if b=='story.md': return 'story outlines'
        if b=='questions.md': return 'ideator Q&A logs'
        if 'drafts' in parts or parts[0]=='working': 
            if b.startswith(('revision-notes','continuity')) or 'revision-notes' in parts: return 'revision notes'
        if b=='CASTING.md': return 'casting notes'
        if 'prompts' in parts: return 'agent prompts'
        if parts[0]=='bibles':
            if '.draft' in b: return 'bible drafts'
            if '.changelog' in b: return 'bible changelogs'
            if '.notes' in b: return 'bible notes'
            return 'series bibles'
        return 'docs'
    if not ext: return 'files with no extension (mostly scripts)'
    return EXT.get(ext, f'.{ext} files')
def kinds(d):
    c=Counter()
    for dp,dns,fns in os.walk(d):
        dns[:]=[x for x in dns if x not in SKIP and not x.startswith('.')]
        for f in fns:
            l=label(os.path.join(dp,f))
            if l: c[l]+=1
    return c.most_common()
