#!/usr/bin/env python3
"""Deuxième recherche de sons pour les instruments qui n'en ont pas : tous leurs noms sur Commons,
les sous-catégories, puis Internet Archive (licences libres seulement). Puis écoute automatique."""
import json,re,collections,urllib.request,urllib.parse,time,pathlib,tempfile,html
from collecte import api,suite,lots,entites,vals,commit,ecrire,AUDIO,D,UA
from verifier import norm,nomme,noms_de,juger,infos_fichiers,mp3,GENERIQUES,CJK,OEUVRE,VOIX
from ecoute import analyser,classifieur,telecharger,MULTI,CHANT,SEUL
K=json.load(open('cibles_sons.json'));VUS=set(K['vus'])
E=entites(K['q'])
for lot in lots(E,50):
    r=api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='aliases').get('entities',{})
    for q,x in r.items():E[q]['aliases']=x.get('aliases',{})
E={q:e for q,e in E.items() if 'missing' not in e}
cand=collections.defaultdict(lambda:collections.defaultdict(set))
def ajoute(q,f,o):
    f=f.replace('_',' ')
    if AUDIO.search(f):cand[q][f].add(o)
# sous-catégories Commons sur trois niveaux
for n,(q,e) in enumerate(E.items()):
    c=vals(e,'P373')
    if not c:continue
    niveau,vus=['Category:'+c[0]],set()
    for prof in range(3):
        suivant=[]
        for cat in niveau[:25]:
            vus.add(cat)
            j=api('commons.wikimedia.org',action='query',list='categorymembers',cmtitle=cat,cmtype='file|subcat',cmlimit=500)
            for m in j.get('query',{}).get('categorymembers',[]):
                if m['ns']==6:ajoute(q,m['title'][5:],'categorie')
                elif m['title'] not in vus:suivant.append(m['title'])
        niveau=suivant
    if n%100==0:print('catégories',n,flush=True)
def cherche(e):
    n=[v['value'] for v in e.get('labels',{}).values()]+[a['value'] for l in e.get('aliases',{}).values() for a in l]
    out={}
    for x in n:
        x=re.sub(r'\(.*?\)','',x).strip().replace('"','');y=norm(x)
        if y not in GENERIQUES and (len(y)>=4 or (CJK.search(y) and len(y)>=2)):out.setdefault(y,x)
    return list(out.values())[:12]
# recherche Commons avec tous les noms, par paquets de trois
for n,(q,e) in enumerate(E.items()):
    noms=cherche(e)
    for i in range(0,len(noms),4):
        r=api('commons.wikimedia.org',action='query',list='search',srnamespace=6,srlimit=20,srsearch='filetype:audio '+' OR '.join('"%s"'%c for c in noms[i:i+4]))
        for x in r.get('query',{}).get('search',[]):ajoute(q,x['title'][5:],'recherche')
    if n%100==0:print('recherche',n,sum(map(len,cand.values())),flush=True)
infos=infos_fichiers({f for d in cand.values() for f in d})
bons=collections.defaultdict(list)
for q,d in cand.items():
    noms=noms_de(E[q]);cat=(vals(E[q],'P373') or [None])[0]
    for f,o in d.items():
        i=infos.get(f)
        if not i or i['page'] in VUS:continue
        preuve,_=juger(noms,cat,o,i)
        if preuve:bons[q].append(dict(i,preuve=preuve,nomme_titre=bool(nomme(noms,i['titre']))))
emploi=collections.Counter(s['page'] for l in bons.values() for s in l)
for q in list(bons):
    bons[q]=[dict(s,mp3=mp3(s['url'])) for s in bons[q] if emploi[s['page']]==1 or s['nomme_titre']][:5]
    if not bons[q]:del bons[q]
print('Commons : instruments avec un nouveau son possible',len(bons),flush=True)
# Internet Archive : le titre doit nommer l'instrument, licence libre (ni NC ni ND)
def lire(u):
    for essai in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r:time.sleep(.3);return json.load(r)
        except Exception:time.sleep(8)
    return {}
