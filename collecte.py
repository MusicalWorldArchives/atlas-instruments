#!/usr/bin/env python3
"""Cherche de nouveaux instruments (avec photo libre) et des sons libres, sans toucher au site en ligne.
Un son n'est gardé que s'il est rattaché à l'instrument par une source : sa fiche Wikidata,
son article Wikipédia ou sa catégorie Wikimedia Commons. L'origine du rattachement est notée."""
import json,re,time,glob,html,os,subprocess,urllib.parse,urllib.request,urllib.error,pathlib,collections
from importer import LANGUES,CONNUS,SEUIL,slug,UA
D=pathlib.Path('data/collecte');D.mkdir(parents=True,exist_ok=True)
src=open('build.py').read()
GENTILES={};exec(src[src.index('GENTILES={'):src.index('GENTILES={c:')])
GENTILES={c:re.compile(r'(?<![\w-])('+m+r')(?![\w-])',re.I) for c,m in GENTILES.items()}
HORS=re.compile(r'sir[eè]n|alarm|turntable|electronic|électronique|synth|software|logiciel|company|entreprise|manufacturer|brand|marque|album|film|band\b|musician|musicien|festival',re.I)
INSTR=re.compile(r'instrument|drum|tambour|flute|flûte|lute|luth|zither|cithare|lyre|harp|rattle|hochet|bell\b|cloche|gong|horn|trumpet|trompe|fiddle|vièle|oboe|hautbois|bagpipe|cornemuse|xylophone|idiophone|chordophone|aerophone|membranophone|percussion|whistle|sifflet|pipe|reed|anche|cymbal',re.I)

def api(site,**p):
    p.update(format='json')
    req=urllib.request.Request(f'https://{site}/w/api.php',data=urllib.parse.urlencode(p).encode(),headers={'User-Agent':UA})
    for essai in range(6):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                j=json.load(r)
            if j.get('error',{}).get('code') in('maxlag','ratelimited','readonly'):print('refus',j['error']['code'],flush=True);time.sleep(10*(essai+1));continue
            time.sleep(.25);return j
        except urllib.error.HTTPError as e:
            attente=int(e.headers.get('Retry-After') or 0) or 15*(essai+1);print('HTTP',e.code,site,'attente',attente,flush=True);time.sleep(min(attente,120))
        except Exception as e:
            print('nouvel essai',site,e,flush=True);time.sleep(10*(essai+1))
    print('abandon d’une requête',site,p.get('titles','')[:80],flush=True);return {}
def suite(site,**p):
    while True:
        j=api(site,**p);yield j
        if 'continue' not in j:return
        p.update(j['continue'])
def lots(l,n):
    l=list(l)
    for i in range(0,len(l),n):yield l[i:i+n]
def commit(msg):
    subprocess.run('git add data/collecte && (git diff --cached --quiet || (git commit -qm "%s" && git pull -q --rebase && git push -q))'%msg,shell=True)
def ecrire(nom,v):(D/nom).write_text(json.dumps(v,ensure_ascii=False))

def entites(qids):
    res={}
    for n,lot in enumerate(lots(qids,50)):
        res.update(api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='labels|descriptions|claims|sitelinks').get('entities',{}))
        if n%20==0:print('entités',len(res),flush=True)
    return res
def vals(e,p):
    out=[]
    for c in e.get('claims',{}).get(p,[]):
        v=c.get('mainsnak',{}).get('datavalue',{}).get('value')
        if v is not None:out.append(v['id'] if isinstance(v,dict) and 'id' in v else v)
    return out
def articles(e):
    return {k[:-4].replace('_','-').replace('nb','no'):v['title'] for k,v in e.get('sitelinks',{}).items() if k.endswith('wiki') and k!='commonswiki'}

def libres(noms,sorte):
    """Détails des fichiers Commons sous licence libre (images ou sons)."""
    res={}
    for n,lot in enumerate(lots(sorted(noms),40)):
        q=api('commons.wikimedia.org',action='query',prop='imageinfo',iiprop='url|extmetadata|mediatype|size',iiurlwidth=960,titles='|'.join('File:'+x for x in lot)).get('query',{})
        retour={x['to']:x['from'] for x in q.get('normalized',[])}
        for p in q.get('pages',{}).values():
            if 'imageinfo' not in p:continue
            i=p['imageinfo'][0];m=i.get('extmetadata',{})
            val=lambda k:html.unescape(re.sub('<[^>]+>','',str(m.get(k,{}).get('value','')))).strip()
            lic=val('LicenseShortName')
            if not re.match(r'(CC|Public domain|GFDL)',lic,re.I) or (not val('Artist') and lic.upper().startswith('CC BY')):continue
            if (sorte=='son')!=(i.get('mediatype')=='AUDIO'):continue
            url=i['url'] if sorte=='son' else (i.get('thumburl') or i['url'])
            res[retour.get(p['title'],p['title']).split(':',1)[1]]={'url':url.split('?')[0],'page':i['descriptionurl'],'credit':val('Artist')[:120] or 'auteur non indiqué','licence':lic,'duree':round(i.get('duration',0))}
        if n%25==0:print(sorte,len(res),flush=True)
    return res

