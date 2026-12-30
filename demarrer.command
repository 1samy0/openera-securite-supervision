#!/bin/bash
# Lance la démo : bash demarrer.command (ou double-clic sur Mac si le fichier est exécutable)
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PATH:/usr/local/bin:/Applications/Docker.app/Contents/Resources/bin"
PAGE="http://localhost:8088"

if ! command -v docker > /dev/null; then
    echo "Docker n'est pas installé : https://www.docker.com/products/docker-desktop/"
    exit 1
fi

if ! docker info > /dev/null 2>&1; then
    echo "Démarrage de Docker Desktop..."
    if [ "$(uname)" = "Darwin" ]; then open -a Docker; fi
    for _ in $(seq 60); do
        docker info > /dev/null 2>&1 && break
        sleep 2
    done
fi
if ! docker info > /dev/null 2>&1; then
    echo "Docker ne répond pas. Ouvrir Docker Desktop, attendre qu'il soit prêt, puis relancer."
    exit 1
fi

echo "Lancement d'OPENERA (le premier lancement télécharge les images)..."
docker compose up -d --build

echo "Attente de la page de contrôle..."
for _ in $(seq 60); do
    curl -fs "$PAGE" > /dev/null 2>&1 && break
    sleep 2
done

echo
docker compose ps
echo
echo "Page de contrôle : $PAGE"
echo "Pour arrêter     : arreter.command"
if [ "$(uname)" = "Darwin" ]; then open "$PAGE"; fi
