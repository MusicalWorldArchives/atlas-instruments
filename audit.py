"""Planches de toutes les photos en ligne, pour les vérifier une par une à l'œil."""
import json,io,time,pathlib,subprocess,urllib.request
from PIL import Image,ImageDraw
from importer import UA
D=pathlib.Path('data/audit');L=json.load(open(D/'photos.json'))
def lire(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r:return r.read()
        except Exception as e:
            if getattr(e,'code',0)==404:return None
            time.sleep(15*(i+1) if getattr(e,'code',0)==429 else 4*(i+1))
def commit():
    subprocess.run('git add data/audit && git commit -qm "Audit : planches" && git push -q origin HEAD:audit',shell=True)
for p in range(0,len(L),30):
    pl=Image.new('RGB',(1500,1500),'white');d=ImageDraw.Draw(pl)
    for i,x in enumerate(L[p:p+30]):
        X,Y=(i%5)*300,(i//5)*250
        try:
            im=Image.open(io.BytesIO(lire(x['u']))).convert('RGB');im.thumbnail((292,226));pl.paste(im,(X+4,Y+22))
        except Exception:d.text((X+10,Y+100),'non chargee',fill='black')
        d.text((X+6,Y+5),f"{p+i} {x['n'][:40]}".encode('latin-1','replace').decode('latin-1'),fill='black')
        time.sleep(.7)
    n=p//30;pl.save(D/f'p{n:02d}.jpg',quality=80);print(n,flush=True)
    if n%5==4 or p+30>=len(L):commit()
