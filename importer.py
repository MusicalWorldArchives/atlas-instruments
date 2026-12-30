#!/usr/bin/env python3
"""Importe les instruments peu connus, pays par pays. Reprend là où il s'est arrêté."""
import json,os,re,sys,time,unicodedata,urllib.parse,urllib.request,pathlib,html
UA='AtlasInstruments/3.0 (https://github.com/%s)'%os.getenv('GITHUB_REPOSITORY','atlas-local')
SEUIL=int(os.getenv('SEUIL','45'))  # nombre maximal de Wikipédias : au-delà, instrument jugé connu
D=pathlib.Path('data/wikidata')
LANGUES=['fr','en','es','de','it','pt','ca','nl','ru','uk','pl','sv','no','tr','id','ms','vi','zh','ja','ko','ar','fa','hi','bn','ta']
LIBELLES=','.join(['fr','en','mul']+LANGUES[2:])
CONNUS=r"\b(violon|violin|alto|viola|violoncelle|cello|contrebasse|double bass|piano|fl[uû]te traversi[eè]re|piccolo|hautbois|oboe|clarinet\w*|basson|bassoon|cor d'harmonie|french horn|trompette|trumpet|trombone|tuba|timbales?|timpani|harpe de concert|pedal harp|orgue|organ|guitare|guitar|batterie|drum kit|saxophone|synth\w*|accord[eé]on|accordion|harmonica|ukul[eé]l[eé]|banjo|xylophone|triangle|cymbales?)\b"

def get(url,params,essais=6):
    req=urllib.request.Request(url,data=urllib.parse.urlencode(params).encode(),headers={'User-Agent':UA})
    for essai in range(essais):
        try:
            with urllib.request.urlopen(req,timeout=90) as r:
                time.sleep(1);return json.load(r)
        except Exception as e:
            print('nouvel essai :',e)
            if essai<essais-1:time.sleep(10*(essai+1))
    raise RuntimeError('Service Wikimedia indisponible, relancez plus tard.')
def sparql(q):return [{k:v['value'] for k,v in b.items()} for b in get('https://query.wikidata.org/sparql',{'query':q,'format':'json'},3)['results']['bindings']]
def lots(l,n):
    for i in range(0,len(l),n):yield l[i:i+n]
