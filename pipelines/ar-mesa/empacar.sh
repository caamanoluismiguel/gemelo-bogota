#!/usr/bin/env bash
# Empaca un momento de la maqueta para Quick Look: USDA de texto -> USDC binario -> USDZ, y lo
# revisa con usdchecker --arkit. Herramientas de macOS (/usr/bin), como el 106 y el Jardín.
# Uso: empacar.sh <carpeta con modelo.usda y textura.jpg> <salida.usdz>
# Sale con error si usdchecker --arkit no aprueba (con advertencias también: --strict).
set -euo pipefail
dir="$1"; salida="$2"
cd "$dir"
rm -f modelo.usdc
usdcat modelo.usda -o modelo.usdc
rm -f "$salida"
# Primero la capa, luego la textura: Quick Look abre el primer archivo del paquete.
usdzip "$salida" modelo.usdc textura.jpg >/dev/null
if usdchecker --arkit --strict "$salida" > usdchecker.txt 2>&1; then
  echo "usdchecker --arkit --strict: aprobado"
else
  cat usdchecker.txt >&2
  echo "usdchecker --arkit --strict: FALLA ($salida)" >&2
  exit 1
fi
