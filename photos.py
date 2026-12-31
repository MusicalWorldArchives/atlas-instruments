"""Cherche des photos libres pour les fiches sans image. On ne retient que des fichiers
rattachés à la fiche Wikidata de l'instrument (article Wikipédia, catégorie Commons, « dépeint »)."""
import json,re,io,time,html,pathlib,subprocess,urllib.request,urllib.parse,urllib.error
from PIL import Image,ImageDraw
from importer import UA
D=pathlib.Path('data/photos')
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
    subprocess.run('git add data/photos && git commit -qm "%s" && git push -q origin HEAD:photos'%m,shell=True)
MAUVAIS=re.compile(r'\.(svg|gif|tif|pdf|djvu|ogg|webm)$|\b(map|locator|logo|flag|coat|icon|score|notation|diagram|stamp|signature|wappen|carte|partition)\b',re.I)
net=lambda s:re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',s or ''))).strip()
def main():
    M=json.load(open(D/'manquants.json'));C={}
    for i in range(0,len(M),50):
        lot=M[i:i+50]
        E=api('www.wikidata.org',action='wbgetentities',ids='|'.join(x['q'] for x in lot),props='claims|sitelinks').get('entities',{})
        for x in lot:
            e=E.get(x['q'],{});c=e.get('claims',{});L=e.get('sitelinks',{});cand=[]
            val=lambda p:[s['mainsnak']['datavalue']['value'] for s in c.get(p,[]) if 'datavalue' in s.get('mainsnak',{})]
            for f in val('P18'):cand.append((f,'Image de la fiche Wikidata'))
            sites=sorted((k for k in L if k.endswith('wiki') and k not in('commonswiki','specieswiki')),key=lambda k:(k not in('frwiki','enwiki'),k))
            for k in sites[:6]:
                lang=k[:-4].replace('_','-')
                for p in api(f'{lang}.wikipedia.org',action='query',titles=L[k]['title'],prop='pageimages',piprop='name',pilicense='free').get('query',{}).get('pages',[]):
                    if p.get('pageimage'):cand.append((p['pageimage'],f'Image principale de l’article Wikipédia ({lang})'))
            cats=val('P373')+([L['commonswiki']['title'].removeprefix('Category:')] if L.get('commonswiki',{}).get('title','').startswith('Category:') else [])
            for cat in cats[:1]:
                for m in api('commons.wikimedia.org',action='query',list='categorymembers',cmtitle='Category:'+cat,cmtype='file',cmlimit=8).get('query',{}).get('categorymembers',[]):
                    cand.append((m['title'][5:],'Catégorie Wikimedia Commons de l’instrument'))
            for m in api('commons.wikimedia.org',action='query',list='search',srsearch=f'haswbstatement:P180={x["q"]}',srnamespace=6,srlimit=5).get('query',{}).get('search',[]):
                cand.append((m['title'][5:],'Commons : le fichier déclare montrer cet instrument'))
            vus=[];
            for f,src in cand:
                f=f.replace('_',' ')
                if not MAUVAIS.search(f) and f not in [a for a,_ in vus]:vus.append((f,src))
            if vus:C[x['s']]={'n':x['n'],'q':x['q'],'t':x['t'],'f':vus[:6]}
        print(i+len(lot),'fiches,',len(C),'avec candidats',flush=True)
    # licences et adresses
    noms=sorted({f for v in C.values() for f,_ in v['f']});info={}
    for i in range(0,len(noms),40):
        r=api('commons.wikimedia.org',action='query',titles='|'.join('File:'+n for n in noms[i:i+40]),prop='imageinfo',iiprop='url|size|mime|extmetadata',iiurlwidth=960)
        for p in r.get('query',{}).get('pages',[]):
            ii=(p.get('imageinfo') or [None])[0]
            if not ii:continue
            md=ii.get('extmetadata',{});lic=net(md.get('LicenseShortName',{}).get('value'))
            if not re.match(r'(CC0|CC BY|Public domain|PD|Attribution|FAL|GFDL)',lic,re.I) or re.search(r'\b(NC|ND)\b',lic):continue
            if ii['mime'] not in('image/jpeg','image/png') or min(ii['width'],ii['height'])<250:continue
            info[p['title'][5:]]={'url':ii.get('thumburl') or ii['url'],'page':ii['descriptionurl'],'licence':lic,'credit':net(md.get('Artist',{}).get('value'))[:120] or 'auteur non précisé','desc':net(md.get('ImageDescription',{}).get('value'))[:200]}
    R={}
    for s,v in C.items():
        ok=[dict(info[f],fichier=f,preuve=src) for f,src in v['f'] if f in info][:3]
        if ok:R[s]={'n':v['n'],'q':v['q'],'t':v['t'],'c':ok}
    (D/'candidats.json').write_text(json.dumps(R,ensure_ascii=False));print(len(R),'fiches avec une photo libre possible',flush=True)
    commit('Photos : candidats')
    # planches de contrôle : chaque photo est vérifiée à l'œil avant d'être publiée
    cases=[(s,k,c) for s,v in R.items() for k,c in enumerate(v['c'][:2])]
    cases.sort(key=lambda t:t[1]);planche=None;num=0;index=[]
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
            planche.save(D/f'planche{num:02d}.jpg',quality=82);num+=1
            if num%3==0 or n==len(cases)-1:
                (D/'index_planches.json').write_text(json.dumps(index));commit('Photos : planches')
    print('fini',num,'planches')
main()
