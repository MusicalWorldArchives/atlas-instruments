import json,glob,shutil,html,pathlib,re
from importer import slug
S=pathlib.Path('site');shutil.rmtree(S,ignore_errors=True);S.mkdir()
h=lambda s:html.escape(str(s))
TITRE='Les instruments méconnus de notre monde'
NOMS={'250':'France','724':'Espagne','380':'Italie','703':'Slovaquie','116':'Cambodge'}
if pathlib.Path('data/suivi.json').exists():NOMS.update(json.load(open('data/suivi.json')).get('noms',{}))
NOMS['000']='Pays non précisé';NOMS.setdefault('630','Porto Rico')

# Intrus : matériel électronique, modèles de marque, objets non musicaux, instruments courants.
INTRUS=re.compile(r"synth|sampler|échantillonneur|boîte à rythmes|drum machine|sequencer|séquenceur|haut-parleur|loudspeaker|microphone|cellule magnétique|\bpickups?\b|processeur d'effet|effects? (unit|pedal)|pédale d|amplifi|electric (bass|guitar)|electronic guitar|(guitare|basse) électrique|bass guitar|guitare basse|guitar model|semi-acoustique|archtop|workstation|software|logiciel|computer|ordinateur|horloge|\bclock\b|bicycle|\btoy\b|toupie|\bjouet|coup de feu|voice type|airpods|headphones|earbuds|\bcannon\b|\bcanon de |howitzer|gun salute|hypermedia|\b3t22\b|electone|cloche de station",re.I)
MARQUES=re.compile(r"\b(ESP|Schecter|Jackson|Cort|Fender|Gibson|Epiphone|Ibanez|Roland|Yamaha|Korg|Casio|Moog|Akai|E-mu|Oberheim|Gretsch|Rickenbacker|Squier|Shure|Neumann|Sennheiser|Boss|Marshall|Hammond|Steinway|Linn|Alesis|Kawai|Novation|Behringer|Arturia|Elektron|Sequential|Ensoniq|Kurzweil|Waldorf|Dave Smith|Gemeinhardt)\b")
COURANTS=re.compile(r"^(sonnette.*|instruments? de musique .*|musical instruments? .*|voix|medium voice|tom basse|caisse claire|grosse caisse|charleston|sonnette|klaxon)$",re.I)
HORS_SUJET=re.compile(r"picking$|^(sweeping|cyberart|hypermédia|circuit bending|cross-stringing|registration|sifflement|guitares par type)$|signature series|^traditional .* instrument|^brazilian guitars$",re.I)
VOIX={'soprano','ténor','alto','basse','baryton','contralto','mezzo-soprano'}
SIGNAUX=re.compile(r"système d'alarme|signal ferroviaire|steam whistle|jeu d'orgue|\bvoix\b|talkbox|warning siren|sirène d'alerte|\balarm\b|school bell",re.I)
def intrus(f):
    if SIGNAUX.search(f['nom']+' '+f.get('type','')):return True
    types=set(filter(None,f.get('type','').split(', ')))
    if HORS_SUJET.search(f['nom']) or types&{'picking','multimédia','technique'}:return True
    if types and types<=VOIX and f['nom']!='Baryton à cordes':return True
    return bool(INTRUS.search(' '.join([f['nom'],f.get('type',''),f['origine']])) or MARQUES.search(f['nom']) or COURANTS.match(f['nom']) or f.get('type')=='voix')

cle=lambda f:(f['pays'],slug(f['nom'].split(' (')[0]))
fiches={};ecartes=0
for p in sorted(glob.glob('data/wikidata/*.json')):
    for f in json.load(open(p)):
        if intrus(f):ecartes+=1
        else:fiches[cle(f)]=f
for p in glob.glob('data/instruments/*/*.json'):
    m=json.load(open(p));a=fiches.get(cle(m),{})
    for k in('image','son'):m[k]=m[k] or a.get(k)
    m['type']=a.get('type','');fiches[cle(m)]=m
uniques={}
for f in fiches.values():
    u=uniques.setdefault(f['slug'],dict(f,codes=set()));u['codes'].add(f['pays'])
for u in uniques.values():
    if len(u['codes'])>1:u['codes'].discard('000')
    u['codes']=sorted(u['codes'],key=lambda c:NOMS.get(c,c))
