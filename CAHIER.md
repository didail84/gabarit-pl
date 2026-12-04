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

- 2026-12-04 — **2.3.0** : socle 2.0 recopié dans la page (Gabarit reste un seul fichier) : barre d'état, Ctrl+K sur les onglets et la base commune, assistant, profils, verrouillage, sauvegardes du navigateur, Réglages communs, plantages. `version.json` ne liste plus les fichiers internes de Git (correction de `gabarit.py --manifest`). Kit joint automatiquement à chaque release.

- 2026-12-04 : première mise en ligne du code sur GitHub.
