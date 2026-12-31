#!/usr/bin/env python3
"""Cherche dans les catégories de Wikipédia des instruments absents de l'atlas, avec photo libre.
Rien n'est publié : le résultat (data/collecte/decouverts.json) est relu à la main."""
import json,re,time,html,subprocess,urllib.parse,urllib.request,urllib.error,pathlib,collections
UA='atlas-instruments/1.0 (https://github.com/MusicalWorldArchives/atlas-instruments)'
D=pathlib.Path('data/collecte');D.mkdir(parents=True,exist_ok=True)
K=json.load(open('connus.json'));Q=set(K['q']);NOMS=set(K['noms'])
def api(site,**p):
    p.update(format='json')
    req=urllib.request.Request(f'https://{site}/w/api.php',data=urllib.parse.urlencode(p).encode(),headers={'User-Agent':UA})
    for essai in range(6):
        try:
            with urllib.request.urlopen(req,timeout=90) as r: j=json.load(r)
            if j.get('error',{}).get('code') in('maxlag','ratelimited','readonly'):time.sleep(10*(essai+1));continue
            time.sleep(.2);return j
        except urllib.error.HTTPError as e:
            a=int(e.headers.get('Retry-After') or 0) or 15*(essai+1);print('HTTP',e.code,site,a,flush=True);time.sleep(min(a,120))
        except Exception as e:print('nouvel essai',site,e,flush=True);time.sleep(10)
    return {}
def suite(site,**p):
    while True:
        j=api(site,**p);yield j
        if 'continue' not in j:return
        p.update(j['continue'])
def lots(l,n):
    l=list(l)
    for i in range(0,len(l),n):yield l[i:i+n]
def commit(m):
    subprocess.run('git add data/collecte && (git diff --cached --quiet || (git commit -qm "%s" && git pull -q --rebase && git push -q))'%m,shell=True)
LANGUES='en fr es de it pt id ms ru uk pl hu tr fa ar ja zh ko vi th hi bn ta ml sv no nl ca ro el az ka hy kk uz my km ne si sw'.split()
# catégories de départ : celles liées à « Category:Musical instruments » et à ses sous-catégories utiles
RACINES=['Category:Musical instruments','Category:Percussion instruments','Category:String instruments','Category:Wind instruments','Category:Musical instruments by nationality','Category:Folk instruments']
depart=collections.defaultdict(set)
j=api('en.wikipedia.org',action='query',prop='langlinks',lllimit=500,titles='|'.join(RACINES))
for p in j.get('query',{}).get('pages',{}).values():
    depart['en'].add(p['title'])
    for l in p.get('langlinks',[]):
        if l['lang'] in LANGUES:depart[l['lang']].add(l['*'])
NON=re.compile(r'player|maker|manufactur|luthier|facteur|fabricant|musician|musicien|compan|brand|marque|people|ists\b|istes\b|album|song|compos|museum|festival|organi[sz]ation|concerto|sonata|music for|electronic|synth|software|fictional|technique|interprètes|intérpretes|spieler|bauer|suonatori|pemain|игроки|исполнител|演奏者|製作',re.I)
def parcourir(l):
    vues=set(depart[l]);niveau=list(vues);pages=set()
    for prof in range(5):
        suivant=[]
        for c in niveau:
            for j in suite(f'{l}.wikipedia.org',action='query',list='categorymembers',cmtitle=c,cmlimit=500,cmtype='page|subcat'):
                for m in j.get('query',{}).get('categorymembers',[]):
                    if m['ns']==14:
                        if m['title'] not in vues and not NON.search(m['title']):vues.add(m['title']);suivant.append(m['title'])
                    elif m['ns']==0:pages.add(m['title'])
        niveau=suivant
        print(l,'niveau',prof,len(pages),'pages',len(niveau),'catégories',flush=True)
        if not niveau or len(vues)>2500:break
    return pages
cand={}  # qid -> {lang: titre}
for l in LANGUES:
    if not depart[l]:continue
    pages=parcourir(l)
    for lot in lots(pages,50):
        j=api(f'{l}.wikipedia.org',action='query',prop='pageprops',ppprop='wikibase_item',titles='|'.join(lot))
        for p in j.get('query',{}).get('pages',{}).values():
            q=p.get('pageprops',{}).get('wikibase_item')
            if q and q not in Q and p['title'].lower() not in NOMS:cand.setdefault(q,{})[l]=p['title']
    print(l,'candidats cumulés',len(cand),flush=True)
