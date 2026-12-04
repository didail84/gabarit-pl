@echo off
chcp 65001 >nul
title Installation de Gabarit
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY ( where python >nul 2>nul && set "PY=python" )
if not defined PY (
  echo Python 3 est necessaire. La page de telechargement va s'ouvrir.
  echo Pendant l'installation, cochez la case "Add python.exe to PATH".
  start "" https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
%PY% gabarit.py --install
if errorlevel 1 pause
