#!/usr/bin/env bash
# Instala el lanzador "Editor de capturas" en el menú de aplicaciones.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/applications"
mkdir -p "$DEST"
sed "s|@DIR@|$DIR|g" "$DIR/capturapantalla.desktop" > "$DEST/capturapantalla.desktop"
update-desktop-database "$DEST" 2>/dev/null || true
echo "Instalado en $DEST/capturapantalla.desktop"
