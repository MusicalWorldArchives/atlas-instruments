import json,pathlib,subprocess,time,urllib.request,urllib.parse
from importer import UA
D=pathlib.Path('data/textes')
def api(site,**p):
    p.update(format='json',formatversion=2,maxlag=5)
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://{site}/w/api.php',urllib.parse.urlencode(p).encode(),{'User-Agent':UA}),timeout=60) as r:j=json.load(r)
            if j.get('error',{}).get('code')!='maxlag':return j
        except Exception as e:print(e,flush=True)
        time.sleep(8*(i+1))
    return {}
M=json.load(open(D/'manquants.json'));R={}
ORDRE=['fr','en','es','de','it','pt','ru','ca','nl','id','tr','ja','zh']
for i in range(0,len(M),50):
    lot=M[i:i+50]
    E=api('www.wikidata.org',action='wbgetentities',ids='|'.join(x['q'] for x in lot),props='sitelinks').get('entities',{})
    for x in lot:
        L=E.get(x['q'],{}).get('sitelinks',{})
        sites=sorted((k for k in L if k.endswith('wiki') and k not in('commonswiki','specieswiki')),key=lambda k:ORDRE.index(k[:-4]) if k[:-4] in ORDRE else 99)
        for k in sites[:3]:
            lang=k[:-4].replace('_','-')
            p=api(f'{lang}.wikipedia.org',action='query',titles=L[k]['title'],prop='extracts',explaintext=1,exintro=1,redirects=1).get('query',{}).get('pages',[{}])
            t=(p[0].get('extract') or '').strip();time.sleep(.3)
            if len(t)>=120:R[x['s']]={'n':x['n'],'lang':lang,'titre':L[k]['title'],'texte':t[:900]};break
    print(i+len(lot),len(R),flush=True)
(D/'extraits.json').write_text(json.dumps(R,ensure_ascii=False,indent=0))
subprocess.run('git add data/textes && git commit -qm "Textes : extraits" && git push -q origin HEAD:textes',shell=True)
