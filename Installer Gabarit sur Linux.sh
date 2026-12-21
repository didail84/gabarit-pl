#!/bin/bash
# Installe Gabarit pour l'utilisateur (aucun mot de passe demandé) et l'ajoute au menu des applications.
cd "$(dirname "$0")" || exit 1
PY=""
for c in "$(command -v python3)" /usr/bin/python3 /usr/local/bin/python3; do
  if [ -n "$c" ] && [ -x "$c" ] && "$c" -c 'import sys; sys.exit(0 if sys.version_info>=(3,8) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.8 ou plus récent est nécessaire."
  echo "Ubuntu, Debian, Mint, OpenMediaVault :   sudo apt install python3"
  echo "Fedora :                                 sudo dnf install python3"
  read -n1 -p "Appuyez sur une touche pour fermer…"; exit 1
fi
echo "Installation de Gabarit…"
"$PY" gabarit.py --install || { echo "L'installation a échoué : copiez ce message et envoyez-le à Claude."; read -n1 -p "Appuyez sur une touche pour fermer…"; exit 1; }
echo "Gabarit est installé : il est dans le menu des applications (rubrique Utilitaires)."
sleep 2