AUDIO=re.compile(r'\.(ogg|oga|wav|mp3|flac|opus)$',re.I)
PARLE=re.compile(r'^(LL-Q|(fr|en|de|es|it|nl|pt|ru|pl|sv|ja|zh|ko|ar|uk|ca|tr|vi|hi|bn|ta|fa|id|ms|no)(-[a-z]{2,3})?[-_ ])|pronunc|prononc|spoken|wikipedia|\bipa\b|anthem|hymne',re.I)
def chercher_sons(E,etiquette):
    """E : {qid: entité Wikidata}. Rend {qid: [sons]}."""
    cand=collections.defaultdict(dict)  # qid -> fichier -> origine
    def ajoute(q,f,origine):
        f=f.replace('_',' ')
        if AUDIO.search(f) and not PARLE.search(f):cand[q].setdefault(f,origine)
    for q,e in E.items():
        for f in vals(e,'P51'):ajoute(q,f,'fiche Wikidata de l’instrument')
    parlang=collections.defaultdict(dict)
    for q,e in E.items():
        for l,t in articles(e).items():
            if l in LANGUES:parlang[l][t]=q
    for l,titres in parlang.items():
        print(etiquette,'articles',l,len(titres),flush=True)
        for lot in lots(titres,20):
            for j in suite(f'{l}.wikipedia.org',action='query',prop='images',imlimit=500,titles='|'.join(lot)):
                q_=j.get('query',{});retour={x['to']:x['from'] for x in q_.get('normalized',[])}
                for p in q_.get('pages',{}).values():
                    qid=titres.get(retour.get(p.get('title'),p.get('title')))
                    for im in p.get('images',[]):
                        if qid:ajoute(qid,im['title'].split(':',1)[1],f'article Wikipédia ({l}) de l’instrument')
    cats={q:vals(e,'P373')[0] for q,e in E.items() if vals(e,'P373')}
    print(etiquette,'catégories Commons',len(cats),flush=True)
    for n,(q,c) in enumerate(cats.items()):
        j=api('commons.wikimedia.org',action='query',list='categorymembers',cmtitle='Category:'+c,cmtype='file|subcat',cmlimit=500)
        for m in j.get('query',{}).get('categorymembers',[]):
            if m['ns']==6:ajoute(q,m['title'][5:],'catégorie Wikimedia Commons de l’instrument')
            elif re.search(r'audio|sound|music|recording',m['title'],re.I):
                k=api('commons.wikimedia.org',action='query',list='categorymembers',cmtitle=m['title'],cmtype='file',cmlimit=100)
                for x in k.get('query',{}).get('categorymembers',[]):ajoute(q,x['title'][5:],'catégorie Wikimedia Commons de l’instrument')
        if n%200==0:print(etiquette,'catégorie',n,flush=True)
    # un fichier rattaché à trop d'instruments n'est pas caractéristique : on l'écarte
    emploi=collections.Counter(f for d in cand.values() for f in d)
    infos=libres({f for d in cand.values() for f in d if emploi[f]<=4},'son')
    res={}
    for q,d in cand.items():
        l=[dict(infos[f],titre=f.rsplit('.',1)[0],lien=o) for f,o in d.items() if f in infos][:6]
        if l:res[q]=l
    return res

def est_un_instrument(E):
    """Remonte les classes Wikidata : seuls les éléments qui descendent d'« instrument de musique » sont gardés."""
    parents={q:set(vals(e,'P279')+vals(e,'P31')) for q,e in E.items()}
    frontiere={p for l in parents.values() for p in l}
    for niveau in range(9):
        a_lire=[q for q in frontiere if q not in parents and q!='Q34379']
        if not a_lire:break
        for lot in lots(a_lire,50):
            r=api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='claims').get('entities',{})
            for q,e in r.items():parents[q]=set(vals(e,'P279'))
        print('classes, niveau',niveau,len(a_lire),flush=True)
        frontiere={p for q in a_lire for p in parents.get(q,())}
    oui={'Q34379'}
    while True:
        plus={q for q,l in parents.items() if q not in oui and l&oui}
        if not plus:return {q for q in E if q in oui}
        oui|=plus

