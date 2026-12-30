#!/bin/bash
# Sauvegarde quotidienne de CryptPad (OPENERA - ESIEA)
# Planification (crontab -e) :
#   0 4 * * * bash /home/cryptpad/openera/scripts/backup_cryptpad.sh >> /var/log/cryptpad_backup.log 2>&1
#
# Réglages possibles par variables d'environnement :
#   SOURCE_DIR, BACKUP_DIR, CONTENEUR, JOURS_CONSERVES

set -euo pipefail   # on s'arrête à la première erreur au lieu d'annoncer un faux succès
umask 077           # archives lisibles seulement par leur propriétaire

RACINE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE_DIR="${SOURCE_DIR:-$RACINE/vm-cryptpad}"
BACKUP_DIR="${BACKUP_DIR:-/home/cryptpad/backups}"
CONTENEUR="${CONTENEUR:-cryptpad}"   # container_name du docker-compose.yml
JOURS_CONSERVES="${JOURS_CONSERVES:-7}"

ARCHIVE="$BACKUP_DIR/backup_cryptpad_$(date +%Y-%m-%d_%H-%M-%S).tar.gz"
TEMPORAIRE="$ARCHIVE.en_cours"

if [ ! -d "$SOURCE_DIR/data" ]; then
    echo "[ERREUR] Rien à sauvegarder : $SOURCE_DIR/data n'existe pas."
    exit 1
fi
mkdir -p "$BACKUP_DIR"

# Quoi qu'il arrive ensuite (disque plein, Ctrl+C...), CryptPad est relancé.
# shellcheck disable=SC2317,SC2329  # appelée par trap
nettoyer() {
    rm -f "$TEMPORAIRE"
    docker start "$CONTENEUR" > /dev/null && echo "[INFO] Conteneur $CONTENEUR démarré."
}
trap nettoyer EXIT

echo "[INFO] Arrêt du conteneur $CONTENEUR (données cohérentes)..."
docker stop "$CONTENEUR" > /dev/null

echo "[INFO] Compression..."
tar -czf "$TEMPORAIRE" -C "$SOURCE_DIR" data config

echo "[INFO] Vérification de l'archive..."
tar -tzf "$TEMPORAIRE" > /dev/null
mv "$TEMPORAIRE" "$ARCHIVE"

# Rotation : seulement après une sauvegarde réussie, pour ne jamais tout perdre
find "$BACKUP_DIR" -name "backup_cryptpad_*.tar.gz" -type f -mtime "+$JOURS_CONSERVES" -delete

echo "[SUCCÈS] $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"