# fiches Wikidata : écarte personnes, entreprises, œuvres ; garde l'image et le pays
E={}
for n,lot in enumerate(lots(cand,50)):
    E.update(api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='claims|labels|sitelinks').get('entities',{}))
def vals(e,p):
    out=[]
    for c in e.get('claims',{}).get(p,[]):
        v=c.get('mainsnak',{}).get('datavalue',{}).get('value')
        if v is not None:out.append(v['id'] if isinstance(v,dict) and 'id' in v else v)
    return out
EXCL={'Q5','Q215380','Q4830453','Q783794','Q482994','Q134556','Q7889','Q11424','Q33506','Q4167410','Q13406463','Q431289','Q7366','Q105543609'}
garde={q:t for q,t in cand.items() if not EXCL&set(vals(E.get(q,{}),'P31'))}
print('candidats après filtre',len(garde),flush=True)
# texte et image de l'article (ordre de préférence des langues)
T={};parl=collections.defaultdict(dict)
for q,t in garde.items():
    l=next(x for x in LANGUES if x in t);parl[l][t[l]]=q
    T[q]={'lang':l,'titre':t[l]}
for l,titres in parl.items():
    for lot in lots(titres,20):
        for j in suite(f'{l}.wikipedia.org',action='query',prop='extracts|pageimages',exintro=1,explaintext=1,exlimit=20,piprop='name',pilimit=20,pilicense='free',titles='|'.join(lot)):
            qq=j.get('query',{});ret={x['to']:x['from'] for x in qq.get('normalized',[])}
            for p in qq.get('pages',{}).values():
                q=titres.get(ret.get(p['title'],p['title']))
                if not q:continue
                if p.get('extract'):T[q]['texte']=p['extract'][:1500]
                if p.get('pageimage'):T[q]['img']=p['pageimage']
for q in garde:
    v=vals(E.get(q,{}),'P18')
    if v:T[q]['img']=v[0]
noms={T[q]['img'].replace('_',' ') for q in garde if T[q].get('img') and re.search(r'\.(jpe?g|png|tiff?)$',T[q]['img'],re.I)}
I={}
for lot in lots(sorted(noms),40):
    qq=api('commons.wikimedia.org',action='query',prop='imageinfo',iiprop='url|extmetadata',iiurlwidth=960,titles='|'.join('File:'+x for x in lot)).get('query',{})
    ret={x['to']:x['from'] for x in qq.get('normalized',[])}
    for p in qq.get('pages',{}).values():
        if 'imageinfo' not in p:continue
        i=p['imageinfo'][0];m=i.get('extmetadata',{})
        val=lambda k:html.unescape(re.sub('<[^>]+>','',str(m.get(k,{}).get('value','')))).strip()
        lic=val('LicenseShortName')
        if not re.match(r'(CC|Public domain|GFDL)',lic,re.I) or (not val('Artist') and lic.upper().startswith('CC BY')):continue
        I[ret.get(p['title'],p['title']).split(':',1)[1]]={'url':(i.get('thumburl') or i['url']).split('?')[0],'page':i['descriptionurl'],'credit':val('Artist')[:120] or 'auteur non indiqué','licence':lic}
out=[]
for q in garde:
    x=T[q];im=I.get(x.get('img','').replace('_',' '))
    if not im or not x.get('texte'):continue
    lab=E.get(q,{}).get('labels',{})
    out.append({'q':q,'nom':(lab.get('fr') or lab.get('en') or {}).get('value') or x['titre'],'lang':x['lang'],'titre':x['titre'],'texte':x['texte'],'image':im,
        'pays':vals(E.get(q,{}),'P495') or vals(E.get(q,{}),'P17'),'langues':sorted(garde[q])})
# pays : code numérique ISO
pq=sorted({p for x in out for p in x['pays']});C={}
for lot in lots(pq,50):
    for k,e in api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='claims').get('entities',{}).items():
        v=vals(e,'P299')
        if v:C[k]=v[0]
for x in out:x['pays']=[C[p] for p in x['pays'] if p in C]
(D/'decouverts.json').write_text(json.dumps(out,ensure_ascii=False))
print('découverts avec photo et texte',len(out),flush=True)
commit('Découverte : instruments absents')
