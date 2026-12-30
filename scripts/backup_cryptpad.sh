#!/bin/bash
# Sauvegarde quotidienne de CryptPad (OPENERA - ESIEA)
# Planification (crontab -e) :
# 0 4 * * * /home/cryptpad/backup_cryptpad.sh >> /var/log/cryptpad_backup.log 2>&1

SOURCE_DIR="/home/cryptpad/cryptpad"
BACKUP_DIR="/home/cryptpad/backups"
CONTAINER_NAME="cryptpad"
DATE=$(date +%Y-%m-%d_%H-%M-%S)
ARCHIVE_NAME="backup_cryptpad_$DATE.tar.gz"

mkdir -p "$BACKUP_DIR"

echo "[INFO] Arrêt du conteneur..."
docker stop "$CONTAINER_NAME"

echo "[INFO] Compression..."
tar -czf "$BACKUP_DIR/$ARCHIVE_NAME" -C "$(dirname "$SOURCE_DIR")" "$(basename "$SOURCE_DIR")"

echo "[INFO] Redémarrage..."
docker start "$CONTAINER_NAME"

# Rotation sur 7 jours
find "$BACKUP_DIR" -name "backup_cryptpad_*.tar.gz" -type f -mtime +7 -delete
echo "[SUCCESS] Sauvegarde terminée : $ARCHIVE_NAME"
