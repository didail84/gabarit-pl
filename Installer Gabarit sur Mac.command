#!/bin/bash
# Installe Gabarit dans Applications (dossier personnel) et crée un raccourci sur le Bureau.
cd "$(dirname "$0")" || exit 1
PY=""
for c in "$(command -v python3)" /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3; do
  if [ -n "$c" ] && [ -x "$c" ] && "$c" -c 'import sys; sys.exit(0 if sys.version_info>=(3,8) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "Python 3.8 ou plus récent est nécessaire."
  echo "Installez-le avec Homebrew :   brew install python"
  read -n1 -p "Appuyez sur une touche pour fermer…"; exit 1
fi
"$PY" gabarit.py --install
sleep 2
