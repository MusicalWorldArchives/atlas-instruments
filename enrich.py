"""Enrichit les fiches (autres noms, classement, matériaux, chapitres de Wikipédia en français)
et ajoute des instruments manquants. Tout vient de Wikidata, Wikipédia et Wikimedia Commons."""
import json,re,time,html,pathlib,subprocess,tempfile,urllib.request,urllib.parse,urllib.error
UA='AtlasInstruments/3.0 (https://github.com/MusicalWorldArchives/atlas-instruments)'
D=pathlib.Path('data/enrich')
def api(site,**p):
    p.update(format='json',formatversion=2,maxlag=5)
    for i in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'https://{site}/w/api.php',urllib.parse.urlencode(p).encode(),{'User-Agent':UA}),timeout=60) as r:j=json.load(r)
            if j.get('error',{}).get('code') not in('maxlag','ratelimited'):time.sleep(.2);return j
            time.sleep(8*(i+1))
        except urllib.error.HTTPError as e:
            print('HTTP',e.code,site,flush=True);time.sleep(min(int(e.headers.get('Retry-After') or 0) or 10*(i+1),120))
        except Exception as e:print(e,flush=True);time.sleep(8*(i+1))
    print('abandon',site,flush=True);return {}
def commit(m):
    subprocess.run('git add data/enrich && (git diff --cached --quiet || (git commit -qm "%s" && git push -q origin HEAD:enrichir))'%m,shell=True)
def ecrire(n,v):(D/n).write_text(json.dumps(v,ensure_ascii=False))
def lots(l,n):
    l=list(l)
    for i in range(0,len(l),n):yield l[i:i+n]
net=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',s or ''))).strip()

def entites(q,props='labels|descriptions|aliases|claims|sitelinks'):
    res={}
    for lot in lots(q,50):
        res.update(api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props=props,languages='fr|en|mul').get('entities',{}))
    return res
def vals(e,p):
    out=[]
    for c in e.get('claims',{}).get(p,[]):
        v=c.get('mainsnak',{}).get('datavalue',{}).get('value')
        if v is not None and c.get('rank')!='deprecated':out.append(v)
    return out
def nom(e,k='labels'):
    l=e.get(k,{})
    for x in('fr','mul','en'):
        if x in l:return l[x]['value']
    return ''

STOP=re.compile(r'^(voir aussi|notes?|r[ée]f[ée]rences?|notes et r[ée]f[ée]rences|bibliographie|liens? externes?|articles? connexes?|annexes?|discographie|galerie|sources?|m[ée]diagraphie|vid[ée]ographie|filmographie|instrumentistes|interpr[èe]tes|facteurs|joueurs|musiciens|r[ée]pertoire)\b',re.I)
def couper(t,n):
    if len(t)<=n:return t
    t=t[:n];i=max(t.rfind('. '),t.rfind('.\n'))
    return t[:i+1] if i>200 else ''
def chapitres(txt):
    """Rend (introduction, [[titre, texte], ...]) à partir d'un extrait avec titres == ==."""
    parts=re.split(r'^\s*(={2,4})\s*(.*?)\s*\1\s*$',txt,flags=re.M)
    intro=parts[0].strip();out=[];saute=0
    for i in range(1,len(parts),3):
        niv,t,c=len(parts[i]),parts[i+1],parts[i+2].strip()
        if saute and niv>saute:continue
        saute=niv if STOP.match(t) else 0
        if saute or len(c)<80 or '\\displaystyle' in c:continue
        c=couper(c,1400)
        if c:out.append([t,c])
    total=0;g=[]
    for t,c in out[:6]:
        total+=len(c)
        if total>5000:break
        g.append([t,c])
    return couper(intro,1500),g

