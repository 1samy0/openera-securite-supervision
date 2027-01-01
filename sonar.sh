#!/bin/bash
# Analyse la qualité du code avec SonarQube.
# Usage : bash sonar.sh     puis ouvrir http://localhost:9000
set -euo pipefail
cd "$(dirname "$0")"
SONAR="http://localhost:9000"
PROJET=$(grep "^sonar.projectKey=" sonar-project.properties | cut -d= -f2)

echo "1. Démarrage de SonarQube (1 à 3 minutes)"
docker rm -f sonarqube > /dev/null 2>&1 || true
docker run -d --name sonarqube --memory 3g -p 127.0.0.1:9000:9000 \
    -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true \
    -e SONAR_FORCEAUTHENTICATION=false \
    sonarqube:community > /dev/null
for _ in $(seq 60); do
    curl -s "$SONAR/api/system/status" | grep -q '"UP"' && break
    sleep 5
done

echo "2. Analyse du code"
TOKEN=$(curl -fsS -u admin:admin -X POST "$SONAR/api/user_tokens/generate?name=analyse" \
    | grep -o '"token":"[^"]*"' | cut -d'"' -f4)
docker run --rm --network container:sonarqube -v "$PWD:/usr/src" \
    -e SONAR_HOST_URL="$SONAR" -e SONAR_TOKEN="$TOKEN" \
    sonarsource/sonar-scanner-cli -Dsonar.qualitygate.wait=true

echo "3. Résultat"
nombre() {   # nombre <type de problème>
    curl -fsS "$SONAR/api/issues/search?components=$PROJET&resolved=false&ps=1&impactSoftwareQualities=$1" \
        | grep -o '"total":[0-9]*' | head -1 | cut -d: -f2
}
BUGS=$(nombre RELIABILITY)
FAILLES=$(nombre SECURITY)
AMELIORATIONS=$(nombre MAINTAINABILITY)
echo "Bugs : $BUGS | Failles : $FAILLES | Améliorations conseillées : $AMELIORATIONS" \
    | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"

if [ "$BUGS" -gt 0 ] || [ "$FAILLES" -gt 0 ]; then
    echo "Il y a des bugs ou des failles à corriger : la pipeline s'arrête."
    curl -fsS "$SONAR/api/issues/search?components=$PROJET&resolved=false&ps=100&impactSoftwareQualities=RELIABILITY,SECURITY" \
        | grep -oE '"(component|line|message)":("[^"]*"|[0-9]+)'
    exit 1
fi
echo "Aucun bug, aucune faille."