def parcourir(site,racines,prof,pays_de):
    """Parcourt un arbre de catégories ; rend {qid: (pays, image de l'article)}."""
    vus,file,res=set(),[(r,0,'') for r in racines],{}
    while file:
        cat,n,pays=file.pop(0)
        if cat in vus:continue
        vus.add(cat)
        for c,m in GENTILES.items():
            if m.search(cat.split(':',1)[-1]):pays=c;break
        for j in suite(site,action='query',generator='categorymembers',gcmtitle=cat,gcmtype='page|subcat',gcmlimit=50,prop='pageprops|pageimages',piprop='name',pilimit=50):
            for p in j.get('query',{}).get('pages',{}).values():
                if p.get('ns')==14:
                    if n<prof and not re.search(r'player|maker|manufactur|compan|festival|album|people|museum|joueur|facteur|fabricant|luthier',p['title'],re.I):file.append((p['title'],n+1,pays))
                elif p.get('ns')==0:
                    q=p.get('pageprops',{}).get('wikibase_item')
                    if q:
                        a=res.get(q,('',None));res[q]=(a[0] or (pays if pays_de else ''),a[1] or p.get('pageimage'))
        if len(vus)%100==0:print(site,len(vus),'catégories',len(res),'articles',flush=True)
    print(site,'terminé :',len(res),'articles',flush=True);return res