def infos(E):
    refs={v['id'] for e in E.values() for v in vals(e,'P186') if isinstance(v,dict)}
    R=entites(refs,'labels')
    out={}
    for q,e in E.items():
        n=nom(e)
        al=[a['value'] for a in e.get('aliases',{}).get('fr',[])][:8]
        al=[a for a in al if a.casefold()!=n.casefold()]
        x={}
        if al:x['al']=al
        hs=[v for v in vals(e,'P1762') if isinstance(v,str)]
        if hs:x['hs']=hs[0]
        m=[R.get(v['id'],{}).get('labels',{}).get('fr',{}).get('value') for v in vals(e,'P186') if isinstance(v,dict)]
        m=[a for a in m if a]
        if m:x['mat']=m[:8]
        out[q]=x
    return out

def articles(E,out):
    todo=[(q,e['sitelinks']['frwiki']['title']) for q,e in E.items() if 'frwiki' in e.get('sitelinks',{})]
    print(len(todo),'articles en français',flush=True)
    for n,(q,t) in enumerate(todo):
        p=api('fr.wikipedia.org',action='query',titles=t,prop='extracts',explaintext=1,exsectionformat='wiki',redirects=1).get('query',{}).get('pages',[{}])
        intro,ch=chapitres(p[0].get('extract') or '')
        x=out.setdefault(q,{});x['fr']=t
        if intro:x['intro']=intro
        if ch:x['ch']=ch
        if n%100==0:print('article',n,flush=True);ecrire('infos.json',out);commit('Enrichissement : articles')

def fichier(noms):
    res={}
    for lot in lots(noms,40):
        j=api('commons.wikimedia.org',action='query',titles='|'.join('File:'+f for f in lot),prop='imageinfo|videoinfo',iiprop='url|extmetadata|mime',iiurlwidth=1280,viprop='derivatives')
        N={x['to']:x['from'] for x in j.get('query',{}).get('normalized',[])}
        for p in j.get('query',{}).get('pages',[]):
            i=(p.get('imageinfo') or [None])[0]
            if not i:continue
            m=i.get('extmetadata',{});g=lambda k:net(m.get(k,{}).get('value'))
            lic=g('LicenseShortName')
            if not lic or re.search(r'fair use|non-free',lic,re.I):continue
            cle=N.get(p['title'],p['title']).removeprefix('File:')
            mp3=next((d['src'] for d in (p.get('videoinfo') or [{}])[0].get('derivatives',[]) if d.get('type')=='audio/mpeg'),'')
            res[cle]={'url':i['url'],'vignette':i.get('thumburl',''),'page':i['descriptionurl'],'credit':g('Artist')[:120] or 'auteur non précisé','licence':lic,'mime':i.get('mime',''),'desc':g('ImageDescription')[:300],'mp3':mp3}
    return res

