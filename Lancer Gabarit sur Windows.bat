@echo off
chcp 65001 >nul
cd /d "%~dp0"
where pyw >nul 2>nul && ( start "" pyw -3 gabarit.py & exit /b 0 )
where pythonw >nul 2>nul && ( start "" pythonw gabarit.py & exit /b 0 )
where python >nul 2>nul && ( python gabarit.py & exit /b 0 )
echo Python 3 introuvable : lancez d'abord "Installer Gabarit sur Windows.bat".
pause
