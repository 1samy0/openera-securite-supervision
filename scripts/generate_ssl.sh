#!/bin/bash
# Génération de certificats SSL auto-signés pour le laboratoire
# Projet OPENERA - ESIEA
#
# Usage : sudo bash generate_ssl.sh [domaine principal] [domaine bac à sable]

set -euo pipefail

# 1. Réglages (chemins standards Debian/Nginx)
DOMAINE="${1:-openera.example.com}"
DOMAINE_SANDBOX="${2:-sandbox.$DOMAINE}"
KEY_PATH="${KEY_PATH:-/etc/ssl/private/cryptpad-selfsigned.key}"
CERT_PATH="${CERT_PATH:-/etc/ssl/certs/cryptpad-selfsigned.crt}"
DAYS_VALID=365

# 2. Vérification des droits root
if [ "$EUID" -ne 0 ]; then
    echo "[ERREUR] Ce script doit être lancé en root (sudo)."
    exit 1
fi

mkdir -p "$(dirname "$KEY_PATH")" "$(dirname "$CERT_PATH")"

# 3. Génération
# umask 077 : la clé privée n'est lisible que par root dès sa création
# -nodes : pas de mot de passe, pour que Nginx puisse redémarrer tout seul
# subjectAltName : obligatoire, les navigateurs n'utilisent plus le champ CN
echo "[INFO] Certificat pour $DOMAINE et $DOMAINE_SANDBOX..."
umask 077
openssl req -x509 -nodes -days "$DAYS_VALID" -newkey rsa:2048 \
    -keyout "$KEY_PATH" \
    -out "$CERT_PATH" \
    -subj "/C=FR/ST=IDF/L=Paris/O=ESIEA/OU=Openera/CN=$DOMAINE" \
    -addext "subjectAltName=DNS:$DOMAINE,DNS:$DOMAINE_SANDBOX" 2> /dev/null

chmod 600 "$KEY_PATH"
chmod 644 "$CERT_PATH"   # le certificat est public

echo "[SUCCÈS] Clé privée : $KEY_PATH"
echo "[SUCCÈS] Certificat : $CERT_PATH"