for n,(q,e) in enumerate(E.items()):
    noms=cherche(e)[:5]
    if q in bons or not noms:continue
    req='title:(%s) AND mediatype:audio AND licenseurl:(*publicdomain* OR *licenses\\/by\\/* OR *licenses\\/by\\-sa\\/*)'%' OR '.join('"%s"'%c for c in noms)
    docs=lire('https://archive.org/advancedsearch.php?'+urllib.parse.urlencode([('q',req),('fl[]','identifier'),('fl[]','title'),('fl[]','creator'),('fl[]','licenseurl'),('fl[]','subject'),('fl[]','description'),('rows',8),('output','json')])).get('response',{}).get('docs',[])
    mes=noms_de(e)
    for d in docs:
        def txt(k):
            v=d.get(k,'');return ' '.join(map(str,v)) if isinstance(v,list) else str(v)
        titre=txt('title');desc=html.unescape(re.sub('<[^>]+>',' ',txt('description')))[:600];tout=' '.join([titre,desc,txt('subject')])
        nm=nomme(mes,titre)
        if not nm or VOIX.search(tout) or OEUVRE.search(tout) or MULTI.search(tout):continue
        # un nom court peut être un mot courant : il faut un contexte musical
        if not re.search(r'instrument|music|musique|solo|flute|drum|string|sound|percussion|folk|traditional',tout,re.I):continue
        lic=d.get('licenseurl','');m=re.search(r'licenses/(by(-sa)?)/([\d.]+)',lic)
        lic=('CC %s %s'%(m[1].upper(),m[3])) if m else 'Domaine public'
        meta=lire('https://archive.org/metadata/'+d['identifier'])
        f=[x for x in meta.get('files',[]) if x['name'].lower().endswith('.mp3')]
        if not f or len(f)>3 or int(float(f[0].get('size',0) or 0))>15_000_000:continue
        u='https://archive.org/download/%s/%s'%(d['identifier'],urllib.parse.quote(f[0]['name']))
        page='https://archive.org/details/'+d['identifier']
        if page in VUS:continue
        bons[q].append({'titre':titre,'desc':desc,'url':u,'mp3':u,'page':page,'credit':txt('creator')[:120] or 'auteur non indiqué','licence':lic,'duree':0,'preuve':'Le titre de l’enregistrement sur Internet Archive nomme l’instrument','nomme_titre':True})
        if len(bons[q])>=3:break
    if n%100==0:print('archive',n,len(bons),flush=True)
ecrire('sons2_candidats.json',bons);commit('Sons 2 : candidats')
# écoute automatique : voix, autres instruments
w_=classifieur();tmp=pathlib.Path(tempfile.mkdtemp());res={}
for n,(q,l) in enumerate(bons.items()):
    lab=E[q].get('labels',{});desc=E[q].get('descriptions',{})
    fiche={'nom':(lab.get('fr') or lab.get('en') or {}).get('value',''),'type':(desc.get('fr') or {}).get('value','')+' '+(desc.get('en') or {}).get('value','')}
    for s in l:
        texte=s['titre']+' '+s.get('desc','');f=tmp/'son'
        if MULTI.search(texte) or CHANT.search(texte):continue
        if not telecharger(s.get('mp3') or s['url'],f):continue
        w=w_(f)
        if not w:continue
        pb,(a,b)=analyser(w,fiche)
        x={k:s[k] for k in s if k!='nomme_titre'};x['nom']=fiche['nom'];x['duree']=x.get('duree') or round(w[-1][0]+1)
        # classes dominantes, pour le tri à la main
        c=collections.Counter()
        for _,sc in w:
            for k,v in sc.items():c[k]+=v
        x['entendu']=[[k,round(v/len(w),2)] for k,v in c.most_common(5)]
        if not pb:x['ecoute']='Instrument seul d’après l’analyse automatique'
        elif b-a>=6:x['ecoute']='Passage où l’instrument est seul, d’après l’analyse automatique';x['debut']=round(a,1);x['fin']=round(b,1)
        else:continue
        res.setdefault(q,[]).append(x)
    if n%25==0:print('écouté',n,'/',len(bons),len(res),flush=True);ecrire('sons2.json',res)
ecrire('sons2.json',res);commit('Sons 2 : écoute terminée');print(len(res))
