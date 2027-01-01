"""Protège la page d'essai au moment de la publication : python3 normes/securiser.py site/essai

Le fichier essai/index.html du dépôt reste tel que les autres outils le produisent. Ici on ajoute, dans la copie publiée :
- une politique de sécurité (CSP) : seuls les scripts présents dans la page, reconnus par leur empreinte, s'exécutent ;
- le chargement des photos et des sons de Wikimedia sans cookie ;
- la page « informations » (mentions légales, confidentialité, accessibilité) et les liens vers elle.
"""
import base64,hashlib,pathlib,re,shutil,sys

ICI=pathlib.Path(__file__).parent
IMAGES=('https://upload.wikimedia.org','https://thumb.wikimedia.org','https://images2.metmuseum.org')
SONS=('https://upload.wikimedia.org',)
SCRIPT=re.compile(r'<script>(.*?)</script>',re.S)

def avertir(m):print('::warning title=Page d’essai::'+m)
def empreinte(s):return "'sha256-"+base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()+"'"

def adresse_directe(m):
    """Special:FilePath redirige sans autoriser le chargement sans cookie : on vise le fichier lui-même."""
    from urllib.parse import quote,unquote
    nom=unquote(m[1]).replace(' ','_');h=hashlib.md5(nom.encode()).hexdigest()
    return f'https://upload.wikimedia.org/wikipedia/commons/{h[0]}/{h[:2]}/{quote(nom)}'

def une_fois(h,avant,apres):
    if h.count(avant)!=1:sys.exit(f'securiser.py : repère trouvé {h.count(avant)} fois au lieu d’une : {avant}')
    return h.replace(avant,apres)

def securiser(h):
    h=h.replace('\r\n','\n')
    h=h.replace('https://images.metmuseum.org/','https://images2.metmuseum.org/')
    h=re.sub(r'https://commons\.wikimedia\.org/wiki/Special:FilePath/([^"?]+)(?:\?[^"]*)?',adresse_directe,h)
    h=re.sub(r'<link rel="preconnect" href="(https://[^"]+)">',r'<link rel="preconnect" href="\1" crossorigin>',h)
    h=re.sub(r'(\w+)\.style\.backgroundImage=`url\("\$\{([^}]+)\}"\)`',r'fondSansCookie(\1,\2)',h)
    fin=h.rindex('</body>')
    h=h[:fin]+'<script>'+(ICI/'normes.js').read_text('utf8')+'</script>'+h[fin:]
    h=une_fois(h,'</style></head>',(ICI/'normes.css').read_text('utf8')+'</style></head>')
    h=une_fois(h,'</head><body>','</head><body><noscript><p class="sansjs">Cet atlas a besoin de JavaScript pour s’afficher. <a href="informations/">Mentions légales et confidentialité</a></p></noscript>')
    h=une_fois(h,'<meta charset="utf-8">','<meta charset="utf-8">@@CSP@@<script>'+(ICI/'garde.js').read_text('utf8')+'</script>')
    # contrôles : ce qui serait bloqué, ou qui contournerait la protection, est signalé dans le journal de publication
    sans_scripts=SCRIPT.sub('',h)
    if re.search(r'<script\b',sans_scripts):avertir('un script extérieur ou avec attributs sera bloqué.')
    if re.search(r'<[a-z]+\b[^>]*\son[a-z]+=',sans_scripts[-20000:]):avertir('un attribut on…= dans le HTML sera bloqué.')
    if re.search(r'\beval\(|new Function\b|document\.write\(',''.join(x for x in SCRIPT.findall(h) if not x.startswith('// https://d3js.org'))):avertir('du code interprété à la volée sera bloqué.')
    if re.search(r'backgroundImage\s*=(?!\'url\("\'\+URL)',h):avertir('une image de fond est peut-être chargée avec des cookies.')
    hotes=set(re.findall(r'"(?:i|g)": ?"(https?://[^/"]+)',h))-set(IMAGES)
    if hotes:avertir('photos bloquées, site non autorisé : '+', '.join(sorted(hotes)))
    csp="; ".join(["default-src 'none'","script-src "+' '.join(dict.fromkeys(empreinte(s) for s in SCRIPT.findall(h))),
        "style-src 'unsafe-inline'","font-src data:","img-src 'self' data: blob: "+' '.join(IMAGES),
        "media-src 'self' "+' '.join(SONS),"connect-src 'self' "+' '.join(IMAGES),"base-uri 'none'","form-action 'none'","upgrade-insecure-requests"])
    return h.replace('@@CSP@@',f'<meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="strict-origin">',1)

if __name__=='__main__':
    d=pathlib.Path(sys.argv[1]);p=d/'index.html'
    p.write_text(securiser(p.read_text('utf8')),'utf8')
    (d/'informations').mkdir(exist_ok=True);shutil.copy(ICI/'informations.html',d/'informations'/'index.html')
    print('page d’essai protégée')