def slug(s):return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')
def valeurs(ids):return 'VALUES ?i {'+' '.join('wd:'+i for i in ids)+'}'
def par_lots(ids,n,requete):
    """Si le serveur refuse un lot (trop lourd), on le coupe en deux au lieu d'abandonner le pays."""
    res=[]
    for lot in lots(ids,n):
        try:res+=sparql(requete(lot))
        except RuntimeError:
            if len(lot)==1:print('élément ignoré :',lot[0]);continue
            res+=par_lots(lot,(len(lot)+1)//2,requete)
    return res

def pays():
    """Trois temps, en petites requêtes : les instruments, puis leurs pays par lots."""
    ids=[r['i'].rsplit('/',1)[1] for r in sparql('SELECT DISTINCT ?i WHERE{?i wdt:P279+ wd:Q34379.}')]
    print(len(ids),'types d’instruments dans Wikidata')
    res={}
    for lot in lots(ids,250):
        for r in sparql('SELECT ?i ?p ?iso ?pLabel WHERE{'+valeurs(lot)+' ?i wikibase:sitelinks ?n. FILTER(?n<=%d) ?i wdt:P495|wdt:P17|wdt:P2341 ?x. ?x wdt:P17? ?p. ?p wdt:P299 ?iso. SERVICE wikibase:label{bd:serviceParam wikibase:language "fr,en". ?p rdfs:label ?pLabel.}}'%SEUIL):
            p=res.setdefault(r['iso'],{'iso':r['iso'],'pLabel':r.get('pLabel',r['iso']),'ids':set()})
            p['ids'].add(r['i'].rsplit('/',1)[1])
    places=set().union(*[p['ids'] for p in res.values()]) if res else set()
    autres=set()
    for lot in lots([i for i in ids if i not in places],300):
        autres|={r['i'].rsplit('/',1)[1] for r in sparql('SELECT ?i WHERE{'+valeurs(lot)+' ?i wikibase:sitelinks ?n. FILTER(?n<=%d) FILTER(?n>0 || EXISTS{?i wdt:P18 ?x})}'%SEUIL)}
    res['000']={'iso':'000','pLabel':'Pays non précisé','ids':autres}
    return list(res.values())

def medias(noms):
    """Auteur et licence de chaque fichier Commons ; seuls les fichiers libres sont gardés."""
    res={}
    for lot in lots(sorted(noms),40):
        r=get('https://commons.wikimedia.org/w/api.php',{'action':'query','format':'json','prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':900,'titles':'|'.join('File:'+n for n in lot)})['query']
        retour={n['to']:n['from'] for n in r.get('normalized',[])}
        for p in r['pages'].values():
            if 'imageinfo' not in p:continue
            i=p['imageinfo'][0];m=i.get('extmetadata',{})
            val=lambda k:html.unescape(re.sub('<[^>]+>','',m.get(k,{}).get('value',''))).strip()
            lic=val('LicenseShortName')
            if not re.match(r'(CC|Public domain|GFDL)',lic,re.I):continue
            if not val('Artist') and lic.upper().startswith('CC BY'):continue
            titre=retour.get(p['title'],p['title']).split(':',1)[1]
            res[titre]={'url':i.get('thumburl') or i['url'],'page':i['descriptionurl'],'credit':val('Artist') or 'auteur non indiqué','licence':lic}
    return res

def traiter(p):
    rows=par_lots(sorted(p['ids']),80,lambda lot:'''SELECT ?i ?iLabel ?iDescription ?img ?son ?typeLabel ?peupleLabel WHERE{ %s
 OPTIONAL{?i wdt:P18 ?img} OPTIONAL{?i wdt:P51 ?son} OPTIONAL{?i wdt:P279 ?type} OPTIONAL{?i wdt:P2341 ?peuple}
 SERVICE wikibase:label{bd:serviceParam wikibase:language "%s". ?i rdfs:label ?iLabel; schema:description ?iDescription. ?type rdfs:label ?typeLabel. ?peuple rdfs:label ?peupleLabel.}}'''%(valeurs(lot),LIBELLES))
    articles={}
    for r in par_lots(sorted(p['ids']),150,lambda lot:'SELECT ?i ?a WHERE{'+valeurs(lot)+' ?a schema:about ?i.}'):
        m=re.match(r'https://([a-z-]+)\.wikipedia\.org/',r['a'])
        if not m:continue
        lg={'nb':'no'}.get(m[1],m[1])
        if lg in LANGUES:articles.setdefault(r['i'].rsplit('/',1)[1],{})[lg]=r['a']
    fiches={}
    for r in rows:
        k=r['i'].rsplit('/',1)[1]
        f=fiches.setdefault(k,{'qid':k,'nom':r['iLabel'],'desc':r.get('iDescription',''),'types':set(),'peuples':set(),'art':sorted(articles.get(k,{}).items(),key=lambda x:LANGUES.index(x[0])),'img':None,'son':None})
        for cle,col in(('img','img'),('son','son')):
            if r.get(col):f[cle]=urllib.parse.unquote(r[col].rsplit('/',1)[1])
        if r.get('typeLabel'):f['types'].add(r['typeLabel'])
        if r.get('peupleLabel'):f['peuples'].add(r['peupleLabel'])
    garde=[f for f in fiches.values() if (f['art'] or f['img']) and not re.fullmatch(r'Q\d+',f['nom']) and not re.search(CONNUS,f['nom'],re.I)
           and not any(re.search(r'guitare [eé]lectrique|electric guitar|synth|piano',t,re.I) for t in f['types'])]
    titre=lambda u:urllib.parse.unquote(u.rsplit('/wiki/',1)[1]).replace('_',' ')
    def wiki(lang,titres,extra):
        res={}
        for lot in lots(titres,20):
            r=get(f'https://{lang}.wikipedia.org/w/api.php',{'action':'query','format':'json','titles':'|'.join(lot),**extra})['query']
            res.update({x['title']:x for x in r['pages'].values()})
        return res
    textes={}
    premiers={}
    for f in garde:
        if f['art']:premiers.setdefault(f['art'][0][0],[]).append(f)
    for lang,groupe in premiers.items():
        pages=wiki(lang,[titre(f['art'][0][1]) for f in groupe],{'prop':'extracts|pageimages','exintro':1,'explaintext':1,'exlimit':20,'piprop':'name','pilimit':20})
        for f in groupe:
            x=pages.get(titre(f['art'][0][1]),{})
            if x.get('extract'):textes[f['qid']]=(lang,x['extract'])
            f['img']=f['img'] or x.get('pageimage')
    lib=medias({f[c] for f in garde for c in('img','son') if f[c]})
    out=[]
    for f in garde:
        lang,t=textes.get(f['qid'],('',''))
        src=[['Wikidata','https://www.wikidata.org/wiki/'+f['qid']]]+[[f'Wikipédia ({l})',u] for l,u in f['art'][:3]]
        out.append({'slug':slug(f['nom'])+'-'+f['qid'].lower(),'nom':f['nom'][:1].upper()+f['nom'][1:],'pays':p['iso'],'region':', '.join(sorted(f['peuples'])),
          'type':', '.join(sorted(f['types'])[:2]),'origine':f['desc'],'histoire':[x for x in t.split('\n') if x.strip()],'extrait':lang,
          'image':lib.get(f['img']),'son':lib.get(f['son']),'sources':src})
    return out

if __name__=='__main__':
    D.mkdir(parents=True,exist_ok=True);S=pathlib.Path('data/suivi.json')
    suivi=json.loads(S.read_text()) if S.exists() else {}
    if suivi.get('version')!=4:
        suivi={'version':4,'traites':{},'noms':suivi.get('noms',{})}
    debut=time.time()
    for p in sorted(pays(),key=lambda p:p['pLabel']):
        if p['iso'] in suivi['traites']:continue
        if time.time()-debut>int(os.getenv('DUREE_MAX','9000')):print('Pause : relancez pour continuer.');break
        try:fiches=traiter(p)
        except Exception as e:print(p['pLabel'],'à reprendre :',e);continue
        (D/f"{p['iso']}.json").write_text(json.dumps(fiches,ensure_ascii=False))
        suivi['traites'][p['iso']]=len(fiches);suivi['noms'][p['iso']]=p['pLabel'];S.write_text(json.dumps(suivi,ensure_ascii=False,indent=1))
        print(p['pLabel'],len(fiches),'fiches | total',sum(suivi['traites'].values()))
