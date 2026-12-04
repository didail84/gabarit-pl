#!/bin/bash
# Lance Gabarit sans l'installer (depuis ce dossier).
cd "$(dirname "$0")" || exit 1
for c in "$(command -v python3)" /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3; do
  if [ -n "$c" ] && [ -x "$c" ]; then exec "$c" gabarit.py; fi
done
echo "Python 3 introuvable. Installez-le avec :  brew install python"
read -n1 -p "Appuyez sur une touche pour fermer…"
