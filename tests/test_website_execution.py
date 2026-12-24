"""Regression checks for the shared problem template and centralized guides."""
import csv,json,re,sys,unittest
from pathlib import Path
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from website_execution import STATUS
from build_website import reproduce_page,validate_page,CONTENT,LINKS
from website_results import problem_key,record,score,REPORTED,VALIDATED

class PageParser(HTMLParser):
    VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
    def __init__(self):
        super().__init__();self.ids=[];self.links=[];self.stack=[];self.errors=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        for key in ('href','src'):
            if key in attrs:self.links.append(attrs[key])
        if tag not in self.VOID:self.stack.append(tag)
    def handle_endtag(self,tag):
        if not self.stack or self.stack[-1]!=tag:self.errors.append((tag,self.stack[-3:]))
        else:self.stack.pop()

class WebsiteExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifests=[json.loads(p.read_text()) for p in sorted((ROOT/'challenges').glob('*/challenge.json'))]
    def test_status_coverage(self):
        keys={(c['challenge_id'][:2],p['problem_id']) for c in self.manifests for p in c['problems']}
        self.assertEqual(keys,set(STATUS))
        self.assertEqual(len(keys),22)
        self.assertEqual(set(CONTENT),{c['challenge_id'] for c in self.manifests})
        repro=reproduce_page(self.manifests)
        for c in self.manifests:
            self.assertEqual(set(CONTENT[c['challenge_id']]['problems']),{p['problem_id'] for p in c['problems']})
            for p in c['problems']:
                self.assertIn(f'id="{problem_key(c,p)}"',repro)
    def test_shared_problem_template_and_centralized_commands(self):
        docs=ROOT/'docs'
        for c in self.manifests:
            cid=c['challenge_id'];base=docs/'challenges'/cid
            for p in c['problems']:
                path=base/'index.html' if len(c['problems'])==1 else base/'problems'/p['problem_id']/'index.html'
                html=path.read_text()
                headings=re.findall(r'<section class="section" id="([^"]+)"><h2>(.*?)</h2>',html)
                standard=[('problem','Problem'),('results','Results'),('methods','AI-developed algorithms'),('convergence','Search progress'),('materials','Download solutions')]
                self.assertEqual([x for x in headings if x[0]!='characteristics'],standard,str(path))
                self.assertIn(REPORTED,html);self.assertIn(VALIDATED,html)
                self.assertIn('Matches AI-reported fitness',html);self.assertIn('Compared with public best',html)
                benchmark=re.search(r'<tr class="benchmark-row">(.*?)</tr>',html).group(1)
                self.assertEqual(benchmark.count('<td>'),2)
                self.assertEqual(*re.findall(r'<td>(.*?)</td>',benchmark))
                self.assertNotIn('Estimated rank',html)
                history=re.search(r'<section class="section" id="convergence">(.*?)</section>',html,re.S).group(1)
                self.assertIn('class="plot-grid"',history)
                self.assertIn(f'assets/{cid}/{p["problem_id"]}/convergence.png',history)
                self.assertNotIn('/chatgpt-convergence.png',history)
                self.assertNotIn('/claude-convergence.png',history)
                self.assertIn('convergence.png',CONTENT[cid]['problems'][p['problem_id']]['assets'])
                if cid.startswith('10'):
                    visual=re.search(r'<section class="section" id="characteristics">(.*?)</section>',html,re.S).group(1)
                    self.assertIn('class="plot-grid"',visual)
                    self.assertIn('chatgpt-route-structure.png',visual);self.assertIn('claude-route-structure.png',visual)
                if cid.startswith('11'):
                    self.assertIn('/mse-convergence.png',history)
                    self.assertNotIn('/chatgpt-mse-convergence.png',history)
                    self.assertNotIn('/claude-mse-convergence.png',history)
                for m in ['chatgpt','claude']:
                    r,_,fields=record(c,p,m)
                    self.assertIn(score(fields['reported_fitness_text']),html)
                    self.assertIn(score(r['official_fitness']),html)
                self.assertNotIn('<pre><code>',html)
                self.assertNotIn('python tools/batch_reproduce.py',html)
                self.assertNotIn('python tools/optimize.py',html)
                self.assertIn('validate/index.html?problem=',html)
                self.assertIn('reproduce/index.html#'+problem_key(c,p),html)
            if len(c['problems'])>1:
                hub=(base/'index.html').read_text()
                self.assertIn('Total task time (whole challenge)',hub)
                self.assertNotIn('class="card metric',hub)
                self.assertNotIn('python tools/',hub)
                for p in c['problems']:
                    self.assertIn(f'href="problems/{p["problem_id"]}/index.html"',hub)
    def test_generated_links_and_authors(self):
        docs=ROOT/'docs';parsed={}
        for path in docs.rglob('*.html'):
            html=path.read_text();p=PageParser();p.feed(html);parsed[path.resolve()]=p
            self.assertEqual(p.errors,[],str(path));self.assertEqual(p.stack,[],str(path))
            self.assertEqual(len(p.ids),len(set(p.ids)),str(path))
            self.assertIn('Tea Tušar and Jordan N. Cork',html)
            self.assertIn('Department of Intelligent Systems, Jožef Stefan Institute, Ljubljana, Slovenia',html)
            self.assertEqual(html.count('<pre><code>'),html.count('class="code-block"'),str(path))
        self.assertEqual(len(parsed),32)
        for path,p in parsed.items():
            for href in p.links:
                u=urlsplit(href)
                if u.scheme or u.netloc:continue
                target=(path.parent/unquote(u.path)).resolve() if u.path else path
                self.assertTrue(target.exists(),f'{path}: {href}')
                if u.fragment and target in parsed:
                    self.assertIn(unquote(u.fragment),parsed[target].ids,f'{path}: {href}')
    def test_curated_public_website(self):
        docs=ROOT/'docs'
        for c in self.manifests:
            assets=docs/'assets'/c['challenge_id']
            self.assertFalse(any(p.suffix in ('.md','.log') for p in assets.rglob('*') if p.is_file()))
        self.assertFalse((docs/'assets/prompts.md').exists())
        self.assertEqual((docs/'assets/fitness-claims.csv').read_bytes(),(ROOT/'results/fitness-claims.csv').read_bytes())
        home=(docs/'index.html').read_text()
        self.assertNotIn('id="artifacts"',home)
        self.assertIn('<h3>Bi-objective optimization</h3>',home)
        self.assertIn('3,151',home);self.assertIn('44/44',home)
        for sid in re.findall(r'<section class="section" id="([^"]+)">',home):self.assertIn(f'href="#{sid}"',home)
        data=(docs/'data/index.html').read_text()
        self.assertIn('https://github.com/jsi-ci/spoc-ai',data)
        self.assertIn('single Zenodo record',data)
        self.assertIn('https://zenodo.org/records/25509660',data)
        self.assertNotIn('TODO: insert Zenodo DOI',data)
        self.assertEqual((docs/'assets/public-best-evidence.json').read_bytes(),(ROOT/'results/public-best-evidence.json').read_bytes())
    def test_homepage_optimization_prompt(self):
        home=(ROOT/'docs/index.html').read_text(encoding='utf-8')
        design=re.search(r'<section class="section" id="design">(.*?)</section>',home,re.S).group(1)
        quote=re.search(r'<blockquote class="core-prompt">(.*?)</blockquote>',design,re.S).group(1)
        actual='\n\n'.join(unescape(p) for p in re.findall(r'<p>(.*?)</p>',quote,re.S))
        prompts=(ROOT/'prompts/PROMPTS.md').read_text(encoding='utf-8')
        core=re.search(r'(?<=```text\n)Examine all official challenge materials.*?(?=\n\nDeliverables:)',prompts,re.S).group()
        opening="See ESA's Space Optimization Competition challenge <NAME>: <URL>"
        self.assertEqual(actual,opening+"\n\n"+core)
        matches=re.findall(r'<details class="prompt-details"><summary>(.*?)</summary><pre class="full-prompt">(.*?)</pre></details>',design,re.S)
        self.assertEqual(len(matches),3)
        exact=re.findall(r'```text\n(.*?)\n```',prompts,re.S)
        self.assertEqual([unescape(x[1]) for x in matches],[opening+"\n\n"+exact[1],opening+"\n\n"+exact[3],exact[4]])
        self.assertNotIn('assets/prompts.md',design)
        self.assertIn('href="../index.html#experimental-prompts"',(ROOT/'docs/data/index.html').read_text(encoding='utf-8'))
    def test_algorithm_package_inventory(self):
        from website_packages import package_inventory
        inventory=package_inventory()
        expected={(c['challenge_id'], p['problem_id'])
                  for c in self.manifests for p in c['problems']}
        self.assertEqual(set(inventory),expected)
        self.assertEqual(len(inventory),22)
        home=(ROOT/'docs/index.html').read_text(encoding='utf-8')
        section=re.search(r'<section class="section" id="package-usage">(.*?)</section>',home,re.S).group(1)
        self.assertIn('href="#package-usage">Libraries</a>',home)
        table=re.search(r'<table class="package-usage">(.*?)</table>',section,re.S).group(1)
        self.assertEqual(table.count('<tr>'),23)
        self.assertEqual(table.count('<td>'),44)
        from website_results import problem_href
        for c in self.manifests:
            for p in c['problems']:
                self.assertIn(f'href="{problem_href(c,p)}"',table)
        self.assertIn('OR-Tools<sup>†</sup>',table)
        self.assertIn('no documented use of a general-purpose evolutionary computation framework',section)
        self.assertNotIn('package-usage.csv',section)
        self.assertFalse((ROOT/'docs/assets/package-usage.csv').exists())

    def test_share_metadata_and_assets(self):
        docs=ROOT/'docs'
        base=LINKS['website_url'].rstrip('/')+'/'
        for path in docs.rglob('index.html'):
            html=path.read_text(encoding='utf-8')
            folder=path.parent.relative_to(docs).as_posix()
            canonical=base+('' if folder=='.' else folder+'/')
            og=dict(re.findall(r'<meta property="og:([^"]+)" content="([^"]+)">',html))
            twitter=dict(re.findall(r'<meta name="twitter:([^"]+)" content="([^"]+)">',html))
            self.assertEqual(og['url'],canonical)
            self.assertIn(f'<link rel="canonical" href="{canonical}">',html)
            self.assertEqual(og['type'],'website')
            self.assertTrue(og['title'])
            self.assertTrue(og['description'])
            self.assertEqual(og['image'],base+'assets/social-preview.png')
            self.assertEqual((og['image:width'],og['image:height']),('1200','630'))
            self.assertEqual(twitter['card'],'summary_large_image')
            for key in ('title','description','image','image:alt'):
                self.assertEqual(twitter[key],og[key])
            self.assertIn('rel="apple-touch-icon"',html)
        from PIL import Image
        for name,dimensions in [('social-preview.png',(1200,630)),('favicon-32.png',(32,32)),('apple-touch-icon.png',(180,180))]:
            with Image.open(docs/'assets'/name) as im:
                self.assertEqual(im.size,dimensions)
                im.verify()
        with Image.open(docs/'favicon.ico') as im:
            self.assertTrue({(16,16),(32,32),(48,48),(64,64)}.issubset(im.ico.sizes()))
    def test_central_pages_and_selectors(self):
        for mode,html in [('verify',validate_page(self.manifests)),('full',reproduce_page(self.manifests))]:
            self.assertIn(f'data-command-mode="{mode}"',html)
            self.assertIn(f'python tools/batch_reproduce.py --mode {mode}',html)
            self.assertIn('summary.csv',html)
            for c in self.manifests:
                for p in c['problems']:
                    self.assertIn(f'value="{problem_key(c,p)}"',html)
        repro=reproduce_page(self.manifests)
        self.assertIn('<h1>Reproduce the solutions</h1>',repro)
        self.assertIn('Reproduced fitness',repro)
        self.assertIn('previously optimized inputs',repro)
        valid=validate_page(self.manifests)
        self.assertIn('<h1>Validate the solutions</h1>',valid)
        self.assertIn('44/44',valid)
        self.assertIn('36</b>',valid);self.assertIn('8</b>',valid)

if __name__=='__main__':unittest.main()
