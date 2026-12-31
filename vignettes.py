import json,urllib.request,urllib.parse,time,pathlib,subprocess,re
UA='atlas-instruments/1.0 (https://github.com/MusicalWorldArchives/atlas-instruments)'
p=pathlib.Path('data/collecte/vignettes');p.mkdir(parents=True,exist_ok=True)
for x in json.load(open('sel.json')):
    nom=urllib.parse.unquote(x['image']['page'].split('File:',1)[1])
    u='https://commons.wikimedia.org/wiki/Special:FilePath/'+urllib.parse.quote(nom)+'?width=330'
    for essai in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':UA}),timeout=60) as r:(p/(x['q']+'.jpg')).write_bytes(r.read());break
        except Exception as e:print(x['q'],e,flush=True);time.sleep(20)
    time.sleep(3)
subprocess.run('git add data/collecte/vignettes && git commit -qm "Vignettes à vérifier" && git pull -q --rebase && git push -q',shell=True)
