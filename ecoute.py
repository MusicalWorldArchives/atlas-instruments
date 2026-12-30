#!/usr/bin/env python3
"""Écoute automatique : l'instrument doit être seul.
Deux filtres : les informations du fichier (ensemble, accompagnement, chant, autre instrument nommé)
puis une analyse du son lui-même par le modèle YAMNet (voix, chant, percussions, autres timbres)."""
import json,glob,re,subprocess,time,collections,urllib.request,urllib.error,pathlib,sys,tempfile,os
from collecte import commit,ecrire,D,UA
from verifier import norm,nomme,entites,noms_de,GENERIQUES
MULTI=re.compile(r'accompan|accompagn|ensemble|orchest|\bband\b|duet|\bduo\b|\btrio\b|quartet|quintet|festival|ceremony|c[ée]r[ée]monie|procession|parade|concert\b|gamelan|with (a |the )?(drum|percussion|guitar|piano)',re.I)
CHANT=re.compile(r'choir|chorus|ch[oœ]ur|\bvoice|\bvocal|\bsing(s|er|ing)\b|\bchant[eé]',re.I)
SEUL=re.compile(r'\bsolo\b|\balone\b|unaccompanied|\bseule?\b|sample|\bscale\b|gamme|single (note|stroke|hit)|\btone\b|tuning|accordage|demonstration|d[eé]monstration|tonleiter',re.I)
VOIX={'Speech','Child speech, kid speaking','Conversation','Narration, monologue','Singing','Choir','Yodeling','Chant','Mantra','Male singing','Female singing','Child singing','Rapping','Humming','Crowd','Applause','Cheering'}
BATTERIE={'Drum','Drum kit','Snare drum','Bass drum','Drum machine','Cymbal','Hi-hat','Tambourine','Tabla','Drum roll','Rimshot'}
CORDES={'Plucked string instrument','Guitar','Acoustic guitar','Electric guitar','Banjo','Sitar','Mandolin','Ukulele','Bowed string instrument','Violin, fiddle','Cello','Double bass','Harp','Zither','Piano','Keyboard (musical)'}
VENTS={'Wind instrument, woodwind instrument','Flute','Brass instrument','Trumpet','Trombone','French horn','Saxophone','Clarinet','Bagpipes','Accordion','Harmonica','Didgeridoo'}
EST_PERCU=re.compile(r'percu|tambour|drum|cloche|bell|gong|cymbal|idiophone|membranophone|xylo|m[eé]tallophone|hochet|rattle|cr[eé]celle|castagnette',re.I)
EST_CORDE=re.compile(r'corde|string|chordophone|luth|lute|harpe|harp|lyre|cithare|zither|vi[eè]le|fiddle',re.I)
EST_VENT=re.compile(r'\bvent|wind|a[eé]rophone|fl[uû]te|flute|anche|reed|hautbois|oboe|trompe|horn|cornemuse|bagpipe|sifflet|whistle',re.I)

def analyser(fenetres,fiche):
    """fenetres : liste de (début en s, {classe: score}). Rend (problèmes, meilleur passage propre)."""
    texte=' '.join([fiche.get('nom',''),fiche.get('type',''),fiche.get('origine','')[:200]])
    percu,corde,vent=[bool(r.search(texte)) for r in(EST_PERCU,EST_CORDE,EST_VENT)]
    compte=collections.Counter();propres=[]
    for t,s in fenetres:
        defaut=None
        if any(s.get(c,0)>.2 for c in VOIX):defaut='voix'
        elif not percu and any(s.get(c,0)>.25 for c in BATTERIE):defaut='percussions'
        elif vent and not corde and any(s.get(c,0)>.3 for c in CORDES):defaut='cordes'
        elif corde and not vent and any(s.get(c,0)>.3 for c in VENTS):defaut='vents'
        if defaut:compte[defaut]+=1
        audible=s.get('Silence',0)<.6
        propres.append((t,not defaut and audible))
    n=max(1,len(fenetres))
    problemes=[k for k,v in compte.items() if v/n>.06 or v>=3]
    # plus long passage sans défaut
    best=(0,0);deb=None
    for t,ok in propres+[(fenetres[-1][0]+.975 if fenetres else 0,False)]:
        if ok and deb is None:deb=t
        if not ok and deb is not None:
            if t-deb>best[1]-best[0]:best=(deb,t)
            deb=None
    return problemes,best

def telecharger(url,dest):
    for essai in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=60) as r:
                dest.write_bytes(r.read(30_000_000));time.sleep(1);return True
        except urllib.error.HTTPError as e:
            if e.code!=429:return False
            time.sleep(int(e.headers.get('Retry-After') or 30))
        except Exception:time.sleep(5)
    return False

