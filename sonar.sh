#!/bin/bash
# Cherche les bugs et les failles avec SonarQube.
# Usage : bash sonar.sh     puis ouvrir http://localhost:9000
set -e
SONAR=http://localhost:9000

echo "1. Démarrer SonarQube"
docker run -d --name sonarqube --memory 3g -p 127.0.0.1:9000:9000 -e SONAR_FORCEAUTHENTICATION=false sonarqube:community

echo "2. Attendre qu'il soit prêt (1 à 3 minutes)"
until curl -s $SONAR/api/system/status | grep '"UP"'; do sleep 5; done

echo "3. Analyser le code"
CLE=$(curl -s -u admin:admin -X POST "$SONAR/api/user_tokens/generate?name=analyse" | grep -o 'squ_[a-z0-9]*')
docker run --rm --network container:sonarqube -v "$PWD:/usr/src" -e SONAR_HOST_URL=$SONAR -e SONAR_TOKEN="$CLE" \
    sonarsource/sonar-scanner-cli -Dsonar.qualitygate.wait=true

echo "4. Lire le résultat"
RESULTAT=$(curl -s "$SONAR/api/issues/search?resolved=false&impactSoftwareQualities=RELIABILITY,SECURITY")
echo "$RESULTAT" | grep -oE '"(component|line|message)":("[^"]*"|[0-9]+)' || true

if echo "$RESULTAT" | grep -q '"total":0,'; then
    echo "Aucun bug, aucune faille."
else
    echo "Il y a des problèmes à corriger : la pipeline s'arrête."
    exit 1
fi
