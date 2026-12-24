#!/usr/bin/env bash
# Sert le jeu et ouvre le navigateur. Ctrl+C pour arrêter.
# Sans ouvrir le navigateur : NAVIGATEUR=non ./start.sh
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

JEU="Quiz-Geo"
HOTE=localhost
PORT=8531

erreur() { echo "$*" >&2; exit 1; }
trap 'echo; echo "Jeu arrêté."; exit 0' INT TERM HUP

if command -v uv >/dev/null; then
  outil=(uv run --no-project python)
elif command -v python3 >/dev/null; then
  outil=(python3)
else
  erreur "Il faut uv (https://docs.astral.sh/uv) ou Python 3. Aucun des deux n'est disponible."
fi

# Port pris, ici ou côté Windows sous WSL : on essaie le suivant.
# Le verrou évite que deux jeux lancés ensemble choisissent le même.
exec 9<"$HOME"
flock 9
pris="$(ss -ltnH; netstat.exe -an -p tcp 2>/dev/null | grep '0\.0\.0\.0:0' || true)"
while grep -q ":$PORT " <<<"$pris"; do PORT=$((PORT + 1)); done

"${outil[@]}" scripts/serve.py "$PORT" >/dev/null 9<&- &
serveur=$!
trap 'kill "$serveur" 2>/dev/null; wait "$serveur" 2>/dev/null || true' EXIT

repond() (
  exec 2>/dev/null 3<>"/dev/tcp/127.0.0.1/$PORT" || exit 1
  printf 'GET / HTTP/1.0\r\nHost: localhost\r\n\r\n' >&3
  read -rt 5 _ code _ <&3 && [ "$code" = 200 ]
)
until repond; do
  kill -0 "$serveur" 2>/dev/null || erreur "Le serveur du jeu n'a pas démarré : voir le message ci-dessus."
  sleep 0.2
done
exec 9<&-

adresse="http://$HOTE:$PORT/"
echo "$JEU : $adresse (Ctrl+C pour arrêter)"
if [ "${NAVIGATEUR:-oui}" != non ]; then
  if grep -qi microsoft /proc/version && command -v explorer.exe >/dev/null; then
    explorer.exe "$adresse" || true # son code retour n'est pas fiable
  elif command -v xdg-open >/dev/null; then
    xdg-open "$adresse" >/dev/null 2>&1 || true
  fi
fi
wait "$serveur"
