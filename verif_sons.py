"""Contrôle de qualité des sons : niveau de bruit, part de musique, spectrogrammes à vérifier à l'oeil."""
import json,re,time,subprocess,pathlib,tempfile,collections,urllib.request,urllib.parse
import numpy as np
from PIL import Image,ImageDraw
import ecoute as ec
UA=ec.UA;D=pathlib.Path('data/verif')
L=json.load(open(D/'liste.json'));C=ec.classifieur();tmp=pathlib.Path(tempfile.mkdtemp())/'son'
def meta(t):
    try:
        u='https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode({'action':'query','format':'json','formatversion':2,'titles':'File:'+t,'prop':'imageinfo','iiprop':'extmetadata'})
        m=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=40))['query']['pages'][0]['imageinfo'][0]['extmetadata'];time.sleep(.3)
        return re.sub('<[^>]+>',' ',' '.join(str(m.get(k,{}).get('value','')) for k in('ImageDescription','DateTimeOriginal','Categories')))[:600]
    except Exception as e:return ''
R=[];tuiles=[]
def analyse(nom,titre,url,de,fi):
    if not ec.telecharger(url,tmp):return {'titre':titre,'erreur':'illisible'},None
    br=subprocess.run(['ffmpeg','-v','error','-i',str(tmp),'-t','240','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
    x=np.frombuffer(br,dtype=np.float32)
    if fi:x=x[int(de*16000):int(fi*16000)]
    if len(x)<8000:return {'titre':titre,'erreur':'trop court'},None
    k=len(x)//512-1
    S=np.abs(np.fft.rfft(np.stack([x[i*512:i*512+1024] for i in range(k)])*np.hanning(1024),axis=1))**2+1e-12
    e=10*np.log10(S.sum(1));fort=e>np.percentile(e,60)
    plat=float(np.median(np.exp(np.log(S[fort]).mean(1))/S[fort].mean(1)))
    fond=float(np.percentile(e,95)-np.percentile(e,5))
    rms=float(20*np.log10(np.sqrt((x**2).mean())+1e-9))
    w=C(tmp);mus=br_=0;top=collections.Counter()
    for t,s in w:
        if fi and not de<=t<fi:continue
        a=max(s,key=s.get);top[a]+=1
        mus+=s.get('Music',0)>.3 or any(s.get(c,0)>.3 for c in('Musical instrument','Plucked string instrument','Wind instrument, woodwind instrument','Percussion','Bowed string instrument','Brass instrument','Flute','Drum','Bell'))
        br_+=any(s.get(c,0)>.15 for c in('Noise','Static','White noise','Pink noise','Crackle','Hiss','Hum','Wind','Rain','Vehicle'))
    n=max(1,sum(top.values()))
    img=np.clip((10*np.log10(S.T[:400])+60)/80*255,0,255).astype(np.uint8)[::-1]
    im=Image.fromarray(img).resize((380,110)).convert('L')
    return {'titre':titre,'platitude':round(plat,4),'ecart_db':round(fond,1),'rms':round(rms,1),'musique':round(mus/n,2),'bruit':round(br_/n,2),'classes':top.most_common(3),'meta':meta(titre)},im
for i,f in enumerate(L):
    a,im=analyse(f['n'],f['t'],f['u'],f['de'],f['fi'])
    a.update(q=f['q'],n=f['n'])
    a['autres']=[analyse(f['n'],t,u,d,g)[0] for t,u,d,g in f['alt'][:4]]
    R.append(a)
    tu=Image.new('L',(384,128),255);ImageDraw.Draw(tu).text((2,2),f"{i} {f['n']} | {f['t']}"[:62].encode('latin-1','replace').decode('latin-1'),fill=0)
    if im:tu.paste(im,(2,16))
    tuiles.append(tu)
    if i%20==0:print(i,flush=True)
for p in range(0,len(tuiles),24):
    g=Image.new('L',(1152,1024),128)
    for j,t in enumerate(tuiles[p:p+24]):g.paste(t,(j%3*384,j//3*128))
    g.save(D/f'planche{p//24:02}.png',optimize=True)
json.dump(R,open(D/'resultat.json','w'),ensure_ascii=False)
subprocess.run('git add data/verif && git commit -qm "Contrôle des sons" && git pull -q --rebase && git push -q origin HEAD:enrichir',shell=True)
