#!/bin/bash

# Script de génération automatique de certificats SSL auto-signés
# Projet OPENERA - ESIEA

# 1. Définition des chemins (Standards Debian/Nginx)
KEY_PATH="/etc/ssl/private/cryptpad-selfsigned.key"
CERT_PATH="/etc/ssl/certs/cryptpad-selfsigned.crt"
DAYS_VALID=365

echo "Démarrage de la génération SSL pour OPENERA..."

# 2. Vérification des droits root
if [ "$EUID" -ne 0 ]; then
  echo "[ERREUR] Ce script doit être lancé en root (sudo)."
  exit 1
fi

# 3. Création des répertoires si nécessaire
mkdir -p /etc/ssl/private
mkdir -p /etc/ssl/certs

# 4. Génération du certificat
# -nodes : Pas de mot de passe pour que Nginx puisse redémarrer tout seul
# -newkey rsa:2048 : Clé robuste standard
echo "Génération de la clé privée et du certificat..."

openssl req -x509 -nodes -days "$DAYS_VALID" -newkey rsa:2048 \
    -keyout "$KEY_PATH" \
    -out "$CERT_PATH" \
    -subj "/C=FR/ST=IDF/L=Paris/O=ESIEA/OU=Openera/CN=openera.local"

# 5. Gestion des permissions (Sécurité maximale)
# Seul root doit pouvoir lire la clé privée
chmod 600 "$KEY_PATH"
chmod 644 "$CERT_PATH"

echo "SUCCÈS : Certificats générés."
echo "   - Clé privée : $KEY_PATH"
echo "   - Certificat : $CERT_PATH"
echo ""
echo "Vous pouvez maintenant lancer Nginx."