# Pays déduit seulement quand la description le nomme ; la fiche le signale.
GENTILES={'004':'afghan|afghane|afghanistan','012':'algérien|algérienne|algerian|algeria','032':'argentin|argentine|argentinian','051':'arménien|arménienne|armenian|armenia','036':'australien|australienne|australian|australia',
'040':'autrichien|autrichienne|austrian|austria','031':'azerbaïdjanais|azerbaijani|azerbaijan','050':'bangladais|bangladeshi|bangladesh','068':'bolivien|bolivienne|bolivian|bolivia','076':'brésilien|brésilienne|brazilian|brazil|brésil',
'100':'bulgare|bulgarian|bulgaria|bulgarie','104':'birman|birmane|burmese|myanmar|birmanie','116':'cambodgien|cambodgienne|cambodian|cambodia|khmer|cambodge','152':'chilien|chilienne|chilean|chile','156':'chinois|chinoise|chinese|china|chine',
'170':'colombien|colombienne|colombian|colombia','192':'cubain|cubaine|cuban|cuba','203':'tchèque|czech','208':'danois|danoise|danish|denmark','218':'équatorien|ecuadorian|ecuador','818':'égyptien|égyptienne|egyptian|egypt|égypte',
'233':'estonien|estonienne|estonian|estonia|estonie','231':'éthiopien|éthiopienne|ethiopian|ethiopia|éthiopie','246':'finlandais|finlandaise|finnish|finland|finlande','250':'français|française|french|france','268':'géorgien|géorgienne|géorgie',
'276':'allemand|allemande|german|germany|allemagne','288':'ghanéen|ghanaian|ghana','300':'grec|grecque|greek|greece|grèce','320':'guatémaltèque|guatemalan|guatemala','332':'haïtien|haitian|haiti|haïti','348':'hongrois|hongroise|hungarian|hungary|hongrie',
'356':'indien|indienne|india|inde','360':'indonésien|indonésienne|indonesian|indonesia|indonésie|javanese|javanais|balinese|balinais','364':'iranien|iranienne|iranian|persian|persan|persane|iran','368':'irakien|iraqi|iraq|irak','372':'irlandais|irlandaise|irish|ireland|irlande',
'380':'italien|italienne|italian|italy|italie|sarde|sicilian','388':'jamaïcain|jamaican|jamaica','392':'japonais|japonaise|japanese|japan|japon','398':'kazakh|kazakhstan','404':'kényan|kenyan|kenya','408':'north korea','410':'coréen|coréenne|korean|korea|corée',
'417':'kirghiz|kyrgyz|kyrgyzstan','418':'laotien|laotian|laos','422':'libanais|lebanese|lebanon','428':'letton|lettone|latvian|latvia','440':'lituanien|lithuanian|lithuania|lituanie','450':'malgache|malagasy|madagascar','458':'malaisien|malaysian|malaysia|malaisie',
'466':'malien|malienne|malian|mali','484':'mexicain|mexicaine|mexican|mexico|mexique','496':'mongol|mongole|mongolian|mongolia|mongolie','504':'marocain|marocaine|moroccan|morocco|maroc','524':'népalais|népalaise|nepali|nepalese|nepal|népal',
'528':'néerlandais|dutch|netherlands|pays-bas','554':'maori|māori|new zealand','566':'nigérian|nigériane|nigerian|nigeria','578':'norvégien|norvégienne|norwegian|norway|norvège','586':'pakistanais|pakistani|pakistan','598':'papua new guinea',
'600':'paraguayen|paraguayan|paraguay','604':'péruvien|péruvienne|peruvian|peru|pérou','608':'philippin|philippine|filipino|philippines','616':'polonais|polonaise|polish|poland|pologne','620':'portugais|portugaise|portuguese|portugal','630':'portoricain|puerto rican|puerto rico',
'642':'roumain|roumaine|romanian|romania|roumanie','643':'russe|russian|russia|russie','686':'sénégalais|senegalese|senegal|sénégal','688':'serbe|serbian|serbia','703':'slovaque|slovak|slovakia','704':'vietnamien|vietnamienne|vietnamese|vietnam',
'705':'slovène|slovenian|slovenia','710':'sud-africain|south african|south africa','724':'espagnol|espagnole|spanish|spain|espagne|catalan|catalane|basque','752':'suédois|suédoise|swedish|sweden|suède','756':'suisse|swiss|switzerland','762':'tajik|tadjik','764':'thaïlandais|thaï|thai|thailand|thaïlande',
'780':'trinidad','788':'tunisien|tunisian|tunisia','792':'turc|turque|turkish|turkey|turquie','800':'ougandais|ugandan|uganda|ouganda','804':'ukrainien|ukrainienne|ukrainian|ukraine','826':'british|britannique|english|anglais|scottish|écossais|welsh|gallois','840':'américain|american(?! indian)|united states|états-unis',
'860':'ouzbek|uzbek|uzbekistan','862':'vénézuélien|venezuelan|venezuela','716':'zimbabwéen|zimbabwean|zimbabwe'}
GENTILES={c:re.compile(r'(?<![\w-])('+m+r')(?![\w-])',re.I) for c,m in GENTILES.items()}
PIEGES=re.compile(r'french horn|english horn|cor anglais|cor français|german silver|latin american|south american|central american|north american|afro-\w+|american indian|native american|amérindien',re.I)
deduits=0
for u in uniques.values():
    if u['codes']==['000']:
        texte=PIEGES.sub(' ',u['origine'])
        trouves={c for c,m in GENTILES.items() if m.search(texte)}
        if 0<len(trouves)<=2:
            u['codes']=sorted(trouves,key=lambda c:NOMS.get(c,c));u['deduit']=True;deduits+=1
            for c in trouves:NOMS.setdefault(c,c)
