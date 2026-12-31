# Traduit en français les textes qui ne le sont pas (NLLB-200), en gardant les noms d'instruments et de peuples.
import json,re,time,pathlib,subprocess,ctranslate2,transformers,py3langid
from huggingface_hub import snapshot_download
CODE={'en':'eng_Latn','de':'deu_Latn','es':'spa_Latn','nl':'nld_Latn','id':'ind_Latn','it':'ita_Latn','ca':'cat_Latn','ru':'rus_Cyrl','ja':'jpn_Jpan','sv':'swe_Latn','pl':'pol_Latn','zh':'zho_Hans','ms':'zsm_Latn','tr':'tur_Latn','pt':'por_Latn','ko':'kor_Hang','vi':'vie_Latn','no':'nob_Latn','uk':'ukr_Cyrl','ar':'arb_Arab','fa':'pes_Arab','bn':'ben_Beng','hi':'hin_Deva','ta':'tam_Taml'}
src=json.load(open('data/trad/source.json'))
d=snapshot_download('OpenNMT/nllb-200-distilled-1.3B-ct2-int8')
tr=ctranslate2.Translator(d,device='cpu',compute_type='int8',inter_threads=1,intra_threads=4)
tok=transformers.AutoTokenizer.from_pretrained('facebook/nllb-200-distilled-1.3B')
def phrases(t): return [x for x in re.split(r'(?<=[.!?。！？])\s*(?=[^a-z\s])',t) if x.strip()]
def morceaux(t):
    for p in phrases(t):
        while len(p)>420:
            k=max(p.rfind(c,0,420) for c in ';,，、 ');k=k if k>100 else 420
            yield p[:k+1].strip();p=p[k+1:]
        if p.strip(): yield p.strip()
def traduire(textes,lang):
    tok.src_lang=CODE[lang]
    ent=[tok.convert_ids_to_tokens(tok.encode(x)) for x in textes]
    res=tr.translate_batch(ent,target_prefix=[['fra_Latn']]*len(ent),max_batch_size=1024,batch_type='tokens',beam_size=3,no_repeat_ngram_size=5,max_decoding_length=512)
    return [tok.decode(tok.convert_tokens_to_ids(r.hypotheses[0][1:]),skip_special_tokens=True) for r in res]
def langue(t,defaut=''):
    if not t or len(t)<3: return 'fr'
    l=py3langid.classify(t)[0]
    if re.search(r'\b(instrument de|à |une |un |des |les |du )',t): return 'fr'
    if re.search(r'\b(the|of|used|from|with|type)\b',t,re.I): return 'en'
    return l if l in CODE else defaut or 'fr'
taches={}   # (langue) -> liste de (fiche, champ, indice, texte, nom)
for f in src:
    champs=[('h',i,p,f['l'] or langue(p)) for i,p in enumerate(f['h'])]+[(c,0,f[c],langue(f[c],'en')) for c in ('o','t') if f[c]]
    for c,i,texte,l in champs:
        if l!='fr' and l in CODE:
            for j,m in enumerate(morceaux(texte)): taches.setdefault(l,[]).append((f['s'],c,i,j,m,f['n']))
res={};suspects=[];sortie=pathlib.Path('data/trad/fr.json');t0=time.time();fait=0
def enregistrer(fini):
    out={}
    for (s,c,i),m in res.items():
        out.setdefault(s,{}).setdefault(c,{})[i]=' '.join(m[j] for j in sorted(m))
    sortie.write_text(json.dumps({'textes':out,'noms_a_verifier':suspects,'fini':fini},ensure_ascii=False))
    subprocess.run('git add data/trad/fr.json && (git diff --cached --quiet || git commit -qm "Traductions") && git push -q origin HEAD:traduire',shell=True)
dernier=time.time()
for l in sorted(taches,key=lambda l:-len(taches[l])):
    lot=sorted(taches[l],key=lambda x:len(x[4]))
    for a in range(0,len(lot),200):
        g=lot[a:a+200]
        for x,fr in zip(g,traduire([x[4] for x in g],l)):
            s,c,i,j,m,nom=x
            # le nom de l'instrument doit rester tel quel
            if len(nom)>2 and nom.lower() in m.lower() and nom.lower() not in fr.lower():
                autre=traduire([re.sub(re.escape(nom),'"'+nom+'"',m,flags=re.I)],l)[0]
                if nom.lower() in autre.lower(): fr=autre.replace('« '+nom+' »',nom).replace('"'+nom+'"',nom)
                else: suspects.append([s,nom,m,fr])
            res.setdefault((s,c,i),{})[j]=fr
        fait+=len(g);print(l,a+len(g),'/',len(lot),'total',fait,int(time.time()-t0),'s',flush=True)
        if time.time()-dernier>900: enregistrer(False);dernier=time.time()
enregistrer(True);print('fini',len(res),'textes;',len(suspects),'noms à vérifier')
