@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title Quiz-Geo

set "PYTHON="
for %%p in ("uv run --no-project python" "py -3" "python") do if not defined PYTHON (
  %%~p -c "" >nul 2>nul && set "PYTHON=%%~p"
)
if not defined PYTHON (
  echo Python est introuvable. Installez Python 3 : https://www.python.org/downloads
  pause
  exit /b 1
)

rem Port pris (l'autre quiz, par exemple) : on essaie le suivant.
set PORT=8531
:port
netstat -an -p tcp | findstr /r /c:":%PORT% .* 0\.0\.0\.0:0 " >nul && set /a PORT+=1 >nul && goto port

echo Ouverture du jeu : http://localhost:%PORT%/ ^(Ctrl+C pour arreter^)...
rem La page s'ouvre une seconde plus tard, le temps que le serveur demarre.
start "" /b cmd /c "ping -n 2 127.0.0.1 >nul & start http://localhost:%PORT%/"
%PYTHON% scripts/serve.py %PORT%
exit /b 0
