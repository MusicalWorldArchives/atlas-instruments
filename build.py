import json,glob,shutil,html,pathlib,re
from importer import slug
S=pathlib.Path('site');shutil.rmtree(S,ignore_errors=True);S.mkdir()
h=lambda s:html.escape(str(s))
NOMS={'000':'Pays non précisé','250':'France','724':'Espagne','380':'Italie','703':'Slovaquie','116':'Cambodge'}
if pathlib.Path('data/suivi.json').exists():NOMS.update(json.load(open('data/suivi.json')).get('noms',{}))
cle=lambda f:(f['pays'],slug(f['nom'].split(' (')[0]))
fiches={}
for p in glob.glob('data/wikidata/*.json'):
    for f in json.load(open(p)):fiches[cle(f)]=f
for p in glob.glob('data/instruments/*/*.json'):
    m=json.load(open(p));a=fiches.get(cle(m),{})
    for k in('image','son'):m[k]=m[k] or a.get(k)
    m['type']=a.get('type','');fiches[cle(m)]=m
def page(titre,corps,r,script=''):
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(titre)}</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,400;9..144,600&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet"><link rel="stylesheet" href="{r}style.css"></head>
<body><nav><a href="{r}index.html">Atlas des instruments méconnus</a><a href="{r}apropos.html">Méthode et crédits</a></nav>{corps}{script}</body></html>'''
def credit(m):return f'{h(m["credit"])}, {h(m["licence"])}, <a href="{h(m["page"])}">fichier sur Wikimedia Commons</a>'
uniques={}
for f in fiches.values():
    u=uniques.setdefault(f['slug'],dict(f,codes=set()));u['codes'].add(f['pays'])
index=[]
for f in sorted(uniques.values(),key=lambda f:slug(f['nom'])):
    i,s=f['image'],f['son'];codes=sorted(f['codes'],key=lambda c:NOMS.get(c,c));nom=', '.join(NOMS.get(c,c) for c in codes)
    liens=', '.join(f'<a href="../../index.html?pays={c}">{h(NOMS.get(c,c))}</a>' for c in codes)
    img=f'<figure><img src="{h(i["url"])}" alt="{h(f["nom"])}"><figcaption>{credit(i)}</figcaption></figure>' if i else ''
    son=f'<audio controls preload="none" src="{h(s["url"])}"></audio><p class="note">{credit(s)}</p>' if s else '<p class="note">Pas de son libre disponible pour cette fiche.</p>'
    faits=[('Pays',nom),('Peuple ou région',f.get('region')),('Catégorie',f.get('type'))]
    hist=''.join(f'<p>{h(x)}</p>' for x in f['histoire']) or '<p class="note">Pas encore d’historique en français. Consultez les sources.</p>'
    if f.get('extrait'):
        langue='anglais' if f['extrait']=='en' else 'français'
        hist+=f'<p class="note">Texte : introduction de Wikipédia en {langue}, licence CC BY-SA 4.0 (auteurs dans l’historique de l’article).</p>' 
    corps=f'<main class="fiche"><p>{liens}</p><h1>{h(f["nom"])}</h1><div class="deux">{img}<dl>'+''.join(f'<dt>{a}</dt><dd>{h(b)}</dd>' for a,b in faits if b)+f'</dl></div><h2>Origine</h2><p>{h(f["origine"])}</p><h2>Histoire</h2>{hist}<h2>Écouter</h2>{son}<h2>Sources</h2><ul>'+''.join(f'<li><a href="{h(u)}">{h(n)}</a></li>' for n,u in f['sources'])+'</ul></main>'
    d=S/'instruments'/f['slug'];d.mkdir(parents=True);(d/'index.html').write_text(page(f['nom'],corps,'../../'))
    index.append({'s':f['slug'],'n':f['nom'],'c':codes,'n2':[NOMS.get(c,c) for c in codes],'p':nom,'r':f.get('region',''),'t':f.get('type',''),'i':i['url'] if i else '','a':bool(s)})
(S/'index.json').write_text(json.dumps(index,ensure_ascii=False))
accueil='''<section id="scene"><div id="globe"></div><header><h1>Les instruments que les orchestres ignorent</h1><p id="total">Chargement de l’atlas</p><a class="bouton" href="#catalogue">Parcourir le catalogue</a></header></section>
<main id="catalogue"><div id="filtres"><input id="q" type="search" placeholder="Chercher un instrument, un peuple" aria-label="Chercher"><select id="pays" aria-label="Pays"></select><label><input id="photo" type="checkbox"> Avec photo</label><label><input id="son" type="checkbox"> Avec son</label></div><h2 id="titre" aria-live="polite"></h2><div id="grille"></div><button id="plus">Afficher plus</button></main>'''
libs=''.join(f'<script src="https://cdn.jsdelivr.net/npm/{x}"></script>' for x in('d3@7.9.0/dist/d3.min.js','topojson-client@3.1.0/dist/topojson-client.min.js','globe.gl@2.32.0/dist/globe.gl.min.js'))
(S/'index.html').write_text(page('Atlas des instruments méconnus',accueil,'',libs+'<script src="app.js"></script>'))
(S/'apropos.html').write_text(page('Méthode et crédits','<main class="fiche"><h1>Méthode et crédits</h1><p>Les fiches importées proviennent de Wikidata, Wikipédia et Wikimedia Commons. Elles ne sont pas relues une par une.</p><p>Un instrument est retenu s’il a un pays renseigné, un article Wikipédia en français ou en anglais, une présence dans un nombre limité de Wikipédias, et s’il n’est pas dans la liste d’exclusion des instruments courants. Ce filtre reste imparfait.</p><p>Chaque image et chaque son affiche son auteur et sa licence. Carte : Natural Earth, via world-atlas.</p></main>',''))
for x in('style.css','app.js'):shutil.copy(x,S)
print(len(index),'fiches')