def neufs(dem):
    deja=set(dem['qids']);qs={}
    for lot in lots(dem['titres'],40):
        j=api('fr.wikipedia.org',action='query',titles='|'.join(lot),prop='pageprops',ppprop='wikibase_item',redirects=1).get('query',{})
        for p in j.get('pages',[]):
            q=p.get('pageprops',{}).get('wikibase_item')
            if not q:print('introuvable :',p.get('title'),flush=True)
            elif q in deja:print('déjà présent :',p['title'],flush=True)
            else:qs[q]=p['title']
    E=entites(qs);I=infos(E);articles(E,I)
    pays=entites({v['id'] for e in E.values() for p in('P495','P17') for v in vals(e,p)},'labels|claims')
    img={};son={}
    for q,e in E.items():
        t=e.get('sitelinks',{}).get('frwiki',{}).get('title',qs[q])
        c=[f for f in vals(e,'P18')][:1]
        p=api('fr.wikipedia.org',action='query',titles=t,prop='pageimages|images',piprop='name',pilicense='free',imlimit=80,redirects=1).get('query',{}).get('pages',[{}])[0]
        if p.get('pageimage'):c.append(p['pageimage'])
        img[q]=c
        aud=[(f,'Désigné comme le son de cet instrument sur Wikidata') for f in vals(e,'P51')]
        noms=[s.casefold() for s in [t.split(' (')[0],nom(e)]+[e.get('labels',{}).get('en',{}).get('value','')] if len(s)>=4]
        for i in p.get('images',[]):
            f=i['title'].split(':',1)[1]
            if re.search(r'\.(ogg|oga|wav|mp3|flac|mid)$',f,re.I) and not f.lower().endswith('.mid') and any(s in f.casefold() for s in noms) and not re.match(r'(fr|en|de|ll-q)\b|.*pronunciation',f,re.I):
                aud.append((f,'Fichier de l’article Wikipédia, nommé d’après l’instrument'))
        son[q]=list(dict(aud).items())[:5]
    F=fichier({f.replace('_',' ') for l in img.values() for f in l}|{f for l in son.values() for f,_ in l})
    res=[]
    for q,e in E.items():
        codes=[]
        for p in('P495','P17'):
            for v in vals(e,p):
                for c in vals(pays.get(v['id'],{}),'P299'):
                    n=pays[v['id']]['labels']
                    codes.append([c,(n.get('fr') or n.get('mul') or n.get('en'))['value']])
            if codes:break
        ph=next((F[f.replace('_',' ')] for f in img[q] if f.replace('_',' ') in F and F[f.replace('_',' ')]['mime'] in('image/jpeg','image/png')),None)
        sons=[dict(F[f],titre=f,preuve=pr) for f,pr in son[q] if f in F]
        res.append({'q':q,'n':re.sub(r' \(.*\)$','',e.get('sitelinks',{}).get('frwiki',{}).get('title',qs[q])),'desc':e.get('descriptions',{}).get('fr',{}).get('value',''),'pays':codes[:6],'photo':ph,'sons':sons,**I.get(q,{})})
    ecrire('neufs.json',res);commit('Enrichissement : nouveaux instruments')
    print(len(res),'nouveaux,',sum(bool(x['photo']) for x in res),'avec photo,',sum(bool(x['sons']) for x in res),'avec son candidat',flush=True)
    ecouter(res)

def ecouter(res):
    """Ne garde que les extraits où l'instrument est seul (voix admise)."""
    import ecoute as ec
    C=ec.classifieur();tmp=pathlib.Path(tempfile.mkdtemp())/'son';out={}
    for x in res:
        for s in x['sons']:
            m=ec.MULTI.search(s['titre']+' '+s['desc'])
            if m:print('écarté',x['n'],s['titre'],m.group(0));continue
            if not ec.telecharger(s['mp3'] or s['url'],tmp):continue
            w=C(tmp)
            if not w:continue
            pb,(a,b)=ec.analyser(w,{'nom':x['n'],'type':x['desc'],'origine':x.get('intro','')})
            v={k:s[k] for k in('url','page','credit','licence','mp3','titre','preuve')};v['duree']=round(w[-1][0]+1)
            if not pb:v['ecoute']='Instrument seul d’après l’analyse automatique'
            elif b-a>=6:v.update(ecoute='Passage où l’instrument est seul, d’après l’analyse automatique',debut=round(a,1),fin=round(b,1))
            elif set(pb)<={'voix'}:v['ecoute']='L’instrument avec des voix'
            else:print('écarté',x['n'],s['titre'],pb);continue
            out.setdefault(x['q'],[]).append(v)
    ecrire('sons.json',out);commit('Enrichissement : sons')
    print(len(out),'nouveaux avec son')

dem=json.load(open(D/'demande.json'))
neufs(dem)
E=entites(dem['qids']);print(len(E),'fiches lues',flush=True)
I=infos(E);ecrire('infos.json',I);commit('Enrichissement : données')
articles(E,I);ecrire('infos.json',I);commit('Enrichissement terminé')
print('avec autres noms',sum('al' in x for x in I.values()),'classées',sum('hs' in x for x in I.values()),'matériaux',sum('mat' in x for x in I.values()),'chapitres',sum('ch' in x for x in I.values()))
