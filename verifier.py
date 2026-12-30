#!/usr/bin/env python3
"""Second contrôle, strict, des sons. Un fichier n'est gardé que si une preuve écrite le rattache
à l'instrument : déclaration Wikidata, ou nom de l'instrument dans les informations du fichier.
Les fichiers douteux sont écartés, avec la raison."""
import subprocess,json,glob,re,html,hashlib,time,unicodedata,collections,urllib.request,urllib.parse,pathlib
from collecte import api,suite,lots,entites,vals,articles,libres,commit,ecrire,AUDIO,PARLE,D,UA
def norm(s):
    s=unicodedata.normalize('NFKD',s)
    s=''.join(c for c in s if not unicodedata.combining(c)).casefold()
    return ' '.join(re.sub(r'[\W_]+',' ',s).split())
CJK=re.compile(r'[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]')
GENERIQUES={'bell','drum','flute','horn','pipe','harp','lute','lyre','gong','fiddle','whistle','trumpet','organ','cloche','tambour','trompe','harpe','luth','sifflet','instrument','music','musique','percussion','rattle','zither','cithare','oboe','hautbois','cymbal','string','bass','song'}
OEUVRE=re.compile(r'symphon|concert[o]\b|\bopera\b|\boct[eu]t|quartet|quatuor|anthem|\bhimno\b|\bhymne\b|national guard|salute',re.I)
MUSICAL=re.compile(r'instrument|music|musique|musik|m[uú]sica|sound|melod|flute|drum|string|percussion|audio files of',re.I)
VOIX=re.compile(r'pronunciation|prononciation|pronunc|spoken|lingua libre|recitation|speech|audiobook|voice of|\bshloka|subhash',re.I)
PAS_INSTRUMENT=re.compile(r'p[eé]dale|pedal effect|effet|effects? unit|pickup|coil|cellule|microphone|alarm|sir[eè]n|picking|technique|tessiture|vocal range|voice type|t[eé]nor\b|soprano\b|baryton-basse|mezzo|[eé]chantillonneur|sampler|synth|drum machine|bo[iî]te [aà] rythmes|sequencer|workstation|salute|salve|software|logiciel|pitch shift|amplifi|\b(roland|casio|korg|yamaha|e-mu|akai|moog) ',re.I)

def noms_de(e):
    n=[v['value'] for v in e.get('labels',{}).values()]+[a['value'] for l in e.get('aliases',{}).values() for a in l]
    out=set()
    for x in n:
        y=norm(re.sub(r'\(.*?\)','',x))
        if (len(y)>=4 or (CJK.search(y) and len(y)>=2)) and y not in GENERIQUES:out.add(y)
    return out
def nomme(noms,texte):
    t=norm(texte);colle=' '+t+' '
    return next((n for n in noms if (' '+n+' ') in colle or (CJK.search(n) and n in t) or (len(n)>=7 and ' ' in n and n.replace(' ','') in t.replace(' ',''))),None)

def juger(noms,cat_instr,origines,info):
    """Rend (preuve, None) si le son est accepté, (None, raison) sinon."""
    titre,desc,cats=info['titre'],info['desc'],info['cats']
    tout=' '.join([titre,desc]+cats)
    if PARLE.search(titre) or VOIX.search(tout):return None,'voix parlée ou prononciation'
    if 'P51' in origines:return 'Désigné comme le son de cet instrument sur Wikidata',None
    if OEUVRE.search(titre):return None,'œuvre pour ensemble ou hymne'
    dans_titre=nomme(noms,titre);dans_desc=nomme(noms,desc)
    dans_cat=any(nomme(noms,c) for c in cats) or bool(cat_instr and cat_instr in cats)
    autre=' (article Wikipédia de l’instrument)' if 'article' in origines else ''
    if 'P180' in origines and (dans_titre or dans_desc or dans_cat):return 'Le fichier est déclaré comme représentant cet instrument, et le nomme',None
    # trouvé seulement par la recherche : risque d'homonyme (ville, personne), on exige en plus un contexte musical
    if origines=={'recherche'} and not (cat_instr in cats or (dans_cat and MUSICAL.search(tout))):return None,'preuve insuffisante'
    if dans_titre and (dans_desc or dans_cat):return 'Le titre et la page du fichier nomment l’instrument'+autre,None
    if 'article' in origines and (dans_titre or dans_desc or dans_cat):return 'Présent dans l’article Wikipédia de l’instrument, et le fichier le nomme',None
    if 'categorie' in origines and dans_desc:return 'Classé dans la catégorie de l’instrument, et la description le nomme',None
    return None,'preuve insuffisante'

