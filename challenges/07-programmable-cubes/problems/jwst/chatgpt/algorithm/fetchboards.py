import json,subprocess,datetime,urllib.parse
query='''query Problem($challengeId: String!) { challenge(id: $challengeId) { id name problems { id name difficulty baseline solutions(orderBy: score_ASC, firstByUser: true) { score submittedAt user { id } } } } }'''
slug='spoc-3-programmable-cubes'
args={'operationName':'Problem','variables':{'challengeId':slug},'query':query}
api='https://api.optimize.esa.int/graphql/'
def get():
    for method in ('POST','GET'):
        if method=='POST': opts=['-H','Content-Type: application/json','--data-binary',json.dumps(args),api]
        else: opts=[api+'?'+urllib.parse.urlencode({**args,'variables':json.dumps(args['variables'])})]
        r=subprocess.run(['curl','-sSL','--max-time','35',*opts],capture_output=True)
        try:
            a=json.loads(r.stdout)
            if a.get('data',{}).get('challenge'): return a['data']['challenge']
        except Exception as e: print(e)
        print(r.stdout[:500],r.stderr[:500])
if __name__=='__main__':
    data=get()
    if not data: exit(1)
    data['retrieved_utc']=datetime.datetime.now(datetime.UTC).isoformat()
    data['api']=api
    data['url']='https://optimize.esa.int/challenge/'+slug+'/About'
    pseudo={}
    for b in data['problems']:
        b['url']='https://optimize.esa.int/challenge/'+slug+'/p/'+b['id']
        for i,s in enumerate(b['solutions'],1):
            uid=s.pop('user')['id']
            s['participant']=pseudo.setdefault(uid,len(pseudo)+1)
            s['rank']=i
        print(b['name'],b['url'],len(b['solutions']),b['solutions'][:3],b['baseline'])
    weights={'A_0':1,'A_1':1,'A_2':4/3,'A_3':16/9}
    totals={}
    for b in data['problems']:
        b['weight']=weights[b['difficulty']]
        for s in b['solutions'][:10]:
            uid=s['participant']
            totals[uid]=totals.get(uid,0)+b['weight']*(11-s['rank'])
    data['combined']=[{'rank':i,'participant':uid,'points':score} for i,(uid,score) in enumerate(sorted(totals.items(),key=lambda z:-z[1])[:10],1)]
    data['weight_source']='https://optimize.esa.int/static/js/6.66e39f93.chunk.js'
    data['method']='ESA public score_ASC, firstByUser=true. Participant numbers replace IDs consistently across problems. Combined = sum over top-10 placements of weight × (11 − rank).'
    json.dump(data,open('boards.json','w'),indent=2)
    print([b['difficulty'] for b in data['problems']],data['combined'])