print(deduits,'pays déduits de la description')
liste=sorted(uniques.values(),key=lambda f:slug(f['nom']))

def mini(u):return re.sub(r'/\d+px-','/330px-',u)
def page(titre,corps,r,script='',classe=''):
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{h(titre)}</title>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,300;9..144,500&family=Source+Sans+3:wght@400;600&display=swap" rel="stylesheet"><link rel="stylesheet" href="{r}style.css"></head>
<body class="{classe}">{corps}{script}</body></html>'''
def nav(r):return f'<nav><a class="marque" href="{r}index.html">{TITRE}</a><span><a href="{r}index.html#catalogue">Catalogue</a><a href="{r}apropos.html">Méthode et crédits</a></span></nav>'
def credit(m):return f'{h(m["credit"])}, {h(m["licence"])}, <a href="{h(m["page"])}">fichier sur Wikimedia Commons</a>'
def vignette(f,r):
    i=f['image']
    img=f'<img src="{h(mini(i["url"]))}" alt="" loading="lazy">' if i else f'<span class="sansimg">{h(f["nom"][0])}</span>'
    return f'<a class="carte" href="{r}instruments/{f["slug"]}/index.html">{img}<strong>{h(f["nom"])}</strong></a>'

parpays={}
for f in liste:
    for c in f['codes']:parpays.setdefault(c,[]).append(f)
index=[]
for f in liste:
    i,s=f['image'],f['son'];codes=f['codes'];nom=', '.join(NOMS.get(c,c) for c in codes)
    img=f'<figure><button class="zoom" aria-label="Agrandir la photo"><img src="{h(i["url"])}" alt="{h(f["nom"])}"></button><figcaption>{credit(i)}</figcaption></figure>' if i else ''
    son=f'<audio controls preload="none" src="{h(s["url"])}"></audio><p class="note">{credit(s)}</p>' if s else '<p class="note">Pas de son libre disponible pour cette fiche.</p>'
    faits=[('Pays',nom+' (déduit de la description)' if f.get('deduit') else ''),('Peuple ou région',f.get('region')),('Catégorie',f.get('type'))]
    hist=''.join(f'<p>{h(x)}</p>' for x in f['histoire']) or '<p class="note">Pas encore d’historique. Consultez les sources.</p>'
    if f.get('extrait'):
        langue={'fr':'français','en':'anglais','es':'espagnol','de':'allemand','it':'italien','pt':'portugais','ru':'russe'}.get(f['extrait'],'langue « '+f['extrait']+' »')
        hist+=f'<p class="note">Texte : introduction de Wikipédia en {langue}, licence CC BY-SA 4.0 (auteurs dans l’historique de l’article).</p>'
    liens=''.join(f'<a class="puce" href="../../index.html?pays={c}">{h(NOMS.get(c,c))} sur le globe</a>' for c in codes)
    voisins=parpays[codes[0]];k=voisins.index(f)
    autres=[voisins[(k+d)%len(voisins)] for d in range(1,min(5,len(voisins)))]
    autres=('<section class="reveler"><h2>Dans le même pays</h2><div class="grille">'+''.join(vignette(a,'../../') for a in autres)+'</div></section>') if autres else ''
    fond=f'<div class="fond" style="background-image:url(&quot;{h(mini(i["url"]))}&quot;)"></div>' if i else ''
    fleches=''
    if len(voisins)>1:
        for sens,d_,fl in(('prec',-1,'←'),('suiv',1,'→')):
            v=voisins[(k+d_)%len(voisins)]
            fleches+=f'<a class="fleche {sens}" href="../{v["slug"]}/index.html" title="{h(v["nom"])}"><b>{fl}</b><span>{h(v["nom"])}</span></a>'
    corps=fond+fleches+nav('../../')+f'<main class="fiche"><div class="entete">{liens}<h1>{h(f["nom"])}</h1></div><div class="deux">{img}<div class="texte"><dl>'+''.join(f'<dt>{a}</dt><dd>{h(b)}</dd>' for a,b in faits if b)+f'</dl><h2>Origine</h2><p>{h(f["origine"] or "Non renseignée.")}</p><h2>Écouter</h2>{son}</div></div><section class="reveler"><h2>Histoire</h2>{hist}</section><section class="reveler"><h2>Sources</h2><ul>'+''.join(f'<li><a href="{h(u)}">{h(n)}</a></li>' for n,u in f['sources'])+f'</ul></section>{autres}</main><dialog id="loupe"><img alt=""></dialog>'
    d=S/'instruments'/f['slug'];d.mkdir(parents=True);(d/'index.html').write_text(page(f['nom'],corps,'../../','<script src="../../fiche.js"></script>'))
    index.append({'s':f['slug'],'n':f['nom'],'c':codes,'n2':[NOMS.get(c,c) for c in codes],'r':f.get('region',''),'t':f.get('type',''),'i':mini(i['url']) if i else '','g':i['url'] if i else '','a':bool(s)})
(S/'index.json').write_text(json.dumps(index,ensure_ascii=False,separators=(',',':')))

accueil=f'''<header class="barre"><a class="marque" href="index.html">{TITRE}</a>
<div class="recherche"><input id="q" type="search" placeholder="Un pays, un instrument, un peuple" aria-label="Rechercher" autocomplete="off"><div id="suggestions" hidden></div></div>
<div class="onglets" role="group" aria-label="Vue"><i id="curseur"></i><button id="vueGlobe" aria-pressed="true">Globe</button><button id="vueCatalogue" aria-pressed="false">Catalogue</button></div></header>
<div id="chargement"><div class="orbite"><i></i><i></i><i></i></div><p>Accord des instruments</p></div>
<section id="scene"><div id="etoiles"></div><div id="globe"></div><a id="vedette" hidden></a><div id="ruban" aria-label="Instruments au hasard"><div></div></div><div id="intro"><h1>{TITRE}</h1><p id="total">Chargement de l’atlas</p><button id="hasard" class="or">Surprenez-moi</button></div>
<div class="outils" aria-label="Commandes du globe"><button id="plusz" title="Zoomer">+</button><button id="moinsz" title="Dézoomer">−</button><button id="pause" title="Arrêter ou relancer la rotation">❚❚</button><button id="nuit" title="Lumière uniforme">☀</button><button id="monde" title="Revenir au monde">⌂</button></div>
<aside id="panneau" aria-live="polite"><button id="fermer" aria-label="Fermer">×</button><h2 id="ptitre"></h2><p id="pnombre"></p><button id="ptout" class="or">Voir dans le catalogue</button><div id="pliste"></div></aside></section>
<main id="catalogue" hidden><div id="pastilles" role="group" aria-label="Famille d’instruments"></div><div id="filtres"><select id="pays" aria-label="Pays"></select><select id="famille" aria-label="Famille" hidden></select><select id="tri" aria-label="Trier"><option value="">Photos d’abord</option><option value="az">De A à Z</option><option value="za">De Z à A</option></select><label><input id="photo" type="checkbox"> Avec photo</label><label><input id="son" type="checkbox"> Avec son</label><button id="effacer">Effacer les filtres</button></div><h2 id="titre"></h2><div id="grille" class="grille"></div><button id="plus">Afficher plus</button><p><a href="apropos.html">Méthode et crédits</a></p></main><button id="haut" aria-label="Revenir en haut">↑</button>'''
libs=''.join(f'<script src="https://cdn.jsdelivr.net/npm/{x}"></script>' for x in('d3@7.9.0/dist/d3.min.js','topojson-client@3.1.0/dist/topojson-client.min.js','globe.gl@2.32.0/dist/globe.gl.min.js'))
(S/'index.html').write_text(page(TITRE,accueil,'',libs+'<script src="terre.js"></script><script src="app.js"></script>','accueil'))
(S/'apropos.html').write_text(page('Méthode et crédits',nav('')+'<main class="fiche"><h1>Méthode et crédits</h1><p>Les fiches importées proviennent de Wikidata, Wikipédia et Wikimedia Commons. Elles ne sont pas relues une par une.</p><p>Quand Wikidata n’indique aucun pays, il est déduit de la description si elle en nomme un ou deux ; la fiche le signale.</p><p>Un filtre écarte le matériel électronique, les modèles de marque et les instruments courants. Il reste imparfait.</p><p>Chaque image et chaque son affiche son auteur et sa licence sur sa fiche. Globe : globe.gl, textures de la NASA distribuées avec three-globe. Frontières : Natural Earth, via world-atlas.</p></main>',''))
for x in('style.css','app.js','fiche.js','terre.js'):shutil.copy(x,S)
for p in S.glob('instruments/*/index.html'):
    s=p.read_text().replace('<main class="fiche">','<div id="avance"></div><main class="fiche">');p.write_text(s)
print(len(index),'fiches |',ecartes,'intrus écartés')
