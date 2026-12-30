#!/bin/bash
# Arrête la démo. Les documents CryptPad et les historiques sont conservés.
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PATH:/usr/local/bin:/Applications/Docker.app/Contents/Resources/bin"
docker compose down
