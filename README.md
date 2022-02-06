
Ligne de commande\ (WINDOWS)
Nota: pip et virtualenv doivent être installés.

Créer  virtualenv: python3 -m venv venv\
Activer le virtualenv en allant à la racine du projet puis taper la commande : venv\Scripts\activate
Installer  les packages: pip install -r requirements.txt\
Les paramètres et variables d'environnement sont dans les fichier config.py et .flaskenv\
Les adapter
\
\
Lancer flask db init pour initialiser migrations\
Lancer flask db migrate et flask db upgrade pour créer create les tables conformément aux modèles\
Ces 2 dernières commandes sont lancées à chaque mise à jour des modèles\

Ouvrir http://localhost:5000  depuis un navigateur\
Run tests by doing python tests.py

pip freeze > requirements.txt
"# cipres-back" 
"# cipres-back" 

OCR
https://ocrmypdf.readthedocs.io/en/latest/installation.html#native-windows 

GIT
git add .
git commit
git push
