# Gabarit — fiche projet

Suite **Chantier**. Itinéraires poids lourds vers les chantiers (interdictions de tonnage, hauteur, largeur).
Dépôt : `didail84/gabarit-pl` (le dépôt `itineraire-poids-lourds`, créé plus tôt, fait doublon).

## État au 4 décembre 2026

- Version mise en ligne : **2.2.0** (10 novembre 2026), telle que livrée par Didier, sans modification.
- Technique : page HTML (`Gabarit.html`, identique à `app/index.html`) utilisable seule dans un navigateur, ou version installée avec `gabarit.py` (Python 3.8+) qui enregistre les données sur le disque, sauvegarde chaque jour et peut travailler sur le NAS. Installation : `Installer Gabarit sur Mac.command` / `Installer Gabarit sur Windows.bat`. `version.json` liste les fichiers et leurs empreintes pour les mises à jour.

## Reste à faire

- Passer au socle 2.0 et au contrôle qualité (banc d'essai).
- Quand un fichier change, mettre à jour sa taille et son empreinte dans `version.json`.

## Historique

- 2026-12-04 : première mise en ligne du code sur GitHub.
