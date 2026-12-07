#!/usr/bin/env bash
# Revisa los USDZ de «Bogotwin en tu mesa» con las herramientas de USD (usdchecker, usdcat):
#  · usdchecker --arkit --strict sin un solo problema (lo que pide Quick Look),
#  · créditos de Catastro e IDECA en customLayerData, metersPerUnit = 1, upAxis = Y,
#  · ninguna malla con doubleSided = 1 y todas con subdivisionScheme = "none".
# Necesita los modelos generados (node pipelines/ar-mesa/generar.mjs) y usdchecker/usdcat en el PATH
# (pip install usd-core). Uso: bash pruebas/ar-mesa-usd.sh
set -u
cd "$(dirname "$0")/.."
salida=pipelines/ar-mesa/salida
if ! command -v usdchecker >/dev/null || ! command -v usdcat >/dev/null; then
  echo "SALTA  no hay usdchecker ni usdcat (pip install usd-core)"; exit 0
fi
shopt -s nullglob
archivos=("$salida"/*.usdz)
if [ ${#archivos[@]} -eq 0 ]; then echo "SALTA  no hay USDZ en $salida (node pipelines/ar-mesa/generar.mjs)"; exit 0; fi
pasan=0; fallan=0
res() { if [ "$1" = 0 ]; then echo "PASA   $2"; pasan=$((pasan+1)); else echo "FALLA  $2${3:+  ($3)}"; fallan=$((fallan+1)); fi; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for f in "${archivos[@]}"; do
  n=$(basename "$f")
  out=$(usdchecker --arkit --strict "$f" 2>&1); st=$?
  res $st "$n: usdchecker --arkit --strict" "$(echo "$out" | grep -v '^Success' | head -3 | tr '\n' ' ')"
  usdcat "$f" --out "$tmp/m.usda" 2>/dev/null || usdcat "$f" > "$tmp/m.usda"
  a="$tmp/m.usda"
  grep -q 'metersPerUnit = 1$' "$a" && grep -q 'upAxis = "Y"' "$a"; res $? "$n: metersPerUnit = 1 y upAxis = Y"
  grep -q 'customLayerData' "$a" && grep -q 'Catastro Bogotá (UAECD)' "$a" && grep -q 'IDECA' "$a" && grep -q 'CC BY 4.0' "$a"; res $? "$n: créditos de Catastro e IDECA (CC BY 4.0) en customLayerData"
  grep -q 'produced using Copernicus WorldDEM-30' "$a" && grep -q 'do not incur any liability' "$a"; res $? "$n: aviso y exención de Copernicus en customLayerData"
  ! grep -q 'doubleSided = 1' "$a"; res $? "$n: ninguna malla con doubleSided = 1"
  mallas=$(grep -c 'def Mesh' "$a"); sinSub=$(grep -c 'subdivisionScheme = "none"' "$a")
  [ "$mallas" -gt 0 ] && [ "$mallas" = "$sinSub" ]; res $? "$n: subdivisionScheme = none en las $mallas mallas" "$sinSub de $mallas"
  ! grep -qi 'openstreetmap\|odbl\|transmilenio' "$a"; res $? "$n: nada de OSM ni de TransMilenio"
done
echo "AR en la mesa (USDZ): $pasan pasan, $fallan fallan"
[ $fallan -eq 0 ]
