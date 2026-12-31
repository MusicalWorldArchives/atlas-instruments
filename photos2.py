"""Cherche des photos libres pour les fiches sans image. On ne retient que des fichiers
rattachés à la fiche Wikidata de l'instrument (article Wikipédia, catégorie Commons, « dépeint »)."""
import json,re,io,time,html,pathlib,subprocess,urllib.request,urllib.parse,urllib.error
from PIL import Image,ImageDraw
from importer import UA
D=pathlib.Path('data/photos2')
def lire(u,d=None,essais=6):
    for i in range(essais):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={'User-Agent':UA}),timeout=90) as r:return r.read()
        except Exception as e:
            if getattr(e,'code',0)==404:break
            time.sleep(10*(i+1))
    return None
def api(site,**p):
    p.update(format='json',formatversion=2,maxlag=5)
    for i in range(5):
        b=lire(f'https://{site}/w/api.php',urllib.parse.urlencode(p).encode())
        if b:
            try:j=json.loads(b)
            except ValueError:
                print('réponse illisible',site,flush=True);j=None
            if j is not None and j.get('error',{}).get('code')!='maxlag':return j
        time.sleep(8)
    return {}
def commit(m):
    subprocess.run('git add data/photos2 && git commit -qm "%s" && git push -q origin HEAD:photos2'%m,shell=True)
MAUVAIS=re.compile(r'\.(svg|gif|tif|pdf|djvu|ogg|webm)$|\b(map|locator|logo|flag|coat|icon|score|notation|diagram|stamp|signature|wappen|carte|partition)\b',re.I)
net=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',s or ''))).strip()
import unicodedata
def cle(s):return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',(s or '').lower()).encode('ascii','ignore').decode())
ECHECS=[0]
def met(u):
    if ECHECS[0]>=6:return {}
    try:
        with urllib.request.urlopen(urllib.request.Request('https://collectionapi.metmuseum.org/public/collection/v1/'+u,headers={'User-Agent':UA}),timeout=20) as r:j=json.load(r)
        ECHECS[0]=0;return j
    except Exception as e:
        if getattr(e,'code',0)!=404:
            ECHECS[0]+=1;print('Met refuse',getattr(e,'code',e),flush=True);time.sleep(3)
        return {}