def main():
    connus={};
    for p in glob.glob('data/wikidata/*.json'):
        for f in json.load(open(p)):
            m=re.search(r'-q(\d+)$',f['slug'])
            if m:connus['Q'+m[1]]=f
    print(len(connus),'instruments déjà connus',flush=True)
    E=entites(connus)
    ecrire('sons.json',chercher_sons(E,'existants'));commit('Collecte : sons des instruments existants')

    # Catégories « instruments par pays » dans toutes les langues qui en ont
    trouves={}
    racines=collections.defaultdict(list)
    for titre in('Category:Musical instruments by nationality','Category:Musical instruments by country'):
        for p in api('en.wikipedia.org',action='query',prop='pageprops',titles=titre).get('query',{}).get('pages',{}).values():
            q=p.get('pageprops',{}).get('wikibase_item')
            if q:
                for l,t in articles(entites([q]).get(q,{})).items():
                    if l in LANGUES:racines[l].append(t)
            if 'missing' not in p:racines['en'].append(titre)
    print('racines',dict(racines),flush=True)
    for l,r in racines.items():
        for q,(pays,img) in parcourir(f'{l}.wikipedia.org',r,3,True).items():
            a=trouves.get(q,('',None));trouves[q]=(a[0] or pays,a[1] or img)
    for q,(pays,img) in parcourir('en.wikipedia.org',['Category:String instruments','Category:Woodwind instruments','Category:Brass instruments','Category:Percussion instruments','Category:Idiophones','Category:Membranophones','Category:Aerophones','Category:Chordophones','Category:Folk musical instruments','Category:Ancient musical instruments'],3,True).items():
        a=trouves.get(q,('',None));trouves[q]=(a[0] or pays,a[1] or img)
    # et ce que Wikidata classe selon Hornbostel-Sachs
    try:
        u='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':'SELECT DISTINCT ?i WHERE{?i wdt:P1762 ?h}','format':'json'})
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=90) as r:
            for b in json.load(r)['results']['bindings']:trouves.setdefault(b['i']['value'].rsplit('/',1)[1],('',None))
    except Exception as e:print('Hornbostel indisponible',e)
    # tout ce que Wikidata classe comme instrument, y compris les « exemples de », pas seulement les sous-types
    for requete in('SELECT DISTINCT ?i WHERE{?i wdt:P31/wdt:P279* wd:Q34379}','SELECT DISTINCT ?i WHERE{?i wdt:P279+ wd:Q34379}'):
        try:
            u='https://query.wikidata.org/sparql?'+urllib.parse.urlencode({'query':requete,'format':'json'})
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=120) as r:
                l=json.load(r)['results']['bindings']
            for b in l:trouves.setdefault(b['i']['value'].rsplit('/',1)[1],('',None))
            print('Wikidata :',len(l),flush=True)
        except Exception as e:print('requête Wikidata indisponible',e)
    nouveaux=[q for q in trouves if q not in connus and re.fullmatch(r'Q\d+',q)]
    print(len(nouveaux),'candidats nouveaux',flush=True)
    E2=entites(nouveaux)
    iso={}
    for lot in lots({v for e in E2.values() for p in('P495','P17','P2341') for v in vals(e,p)},50):
        for q,e in api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='claims').get('entities',{}).items():
            c=vals(e,'P299') or [x for y in vals(e,'P17')[:1] for x in []]
            if c:iso[q]=c[0]
    garde={};vrais=est_un_instrument(E2);sans_image=collections.Counter()
    print(len(vrais),'sont des instruments d’après Wikidata',flush=True)
    for q,e in E2.items():
        lab=e.get('labels',{});noms=lambda l:lab.get(l,{}).get('value')
        nom=noms('fr') or noms('mul') or noms('en') or next((v['value'] for v in lab.values()),None)
        desc=lambda l:e.get('descriptions',{}).get(l,{}).get('value','')
        d=desc('fr') or desc('en');art=articles(e)
        if not nom or len(art)>SEUIL or 'Q5' in vals(e,'P31'):continue
        if re.search(CONNUS,nom,re.I) or HORS.search(nom+' '+desc('en')):continue
        # modèles du commerce et objets uniques (tel orgue, telle cloche) : ce ne sont pas des types d'instruments
        if re.search(r'guitar|piano|synth|\bmodel\b|modèle|series of',desc('en')+' '+desc('fr'),re.I) or any(vals(e,p) for p in('P625','P176','P195','P276')):continue
        if q not in vrais and not vals(e,'P1762'):continue
        if re.search(r'organ stop|jeu d.orgue|drum (machine|computer)|ensemble|orchestr|composition|technique',nom+' '+desc('en')+' '+desc('fr'),re.I):continue
        pays=[iso[v] for p in('P495','P17','P2341') for v in vals(e,p) if v in iso] or ([trouves[q][0]] if trouves[q][0] else ['000'])
        img=(vals(e,'P18') or [trouves[q][1]])[0]
        if not img and vals(e,'P373'):
            j=api('commons.wikimedia.org',action='query',list='categorymembers',cmtitle='Category:'+vals(e,'P373')[0],cmtype='file',cmlimit=50)
            img=next((m['title'][5:] for m in j.get('query',{}).get('categorymembers',[]) if re.search(r'\.(jpe?g|png)$',m['title'],re.I)),None)
        if not img:sans_image['sans image']+=1;continue
        garde[q]={'nom':nom,'pays':pays[0],'desc':d,'img':img.replace('_',' '),'art':sorted([(l,t) for l,t in art.items() if l in LANGUES],key=lambda x:LANGUES.index(x[0]))}
    print(len(garde),'instruments retenus avant licences ;',sans_image['sans image'],'écartés faute d’image',flush=True)
    images=libres({f['img'] for f in garde.values()},'image')
    garde={q:f for q,f in garde.items() if f['img'] in images}
    premiers=collections.defaultdict(dict);textes={}
    for q,f in garde.items():
        if f['art']:premiers[f['art'][0][0]][f['art'][0][1]]=q
    for l,titres in premiers.items():
        for lot in lots(titres,20):
            qq=api(f'{l}.wikipedia.org',action='query',prop='extracts',exintro=1,explaintext=1,exlimit=20,titles='|'.join(lot)).get('query',{})
            for p in qq.get('pages',{}).values():
                if p.get('title') in titres and p.get('extract'):textes[titres[p['title']]]=(l,p['extract'])
    out=[]
    for q,f in garde.items():
        l,t=textes.get(q,('',''))
        liens=[['Wikidata','https://www.wikidata.org/wiki/'+q]]+[[f'Wikipédia ({a})',f'https://{a}.wikipedia.org/wiki/'+urllib.parse.quote(b.replace(' ','_'))] for a,b in f['art'][:3]]
        out.append({'slug':slug(f['nom'])+'-'+q.lower(),'nom':f['nom'][:1].upper()+f['nom'][1:],'pays':f['pays'],'region':'','type':f['desc'],'origine':f['desc'],
          'histoire':[x for x in t.split('\n') if x.strip()],'extrait':l,'image':images[f['img']],'son':None,'sources':liens})
    ecrire('nouveaux.json',out);commit('Collecte : %d nouveaux instruments'%len(out))
    print(len(out),'NOUVEAUX',flush=True)
    s2=chercher_sons({q:E2[q] for q in garde},'nouveaux')
    s=json.loads((D/'sons.json').read_text());s.update(s2);ecrire('sons.json',s)
    ecrire('bilan.json',{'nouveaux':len(out),'instruments_avec_son':len(s),'fichiers_son':sum(map(len,s.values()))})
    commit('Collecte : terminée')
    print('BILAN',(D/'bilan.json').read_text())
if __name__=='__main__':main()
