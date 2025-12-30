#!/usr/bin/env bash
set -euo pipefail

# Genera requirements-hashes.txt con --require-hashes usando pip hash-checking mode.
# Requiere: python3, pip y conexión a Internet para descargar paquetes.
# Uso:
#   ./scripts/lock_with_hashes.sh
# Luego instala con:
#   python -m pip install --upgrade pip
#   pip install --require-hashes -r requirements-hashes.txt

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
REQ="$ROOT_DIR/requirements.txt"
OUT="$ROOT_DIR/requirements-hashes.txt"
WHEELHOUSE="$ROOT_DIR/.wheelhouse"

mkdir -p "$WHEELHOUSE"

python -m pip install --upgrade pip
python -m pip download --no-binary=:all: --dest "$WHEELHOUSE" -r "$REQ"

# Calcula hashes sha256 de todos los archivos descargados y compone el requirements con --hash.
{
  while IFS= read -r line; do
    # omitir líneas vacías o comentarios
    [[ -z "$line" || "$line" =~ ^# ]] && continue
    pkg="${line%%#*}"
    pkg="${pkg%%[[:space:]]*}"
    if [[ -z "$pkg" ]]; then
      continue
    fi
    echo -n "$pkg"
    for f in "$WHEELHOUSE"/*; do
      if [[ "$(basename "$f")" == ${pkg%%=*}* ]]; then
        hash=$(python - <<'PY'
import hashlib, sys
f = sys.argv[1]
h = hashlib.sha256()
with open(f, 'rb') as fh:
    h.update(fh.read())
print(h.hexdigest())
PY
        "$f")
        echo -n " --hash=sha256:$hash"
      fi
    done
    echo
  done < "$REQ"
} > "$OUT"

echo "Archivo generado: $OUT"
