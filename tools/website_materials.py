"""Publish the curated study artifacts, not copies of the original model archives."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import shutil
from common import ROOT,problem_path

def materials(c,p,root):
    cid,pid=c['challenge_id'],p['problem_id']
    folder=problem_path(cid,pid)
    dest=ROOT/'docs/assets'/cid/pid
    dest.mkdir(parents=True,exist_ok=True)
    rows=[]
    for model,label in [('chatgpt','ChatGPT'),('claude','Claude')]:
        local=folder/model
        if not (local/'metadata.json').is_file():continue
        solution='solutions.json' if (local/'solutions.json').is_file() else 'solution.json'
        files=[(solution,'Solution set (JSON)' if solution=='solutions.json' else 'Solution (JSON)'),('official-verification.json','Validation record (JSON)')]
        links=[]
        for name,title in files:
            if not (local/name).is_file():continue
            if pid=='trajectory-matching' and name=='physical-verification.json':continue # linked beside the trajectory plot
            target=f'{model}-{name}'
            shutil.copy2(local/name,dest/target)
            links.append(f'<a href="{root}assets/{cid}/{pid}/{target}">{title}</a>')
        rows.append(f'<tr><th scope="row">{label}</th><td>'+ ' · '.join(links)+'</td></tr>')
    return '<section class="section" id="materials"><h2>Download solutions</h2><div class="scroll"><table><thead><tr><th>Model</th><th>Downloads</th></tr></thead><tbody>'+''.join(rows)+'</tbody></table></div><p>For the algorithm code and full experiment archives, see <a href="'+root+'data/index.html">Data and code</a>.</p></section>'

class _Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        self.links.extend(value for key,value in attrs if key in ('href','src') and value)

def prune_generated_assets(docs,challenge_ids):
    """Remove only unreferenced generated challenge assets, including obsolete copies."""
    linked=set()
    for path in docs.rglob('*.html'):
        parser=_Links();parser.feed(path.read_text(encoding='utf-8'))
        for url in parser.links:
            u=urlsplit(url)
            if not u.scheme and not u.netloc and u.path:
                linked.add((path.parent/unquote(u.path)).resolve())
    for cid in challenge_ids:
        directory=docs/'assets'/cid
        for path in directory.rglob('*'):
            if path.is_file() and path.resolve() not in linked:
                path.unlink()
        for path in sorted(directory.rglob('*'),key=lambda p:len(p.parts),reverse=True):
            if path.is_dir() and not any(path.iterdir()):path.rmdir()
