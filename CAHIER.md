# Gabarit — fiche projet

Suite **Chantier**. Itinéraires poids lourds vers les chantiers (interdictions de tonnage, hauteur, largeur).
Dépôt : `didail84/gabarit-pl` (le dépôt `itineraire-poids-lourds`, créé plus tôt, fait doublon).

## État au 4 décembre 2026

- Version : **2.3.0** (2.2.0 du 10 novembre 2026 = version livrée par Didier, premier envoi).
- Technique : page HTML (`Gabarit.html`, identique à `app/index.html`) utilisable seule dans un navigateur, ou version installée avec `gabarit.py` (Python 3.8+) qui enregistre les données sur le disque, sauvegarde chaque jour et peut travailler sur le NAS. Installation : `Installer Gabarit sur Mac.command` / `Installer Gabarit sur Windows.bat`. `version.json` liste les fichiers et leurs empreintes pour les mises à jour.

## Reste à faire

- Banc d'essai des calculs d'itinéraire et des restrictions (aujourd'hui GitHub vérifie le socle et que la page est à jour).
- Après une modification de `app/index.html` ou du socle : `python3 tools/integrer-socle.py` (recopie le socle dans la page, met à jour `Gabarit.html` et `version.json`).

## Historique

- 2026-12-21 — **2.5.1** : installateurs directs joints à chaque release par GitHub Actions (`kits.yml`, fabrication `tools/fabriquer-installateurs.py`, modèles dans `installateurs/`) : Windows `Gabarit-Windows-Installation.exe` (Inno Setup, Python 3.12 embarqué, installation sans droits administrateur dans %LOCALAPPDATA%\Programs\Gabarit), Mac `Gabarit-Mac.zip` + `Gabarit-Mac.dmg` (Gabarit.app, Python 3.8+ requis, lien python.org s'il manque), Linux `Gabarit-Linux.deb` (/opt/gabarit, commande `gabarit`) et `Gabarit-Linux.tar.gz` (`Installer Gabarit sur Linux.sh`). Liens fixes : `releases/latest/download/<fichier>`. Chaque installateur est essayé par GitHub (installation + démarrage) avant publication.

- 2026-12-12 — **2.5.0** : socle 3.3.0 « Partager » (envoyer par WhatsApp ou mail avec PDF de l’écran, contacts communs, impression avec en-tête et mention ©, numérisation scanner / caméra / photo en PDF, documents et photos par dossier).

- 2026-12-05 — **2.4.0** : socle 3.0.0 « Le Carrefour » (réglages communs, registre et lancement des logiciels, Ctrl+Maj+K, rangement de la fenêtre, panneaux redimensionnables, dispositions, mode chantier, presse-papiers chantier, envois entre logiciels, Quoi de neuf, Prochainement, Mon idée, astuces, santé).

- 2026-12-04 — banc d'essai des calculs `tests/banc-calculs.js` (47 cas, fonctions prises telles quelles dans app/index.html) : poids et dimensions du Code de la route, catégories de transport exceptionnel, Pâques et jours fériés, interdictions du week-end (fusion samedi férié + dimanche), samedis d'été, unités OpenStreetMap, vitesses PL ; distances refaites par une autre formule, coût d'un trajet, rotations, temps de conduite (CE 561/2006). Lancé avant la fabrication des kits.

- 2026-12-04 — **2.3.0** : socle 2.0 recopié dans la page (Gabarit reste un seul fichier) : barre d'état, Ctrl+K sur les onglets et la base commune, assistant, profils, verrouillage, sauvegardes du navigateur, Réglages communs, plantages. `version.json` ne liste plus les fichiers internes de Git (correction de `gabarit.py --manifest`). Kit joint automatiquement à chaque release.

- 2026-12-04 : première mise en ligne du code sur GitHub.

## Propriété (2026-12-11)
- Mention « © DIDIER BELTRAN — Toute reproduction et modification du logiciel est interdite. » en bas de la fenêtre (barre d'état) et dans « À propos » — socle 3.2.0 pour les logiciels JavaScript, étiquette permanente de la barre d'état pour les logiciels Python. Licence : tous droits réservés (fichier `LICENSE`, `"license": "UNLICENSED"`), validé par Didier le 11/12/2026.