def infos_fichiers(noms):
    res={}
    for n,lot in enumerate(lots(sorted(noms),25)):
        acc={}
        for j in suite('commons.wikimedia.org',action='query',prop='imageinfo|categories',iiprop='url|extmetadata|mediatype|size',cllimit=500,titles='|'.join('File:'+x for x in lot)):
            q=j.get('query',{});retour={x['to']:x['from'] for x in q.get('normalized',[])}
            for p in q.get('pages',{}).values():
                a=acc.setdefault(retour.get(p['title'],p['title']).split(':',1)[1],{'cats':[]})
                a['cats']+=[c['title'].split(':',1)[1] for c in p.get('categories',[])]
                if 'imageinfo' in p:a['ii']=p['imageinfo'][0]
        for f,a in acc.items():
            i=a.get('ii')
            if not i or i.get('mediatype')!='AUDIO':continue
            m=i.get('extmetadata',{})
            val=lambda k:' '.join(html.unescape(re.sub('<[^>]+>',' ',str(m.get(k,{}).get('value','')))).split())
            lic=val('LicenseShortName')
            if not re.match(r'(CC|Public domain|GFDL)',lic,re.I) or (not val('Artist') and lic.upper().startswith('CC BY')):continue
            res[f]={'titre':f.rsplit('.',1)[0],'desc':(val('ImageDescription')+' '+val('ObjectName'))[:600],'cats':a['cats'],'url':i['url'].split('?')[0],
                    'page':i['descriptionurl'],'credit':val('Artist')[:120] or 'auteur non indiqué','licence':lic,'duree':round(i.get('duration',0))}
        if n%20==0:print('fichiers lus',len(res),flush=True)
    return res

def mp3(url):
    """Wikimedia fabrique une version MP3, lisible partout ; on vérifie qu'elle existe."""
    if url.lower().endswith('.mp3'):return url
    nom=url.rsplit('/',1)[1]
    u=url.replace('/wikipedia/commons/','/wikipedia/commons/transcoded/')+'/'+nom+'.mp3'
    for essai in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,method='HEAD',headers={'User-Agent':UA}),timeout=30):time.sleep(.5);return u
        except urllib.error.HTTPError as e:
            if e.code!=429:return None
            time.sleep(30)
        except Exception:time.sleep(5)
    return None

def attendre_collecte():
    for _ in range(300):
        subprocess.run(['git','pull','-q','--rebase'])
        if (D/'bilan.json').exists():return
        print('en attente de la fin de la collecte',flush=True);time.sleep(60)
    raise SystemExit('La collecte n’a pas abouti.')

