# Atlas des instruments méconnus

## Mise en ligne (GitHub, gratuit, rien à installer)
1. Créez un compte sur https://github.com puis un dépôt public (bouton "New").
2. "Add file" > "Upload files" : glissez tout le contenu décompressé. "Commit changes".
3. Settings > Pages > Source : "GitHub Actions".
4. Onglet code : "Add file" > "Create new file". Nom : .github/workflows/publier.yml
   Collez le contenu de publier.yml, puis "Commit changes".
5. Onglet Actions : attendez la coche verte. L'adresse du site est dans Settings > Pages.

## Pause et reprise
data/suivi.json liste les pays traités. Relancez "Run workflow" pour continuer : ils sont sautés.
Pour tout réimporter, supprimez data/suivi.json.

## Réglage
SEUIL (30) : baissez-le pour ne garder que les instruments les plus confidentiels.

## Sécurité et mentions légales de la page d'essai
Le dossier normes/ est appliqué à la copie publiée, pas à essai/index.html.
- securiser.py bloque tout script étranger et empêche les cookies des sites de photos. Une photo d'un nouveau site doit y être autorisée (liste IMAGES), sinon elle ne s'affiche pas ; le journal de publication le signale.
- informations.html contient les mentions légales.
