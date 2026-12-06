# Mesonote

Application indépendante avec deux espaces : professeur et élève.

## Fonctionnalités prévues
- Le professeur publie des cours, des devoirs (avec liens et fichiers) et des liens utiles.
- L'élève consulte les publications et coche les devoirs terminés.
- L'élève dispose de son bloc-notes personnel.

## Lancer en local
```powershell
py -m pip install -r requirements.txt
py app.py
``
Puis ouvrir http://127.0.0.1:5000.

La clé de session doit être définie dans la variable d'environnement `SECRET_KEY` avant tout déploiement.
Les mots de passe de démonstration sont stockés sous forme de dérivés PBKDF2 dans `app.py`.
