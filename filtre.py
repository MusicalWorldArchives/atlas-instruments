#!/usr/bin/env python3
"""Ne garde, parmi les candidats, que les types d'instruments : classés sous « instrument de musique » (Q34379)
dans Wikidata, et qui ne sont pas un objet précis (lieu, coordonnées, collection)."""
import json,time,pathlib,subprocess,urllib.request,urllib.parse,urllib.error
UA='atlas-instruments/1.0 (https://github.com/MusicalWorldArchives/atlas-instruments)'
D=pathlib.Path('data/collecte')
def api(**p):
    p.update(format='json')
    req=urllib.request.Request('https://www.wikidata.org/w/api.php',data=urllib.parse.urlencode(p).encode(),headers={'User-Agent':UA})
    for essai in range(8):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:j=json.load(r)
            time.sleep(1.2);return j
        except urllib.error.HTTPError as e:
            a=int(e.headers.get('Retry-After') or 0) or 20*(essai+1);print('HTTP',e.code,a,flush=True);time.sleep(min(a,120))
        except Exception as e:print(e,flush=True);time.sleep(10)
    raise SystemExit('Wikidata ne répond pas')
E={}
def charger(ids):
    ids=[i for i in ids if i not in E]
    for n in range(0,len(ids),50):
        r=api(action='wbgetentities',ids='|'.join(ids[n:n+50]),props='claims|labels|descriptions',languages='fr|en')
        for q,e in r.get('entities',{}).items():E[q]=e
        for q in ids[n:n+50]:E.setdefault(q,{})
def vals(e,p):
    out=[]
    for c in e.get('claims',{}).get(p,[]):
        v=c.get('mainsnak',{}).get('datavalue',{}).get('value')
        if v is not None:out.append(v['id'] if isinstance(v,dict) and 'id' in v else v)
    return out
X=json.loads((D/'decouverts.json').read_text())
charger([x['q'] for x in X]);print('candidats lus',len(X),flush=True)
# remonte les classes parentes
front={c for x in X for p in('P31','P279') for c in vals(E[x['q']],p)}
for tour in range(10):
    charger(sorted(front));front={c for q in front for c in vals(E[q],'P279') if c not in E}
    print('tour',tour,len(E),flush=True)
    if not front:break
memo={}
def instrument(q,vus=()):
    if q=='Q34379':return True
    if q in memo:return memo[q]
    if q in vus or len(vus)>10:return False
    r=any(instrument(c,vus+(q,)) for c in vals(E.get(q,{}),'P279'));memo[q]=r;return r
def nom(q,l):return E.get(q,{}).get(l,{})
out=[]
for x in X:
    e=E[x['q']]
    if any(vals(e,p) for p in('P625','P195','P276','P131','P176','P170','P57','P175','P86')):continue
    cl=vals(e,'P31')+vals(e,'P279')
    if not any(instrument(c) for c in cl):continue
    d=e.get('descriptions',{});l=e.get('labels',{})
    x['desc_fr']=d.get('fr',{}).get('value','');x['desc_en']=d.get('en',{}).get('value','')
    x['nom_fr']=l.get('fr',{}).get('value','');x['nom_en']=l.get('en',{}).get('value','')
    x['classes']=[E.get(c,{}).get('labels',{}).get('en',{}).get('value',c) for c in cl]
    out.append(x)
(D/'instruments_nouveaux.json').write_text(json.dumps(out,ensure_ascii=False));print('instruments',len(out),flush=True)
subprocess.run('git add data/collecte && git commit -qm "Découverte : tri par classe" && git pull -q --rebase && git push -q',shell=True)