def main():
    M=json.load(open(D/'manquants.json'));noms={}
    for i in range(0,len(M),50):
        lot=M[i:i+50]
        E=api('www.wikidata.org',action='wbgetentities',ids='|'.join(x['q'] for x in lot),props='labels|aliases').get('entities',{})
        for x in lot:
            e=E.get(x['q'],{});n=[x['n'],x['n'].split(' (')[0]]
            for l,v in e.get('labels',{}).items():
                if l in('en','fr','es','de','it','pt'):n.append(v['value'])
            n+=[a['value'] for a in e.get('aliases',{}).get('en',[])]
            seen=[];
            for v in n:
                if len(cle(v))>=4 and cle(v) not in [cle(a) for a in seen]:seen.append(v)
            noms[x['s']]=seen
    print('noms prêts',len(noms),flush=True)
    R={}
    def ajoute(x,c):R.setdefault(x['s'],{'n':x['n'],'q':x['q'],'t':x['t'],'c':[]})['c'].append(c)
    # 1. Metropolitan Museum : images du domaine public (CC0), nom exact exigé
    cache={}
    for i,x in enumerate(M):
        if ECHECS[0]>=6:break
        for nom in noms[x['s']][:3]:
            r=met('search?hasImages=true&departmentId=18&q='+urllib.parse.quote(nom));ids=(r.get('objectIDs') or [])[:12];pris=0
            for o in ids:
                if o not in cache:cache[o]=met(f'objects/{o}');time.sleep(.05)
                d=cache[o]
                if not d.get('isPublicDomain') or not d.get('primaryImageSmall'):continue
                titres=[d.get('title',''),d.get('objectName','')]
                titres+=[p for t in titres for p in re.split(r'[,;()]| or ',t)]
                if cle(nom) in {cle(t) for t in titres}:
                    ajoute(x,{'url':d['primaryImageSmall'],'page':d['objectURL'],'licence':'CC0','credit':'The Metropolitan Museum of Art','desc':' | '.join(v for v in(d.get('title'),d.get('objectName'),d.get('culture'),d.get('objectDate'),d.get('classification')) if v),'preuve':'Met'});pris+=1
                    if pris==2:break
            if pris:break
        if i%50==49:print('Met',i+1,len(R),flush=True)
    (D/'candidats.json').write_text(json.dumps(R,ensure_ascii=False));commit('Photos 2 : musée')
    # 2. Commons : le nom de l'instrument doit figurer dans le titre du fichier
    trouves={}
    for i,x in enumerate(M):
        if x['s'] in R:continue
        for nom in noms[x['s']][:3]:
            if len(cle(nom))<5:continue
            res=api('commons.wikimedia.org',action='query',list='search',srsearch=f'intitle:"{nom}" filetype:bitmap',srnamespace=6,srlimit=8).get('query',{}).get('search',[])
            f=[m['title'][5:] for m in res if cle(nom) in cle(m['title']) and not MAUVAIS.search(m['title'])]
            if f:trouves[x['s']]=(x,f[:4]);break
        if i%50==49:print('Commons',i+1,len(trouves),flush=True)
    tous=sorted({f for _,v in trouves.values() for f in v});info={}
    for i in range(0,len(tous),40):
        r=api('commons.wikimedia.org',action='query',titles='|'.join('File:'+n for n in tous[i:i+40]),prop='imageinfo',iiprop='url|size|mime|extmetadata',iiurlwidth=960)
        for p in r.get('query',{}).get('pages',[]):
            ii=(p.get('imageinfo') or [None])[0]
            if not ii:continue
            md=ii.get('extmetadata',{});lic=net(md.get('LicenseShortName',{}).get('value'))
            if not re.match(r'(CC0|CC BY|Public domain|PD|Attribution|FAL|GFDL)',lic,re.I) or re.search(r'\b(NC|ND)\b',lic):continue
            if ii['mime'] not in('image/jpeg','image/png') or min(ii['width'],ii['height'])<250:continue
            info[p['title'][5:]]={'url':ii.get('thumburl') or ii['url'],'page':ii['descriptionurl'],'licence':lic,'credit':net(md.get('Artist',{}).get('value'))[:120] or 'auteur non précisé','desc':net(md.get('ImageDescription',{}).get('value'))[:200],'fichier':p['title'][5:],'preuve':'Commons'}
    for s,(x,fs) in trouves.items():
        for f in [f for f in fs if f in info][:2]:ajoute(x,info[f])
    (D/'candidats.json').write_text(json.dumps(R,ensure_ascii=False));print(len(R),'fiches avec candidats',flush=True);commit('Photos 2 : candidats')
    cases=[(s,k,c) for s,v in R.items() for k,c in enumerate(v['c'][:2])]
    cases.sort(key=lambda t:(t[1],t[2]['preuve']!='Met'));planche=None;num=0;index=[]
    for n,(s,k,c) in enumerate(cases):
        i=n%30
        if i==0:planche=Image.new('RGB',(1500,1500),'white')
        u=re.sub(r'/\d+px-','/330px-',c['url']);b=lire(u,essais=4);d=ImageDraw.Draw(planche);x,y=(i%5)*300,(i//5)*250
        try:
            im=Image.open(io.BytesIO(b)).convert('RGB');im.thumbnail((290,225));planche.paste(im,(x+5,y+22))
        except Exception:d.text((x+10,y+100),'non chargée',fill='black')
        d.text((x+6,y+5),f'{n} {R[s]["n"][:38]}'.encode('latin-1','replace').decode('latin-1'),fill='black');index.append([n,s,k])
        time.sleep(1)
        if i==29 or n==len(cases)-1:
            planche.save(D/f'planche{num:02d}.jpg',quality=80);num+=1
            if num%3==0 or n==len(cases)-1:
                (D/'index_planches.json').write_text(json.dumps(index));commit('Photos 2 : planches')
    print('fini',num,'planches')
main()
