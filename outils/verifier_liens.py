"""Contrôle des liens extérieurs du site. Ne modifie jamais les fiches : écrit un rapport.

  python3 outils/verifier_liens.py --hors-ligne   adresses douteuses, sans rien ouvrir
  python3 outils/verifier_liens.py                ouvre chaque lien et regarde où il mène
"""
import collections,concurrent.futures,html,json,pathlib,re,sys,urllib.error,urllib.parse,urllib.request

RACINE=pathlib.Path(__file__).resolve().parent.parent
# Sites stables, surveillés par leurs propres équipes : pas besoin de les ouvrir.
SURS=re.compile(r'(^|\.)(wikipedia\.org|wikimedia\.org|wikidata\.org|wikisource\.org|w3\.org|googleapis\.com|jsdelivr\.net|github\.com)$')
# Copies de Wikipédia et adresses déjà détournées : citer l'original.
COPIES=re.compile(r'(^|\.)(franco\.wiki|wikimonde\.com|wikiwand\.com|dbpedia\.org|alchetron\.com|everybodywiki\.com|wiki2\.org|wikizero\.com|infogalactic\.com|second\.wiki|de\.zxc\.wiki|frwiki\.wiki|wikibrief\.org|hmong\.wiki)$')
COPIES_DOUTEUSES=re.compile(r'\.(vercel|netlify|pages|herokuapp)\.(app|dev|com)$')
DANGER=re.compile(r"\b(casinos?|slots? (gacor|online|gratuit\w*|machines?)|gacor|togel|judi|sportsbook|paris sportifs|betting|jackpot|poker online|online poker|viagra|cialis|porno?|xxx|escorts?|crypto casino|payday loans?|слоты|казино|ставки на спорт)\b|赌场|博彩|カジノ",re.I)
A_VENDRE=re.compile(r"domain (name )?(is |may be )?for sale|buy this domain|this domain is parked|domaine (est )?à vendre|hugedomains|sedoparking|domain has expired",re.I)

def domaine(u):return (urllib.parse.urlsplit(u).hostname or '').lower()
def racine(d):
    p=d.split('.')
    n=3 if len(p)>2 and len(p[-1])==2 and p[-2] in('co','com','ac','org','gov','go','edu','net','gob','or','ne') else 2
    return '.'.join(p[-n:])

def liens():
    """adresse -> fiches qui la citent (vrai site et page d'essai)"""
    l=collections.defaultdict(set)
    def noter(u,ou):
        if isinstance(u,str) and re.match(r'https?://',u):l[u].add(ou)
    for p in RACINE.glob('data/instruments/*/*.json'):
        f=json.loads(p.read_text())
        for _,u in f.get('sources',[]):noter(u,f['nom']+' (site)')
        for k in('image','son'):
            for c in('url','page'):noter((f.get(k) or {}).get(c),f['nom']+' (site)')
    for p in RACINE.glob('data/wikidata/*.json'):
        for f in json.loads(p.read_text()):
            for _,u in f.get('sources',[]):noter(u,f['nom']+' (site)')
            for k in('image','son'):
                for c in('url','page'):noter((f.get(k) or {}).get(c),f['nom']+' (site)')
    essai=RACINE/'essai/index.html'
    if essai.exists():
        nom='page d’essai'
        for m in re.finditer(r'"s": "[^"]*", "n": "((?:[^"\\]|\\.)*)"|"(https?://[^"\s]+)"|\'(https?://[^\'\s]+)\'',essai.read_text()):
            if m[1] is not None:nom=json.loads('"'+m[1]+'"')+' (essai)'
            else:noter(m[2] or m[3],nom)
    return l

def adresse(u):
    d=domaine(u)
    if re.fullmatch(r'[\d.]+',d):return 'adresse sans nom de site'
    if COPIES.search(d):return 'copie de Wikipédia : citer l’article d’origine'
    if COPIES_DOUTEUSES.search(d):return 'copie probable d’un autre site'

def propre(u):
    s=urllib.parse.urlsplit(u)
    return urllib.parse.urlunsplit((s.scheme,s.netloc.encode('idna').decode(),urllib.parse.quote(s.path,safe="/%:@!$&'()*+,;=~-._"),urllib.parse.quote(s.query,safe="/%:@!$&'()*+,;=~-._?"),''))

def ouvrir(u):
    """(niveau, explication) ; niveau : danger, suspect, mort, ferme ou ok"""
    try:
        q=urllib.request.Request(propre(u),headers={'User-Agent':'Mozilla/5.0 (compatible; VerificateurDeLiens/1.0)','Accept-Language':'fr,en'})
        with urllib.request.urlopen(q,timeout=20) as r:
            fin=r.geturl();brut=r.read(300000) if 'html' in r.headers.get('Content-Type','') else b''
    except urllib.error.HTTPError as e:
        return ('mort' if e.code in(404,410) else 'ferme'),f'réponse {e.code}'
    except Exception as e:return 'mort',type(e).__name__+' '+str(e)[:80]
    t=brut.decode('utf-8','replace')
    titre=html.unescape(' '.join((re.search(r'<title[^>]*>(.*?)</title>',t,re.S|re.I) or ['',''])[1].split()))[:120]
    texte=html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<(script|style)\b.*?</\1>',' ',t,flags=re.S|re.I)))
    mots=collections.Counter(m[0].lower() for m in DANGER.finditer(texte))
    ailleurs=racine(domaine(fin))!=racine(domaine(u))
    if DANGER.search(titre) or DANGER.search(fin) or sum(mots.values())>=5:return 'danger',f'{titre} | {fin} | {dict(mots.most_common(3))}'
    if A_VENDRE.search(titre+' '+texte[:5000]):return 'danger',f'nom de site abandonné, à vendre | {titre}'
    # un lien de jeux caché dans une page saine : page peut-être infiltrée
    if mots:return 'suspect',f'mots à vérifier {dict(mots.most_common(3))} | {titre}'
    if ailleurs:return 'suspect',f'renvoie vers {domaine(fin)} | {titre}'
    return 'ok',titre

def main():
    hors='--hors-ligne' in sys.argv
    l=liens();res=collections.defaultdict(list)
    ext=[u for u in l if not SURS.search(domaine(u))]
    for u in ext:
        if a:=adresse(u):res['suspect'].append((u,a))
    if not hors:
        # un seul lien à la fois par site, pour ne gêner personne
        par=collections.defaultdict(list)
        for u in ext:par[domaine(u)].append(u)
        with concurrent.futures.ThreadPoolExecutor(24) as x:
            for lot in x.map(lambda us:[(u,*ouvrir(u)) for u in us],par.values()):
                for u,n,e in lot:res[n].append((u,e))
    titres={'danger':'Liens dangereux : à retirer','suspect':'À regarder','mort':'Liens morts, sans danger','ferme':'Sites qui refusent la vérification automatique'}
    r=[f'{len(l)} adresses relevées, {len(ext)} sur des sites extérieurs'+(', non ouvertes' if hors else ', toutes essayées')+'.','']
    for k,t in titres.items():
        if res[k]:
            r+=[f'## {t} ({len(res[k])})','']
            r+=[f'- {", ".join(sorted(l[u])[:3])} : `{u}` ({e.replace("`","")})' for u,e in sorted(res[k])]+['']
    pathlib.Path('rapport-liens.md').write_text('\n'.join(r))
    print('\n'.join(r[:1])+' '+json.dumps({k:len(v) for k,v in res.items()},ensure_ascii=False))
    return 1 if res['danger'] or any(adresse(u) for u in ext) else 0

if __name__=='__main__':sys.exit(main())
