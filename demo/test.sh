#!/bin/bash
# Test de bout en bout : la démo doit être lancée (docker compose up -d --build).
# Vérifie que chaque service répond et que l'IDS détecte bien les attaques.
# Les fonctions passées en argument à « attendre » semblent inutilisées à shellcheck :
# shellcheck disable=SC2317,SC2329
set -uo pipefail

ECHECS=0
resultat() {   # resultat <code> <description>
    if [ "$1" -eq 0 ]; then echo "[OK]    $2"; else echo "[ÉCHEC] $2"; ECHECS=$((ECHECS + 1)); fi
}

attendre() {   # attendre <secondes> <description> <commande...>
    local limite=$((SECONDS + $1)) description="$2"
    shift 2
    until "$@" > /dev/null 2>&1; do
        if [ "$SECONDS" -ge "$limite" ]; then resultat 1 "$description"; return; fi
        sleep 2
    done
    resultat 0 "$description"
}

contient() { [[ "$(curl -fsS "$1")" == *"$2"* ]]; }

prometheus_vaut() {   # la requête PromQL renvoie-t-elle 1 ?
    local reponse
    reponse=$(curl -fsS --get --data-urlencode "query=$1" http://localhost:9090/api/v1/query)
    [[ "$reponse" == *',"1"]'* ]]
}

compteur() {   # compteur <TYPE>
    curl -fsS http://localhost:8088/api/ids | python3 -c "import json,sys; print(json.load(sys.stdin)['attaques']['$1'])"
}

attaquer() { curl -fsS -X POST -H "X-Openera: demo" "http://localhost:8088/api/attaque/$1" > /dev/null; }

verifier_attaque() {   # verifier_attaque <scénario> <TYPE> <alertes attendues>
    local avant apres nouvelles code=1
    avant=$(compteur "$2")
    attaquer "$1"
    sleep 3
    apres=$(compteur "$2")
    nouvelles=$((apres - avant))
    if [ "$nouvelles" -eq "$3" ]; then code=0; fi
    resultat "$code" "Scénario $1 : $nouvelles alerte(s) $2, $3 attendue(s)"
}

echo "--- Services"
attendre 60 "Page de contrôle" contient http://localhost:8088 "page de contrôle"
attendre 180 "Portail OPENERA (Nginx)" contient http://localhost:3000 "OPENERA | Portail"
attendre 180 "CryptPad derrière Nginx" contient http://localhost:3000/api/config httpUnsafeOrigin
attendre 60 "Bac à sable CryptPad" curl -fsS http://localhost:3001/api/config
attendre 90 "Grafana : tableau de bord installé" contient http://localhost:3002/api/dashboards/uid/openera OPENERA
attendre 60 "IDS à l'écoute" prometheus_vaut "ids_sniffer_actif"
attendre 90 "Sonde Blackbox : CryptPad en ligne" prometheus_vaut "probe_success"
attendre 60 "Prometheus joint toutes ses cibles" prometheus_vaut "min(up)"

echo "--- Détection"
verifier_attaque xmas XMAS 5
verifier_attaque null NULL 5
verifier_attaque syn SYN_FLOOD 3
sleep 6   # on sort de la fenêtre de 5 secondes
verifier_attaque normal SYN_FLOOD 0
attendre 30 "Prometheus déclenche l'alerte AttaqueDetectee" \
    contient http://localhost:9090/api/v1/alerts AttaqueDetectee

echo
if [ "$ECHECS" -gt 0 ]; then echo "$ECHECS vérification(s) en échec"; exit 1; fi
echo "Tout fonctionne."
