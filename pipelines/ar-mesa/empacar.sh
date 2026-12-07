#!/usr/bin/env bash
# Empaca un momento de la maqueta para Quick Look: USDA de texto -> USDC binario -> USDZ, y lo
# revisa con usdchecker --arkit. Herramientas de macOS (/usr/bin), como el 106 y el Jardín.
# Uso: empacar.sh <carpeta con modelo.usda y textura.jpg> <salida.usdz>
#      empacar.sh --variantes <carpeta con modelo.usda y textura-<momento>.jpg> <salida.usdz>
#        (prueba de variantes de SINTESIS-LOCALIDADES.md §1.4: un USDZ con los momentos como variantes)
# Sale con error si usdchecker --arkit no aprueba (con advertencias también: --strict).
set -euo pipefail
variantes=0
if [ "${1:-}" = "--variantes" ]; then variantes=1; shift; fi
dir="$1"; salida="$2"
cd "$dir"
rm -f modelo.usdc
usdcat modelo.usda -o modelo.usdc
rm -f "$salida"
# Primero la capa, luego las texturas: Quick Look abre el primer archivo del paquete.
if [ $variantes = 1 ]; then
  usdzip "$salida" modelo.usdc textura-*.jpg >/dev/null
else
  usdzip "$salida" modelo.usdc textura.jpg >/dev/null
fi
if usdchecker --arkit --strict "$salida" > usdchecker.txt 2>&1; then
  echo "usdchecker --arkit --strict: aprobado"
else
  cat usdchecker.txt >&2
  echo "usdchecker --arkit --strict: FALLA ($salida)" >&2
  exit 1
fi