def main():
    attendre_collecte()
    fiches={}
    for p in glob.glob('data/wikidata/*.json')+['data/collecte/nouveaux.json']:
        for f in json.load(open(p)):
            m=re.search(r'-q(\d+)$',f['slug'])
            if m:fiches['Q'+m[1]]=f
    E=entites(fiches)
    for lot in lots(E,50):
        r=api('www.wikidata.org',action='wbgetentities',ids='|'.join(lot),props='aliases').get('entities',{})
        for q,x in r.items():E[q]['aliases']=x.get('aliases',{})
    exclus=[q for q,f in fiches.items() if PAS_INSTRUMENT.search(f['nom']+' '+f.get('type','')+' '+f.get('origine','')[:80])]
    ecrire('pas_des_instruments.json',{q:fiches[q]['nom'] for q in exclus})
    E={q:e for q,e in E.items() if q not in set(exclus) and 'missing' not in e}
    print(len(E),'instruments,',len(exclus),'écartés car ce ne sont pas des instruments',flush=True)
    cand=collections.defaultdict(lambda:collections.defaultdict(set))  # qid -> fichier -> origines
    def ajoute(q,f,o):
        f=f.replace('_',' ')
        if AUDIO.search(f):cand[q][f].add(o)
    for q,e in E.items():
        for f in vals(e,'P51'):ajoute(q,f,'P51')
    # ce qui avait été trouvé au premier passage
    for q,l in json.loads((D/'sons.json').read_text()).items():
        for s in l:
            if q in E:ajoute(q,urllib.parse.unquote(s['page'].split('File:',1)[1]),'article' if 'article' in s['lien'] else 'categorie' if 'catégorie' in s['lien'] else 'P51')
    # les Wikipédias d'autres langues que les vingt-cinq déjà vues
    from importer import LANGUES
    parlang=collections.defaultdict(dict)
    for q,e in E.items():
        for l,t in articles(e).items():
            if l not in LANGUES and re.fullmatch(r'[a-z]{2,3}(-[a-z-]+)?',l):parlang[l][t]=q
    for l,titres in sorted(parlang.items(),key=lambda x:-len(x[1])):
        for lot in lots(titres,20):
            for j in suite(f'{l}.wikipedia.org',action='query',prop='images',imlimit=500,titles='|'.join(lot)):
                for p in j.get('query',{}).get('pages',{}).values():
                    q=titres.get(p.get('title'))
                    for im in p.get('images',[]):
                        if q:ajoute(q,im['title'].split(':',1)[1],'article')
        print('wikipédia',l,len(titres),flush=True)
    # recherche dans Commons : par déclaration puis par nom
    for n,(q,e) in enumerate(E.items()):
        r=api('commons.wikimedia.org',action='query',list='search',srnamespace=6,srlimit=20,srsearch=f'filetype:audio haswbstatement:P180={q}')
        for x in r.get('query',{}).get('search',[]):ajoute(q,x['title'][5:],'P180')
        lab=e.get('labels',{})
        cherche={lab[l]['value'] for l in('mul','en','fr') if l in lab}
        for l in list(articles(e))[:12]:
            if l in lab:cherche.add(lab[l]['value'])
        cherche=[c for c in cherche if norm(c) not in GENERIQUES and len(norm(c))>=4][:4]
        if cherche:
            r=api('commons.wikimedia.org',action='query',list='search',srnamespace=6,srlimit=20,srsearch='filetype:audio '+' OR '.join('"%s"'%c.replace('"','') for c in cherche))
            for x in r.get('query',{}).get('search',[]):ajoute(q,x['title'][5:],'recherche')
        if n%200==0:print('recherche',n,sum(map(len,cand.values())),'candidats',flush=True)
    infos=infos_fichiers({f for d in cand.values() for f in d})
    bons,refus=collections.defaultdict(list),collections.Counter()
    for q,d in cand.items():
        noms=noms_de(E[q]);cat=(vals(E[q],'P373') or [None])[0]
        for f,o in d.items():
            if f not in infos:refus['pas un son libre']+=1;continue
            preuve,raison=juger(noms,cat,o,infos[f])
            if preuve:bons[q].append(dict(infos[f],preuve=preuve,nomme_titre=bool(nomme(noms,infos[f]['titre'])),p51='P51' in o))
            else:refus[raison]+=1
    # un même fichier attribué à plusieurs instruments : douteux, sauf si son titre nomme chacun
    emploi=collections.Counter(s['page'] for l in bons.values() for s in l)
    res={}
    for q,l in bons.items():
        l=[s for s in l if emploi[s['page']]==1 or s['nomme_titre']]
        refus['fichier partagé entre plusieurs instruments']+=len(bons[q])-len(l)
        l.sort(key=lambda s:(not s['p51'],not s['nomme_titre'],not 3<=s['duree']<=300))
        out=[]
        for s in l[:5]:
            out.append({k:s[k] for k in('titre','url','page','credit','licence','duree','preuve','desc','nomme_titre')}|{'mp3':mp3(s['url'])})
        if out:res[q]=out
    ecrire('sons_verifies.json',res)
    ecrire('bilan_sons.json',{'instruments_avec_son':len(res),'sons':sum(map(len,res.values())),'refus':dict(refus),'non_instruments':len(exclus)})
    commit('Contrôle des sons terminé')
    print((D/'bilan_sons.json').read_text())
if __name__=='__main__':main()