def classifieur():
    import numpy as np
    from mediapipe.tasks import python as mpp
    from mediapipe.tasks.python import audio
    from mediapipe.tasks.python.components import containers
    modele=open('/tmp/yamnet.tflite','rb').read()
    c=audio.AudioClassifier.create_from_options(audio.AudioClassifierOptions(base_options=mpp.BaseOptions(model_asset_buffer=modele),max_results=40))
    def fenetres(chemin):
        brut=subprocess.run(['ffmpeg','-v','error','-i',str(chemin),'-t','240','-ac','1','-ar','16000','-f','f32le','-'],capture_output=True).stdout
        x=np.frombuffer(brut,dtype=np.float32)
        if len(x)<1600:return []
        res=c.classify(containers.AudioData.create_from_array(x,16000))
        return [((r.timestamp_ms or 0)/1000,{k.category_name:k.score for k in r.classifications[0].categories}) for r in res]
    return fenetres

def attendre():
    for _ in range(330):
        subprocess.run(['git','pull','-q','--rebase'])
        if (D/'sons_verifies.json').exists():return
        print('en attente du contrôle des sources',flush=True);time.sleep(60)
    raise SystemExit('Le contrôle des sources n’a pas abouti.')

def main():
    attendre()
    S=json.loads((D/'sons_verifies.json').read_text())
    fiches={}
    for p in glob.glob('data/wikidata/*.json')+['data/collecte/nouveaux.json']:
        for f in json.load(open(p)):fiches['Q'+f['slug'].rsplit('-q',1)[-1]]=f
    # noms de tous les instruments, pour repérer un autre instrument cité dans la description
    tous={q:{norm(f['nom'])} for q,f in fiches.items() if len(norm(f['nom']))>=5 and norm(f['nom']) not in GENERIQUES}
    E=entites(S)
    ecoute=classifieur()
    tmp=pathlib.Path(tempfile.mkdtemp());bilan=collections.Counter();res={}
    for n,(q,l) in enumerate(S.items()):
        mes=noms_de(E.get(q,{}))|{norm(fiches.get(q,{}).get('nom',''))}
        out=[]
        for s in l:
            texte=s['titre']+' '+s.get('desc','')
            meta=[]
            m=MULTI.search(texte)
            if m:meta.append('mention « %s »'%m.group(0))
            autres=[x for a,ns in tous.items() if a!=q for x in ns if ' '+x+' ' in ' '+norm(texte)+' ' and not any(x in y or y in x for y in mes if y)]
            if autres:meta.append('autre instrument cité : '+autres[0])
            f=tmp/'son'
            if not telecharger(s.get('mp3') or s['url'],f):bilan['illisible']+=1;continue
            w=ecoute(f)
            if not w:bilan['illisible']+=1;continue
            pb,(a,b)=analyser(w,fiches.get(q,{}))
            duree=w[-1][0]+.975
            x={k:s[k] for k in s if k not in('desc','nomme_titre')}
            chante=bool(CHANT.search(texte))
            avant=s.get('nomme_titre') or bool(SEUL.search(texte))  # le fichier porte sur cet instrument
            if not meta and not pb and not chante:
                x['rang']=0 if SEUL.search(texte) else 1
                x['ecoute']='Instrument seul, indiqué par la source' if x['rang']==0 else 'Instrument seul d’après l’analyse automatique'
            elif not meta and not chante and b-a>=6:
                x['rang']=2;x['ecoute']='Passage où l’instrument est seul, d’après l’analyse automatique';x['debut']=round(a,1);x['fin']=round(b,1)
            elif not meta and set(pb)<={'voix'}:
                x['rang']=3;x['ecoute']='L’instrument avec des voix'
            elif avant:
                x['rang']=4;x['ecoute']='L’instrument mis en avant, avec d’autres sons'
            else:
                x['rang']=5;x['ecoute']='Joué avec d’autres instruments'
            x['duree']=x.get('duree') or round(duree);out.append(x)
        if out:
            out.sort(key=lambda x:x['rang'])
            meilleur=out[0]['rang']
            # seul d'abord ; sinon avec voix ou mis en avant ; en dernier recours un seul enregistrement d'ensemble
            res[q]=[x for x in out if x['rang']<=2][:4] if meilleur<=2 else [x for x in out if x['rang']<=4][:3] if meilleur<=4 else out[:1]
            bilan['seul' if meilleur<=2 else 'avec voix ou mis en avant' if meilleur<=4 else 'en ensemble seulement']+=1
        if n%50==0:print('écouté',n,'/',len(S),dict(bilan),flush=True);ecrire('sons_ecoutes.json',res)
    ecrire('sons_ecoutes.json',res);ecrire('bilan_ecoute.json',dict(bilan));commit('Écoute automatique terminée')
    print(dict(bilan))
if __name__=='__main__':main()
