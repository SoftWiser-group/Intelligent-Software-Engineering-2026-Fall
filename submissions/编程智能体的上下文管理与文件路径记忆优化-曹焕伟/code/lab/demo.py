from env import ROOT,RESULT
import json
def generate():
    view=(ROOT/'lab/template.html').read_text()
    d={n:json.loads((RESULT/(n+'.json')).read_text()) for n in ['official','replay','matched']}
    # Keep the static report small. Only ship aggregate comparison values and recovered examples.
    m=d.pop('matched')
    d['tail']={'tokens':sum(r['base']+r['tail_spent'] for r in m),'hits':sum(r['tail_hits'] for r in m)}
    d['examples']=[r for r in m if r['recovered']]
    (ROOT/'demo.html').write_text(view.replace('EXPERIMENT_DATA',json.dumps(d)),encoding='utf8')
if __name__=='__main__':generate()
