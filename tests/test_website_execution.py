"""Regression checks for the shared execution instructions and status matrix."""
import json,re,sys,unittest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from website_execution import STATUS,execution_section,overview
from build_website import reproduce_page

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        for key in ('href','src'):
            if key in attrs:self.links.append(attrs[key])

class WebsiteExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifests=[json.loads(p.read_text()) for p in sorted((ROOT/'challenges').glob('*/challenge.json'))]
    def test_status_coverage(self):
        keys={(c['challenge_id'][:2],p['problem_id']) for c in self.manifests for p in c['problems']}
        self.assertEqual(keys,set(STATUS))
        for c in self.manifests:
            for p in c['problems']:
                self.assertEqual(STATUS[c['challenge_id'][:2],p['problem_id']][1] is not None,p['status']=='audited')
        self.assertEqual(overview(self.manifests).count('#starting-inputs'),len(keys))
    def test_steps_and_commands(self):
        for c in self.manifests:
            cid=c['challenge_id']
            for p in c['problems']:
                with self.subTest(challenge=cid,problem=p['problem_id']):
                    s=execution_section(c,p,'../../')
                    headings=re.findall(r'<h3(?: [^>]*)?>(\d\. [^<]+)</h3>',s)
                    self.assertEqual(headings,['1. Set up the environment','2. Verify the archived solution(s)','3. Execute from fresh official data','4. Verify the generated run report'])
                    self.assertIn('id="starting-inputs"',s)
                    self.assertIn('python tools/verify.py '+cid,s)
                    self.assertIn('python tools/optimize.py '+cid+' chatgpt',s)
                    self.assertIn('python tools/list_runs.py',s)
                    self.assertIn('class="copy-code"',s)
                    fresh=s.split('3. Execute from fresh official data',1)[1].split('4. Verify the generated run report',1)[0]
                    for flag in ('--conditional','--decisive','--cached','--archived-seeds','--with-development-cuts'):
                        self.assertNotIn(flag,fresh)
                    self.assertEqual('python tools/optimize.py '+cid+' claude' in fresh,p['status']=='audited')
    def test_generated_links_and_authors(self):
        docs=ROOT/'docs';parsed={}
        for path in docs.rglob('*.html'):
            html=path.read_text();p=PageParser();p.feed(html);parsed[path.resolve()]=p
            self.assertEqual(len(p.ids),len(set(p.ids)),str(path))
            self.assertIn('Tea Tušar and Jordan N. Cork',html)
            self.assertIn('Department of Intelligent Systems, Jožef Stefan Institute, Ljubljana, Slovenia',html)
            self.assertEqual(html.count('<pre><code>'),html.count('class="code-block"'),str(path))
        for path,p in parsed.items():
            for href in p.links:
                u=urlsplit(href)
                if u.scheme or u.netloc:continue
                target=(path.parent/unquote(u.path)).resolve() if u.path else path
                self.assertTrue(target.exists(),f'{path}: {href}')
                if u.fragment and target in parsed:
                    self.assertIn(unquote(u.fragment),parsed[target].ids,f'{path}: {href}')
    def test_report_interpretation(self):
        html=reproduce_page(self.manifests)
        for text in ('reported_historical_search_inputs_used','same_official_fitness','exit code 0','exit code 2','conditional','id="status"'):
            self.assertIn(text,html)

if __name__=='__main__':unittest.main()
