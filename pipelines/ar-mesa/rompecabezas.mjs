// Piezas del rompecabezas de la ciudad (panel/ar/ROMPECABEZAS.md). Cada pieza se arma como una localidad de
// nivel M con la receta de zonas.json «rompecabezas.receta», con tres diferencias que solo valen para ellas
// (pieza: true): el límite de adentro es el rectángulo de la pieza (limiteDe en generalizar.mjs), las
// construcciones que cruzan el borde entran a las dos piezas (cortar_borde en generalizar.sql) y la cota base
// es una sola para todas (cotaBase en generar.mjs). Las localidades publicadas no cambian.
// pruebas/ar-mesa-rompecabezas.prueba.js arma las piezas con la misma regla (piezasDe) por su cuenta.

export function piezasDe(ZONAS) {
  const rc = ZONAS.rompecabezas;
  if (!rc) return [];
  const total = rc.columnas * rc.filas;
  return rc.piezas.map((p) => ({
    ...rc.receta, ...p,
    codigo: p.id, tipo: 'localidad', pieza: true, rompecabezas: rc.id,
    nombre: `Pieza ${p.numero}: ${p.lugar}`,
    titulo: `${rc.titulo}, pieza ${p.numero}`,
    bajada: `Pieza ${p.numero} de ${total} del rompecabezas del centro de Bogotá: ${p.lugar}. Mide ${rc.receta.base_cm[0]} por ${rc.receta.base_cm[1]} cm, a escala 1:${rc.receta.escala}, y un piso mide 0,3 mm. Las torres y las construcciones grandes van una por una. Las casas se juntan por manzana, con la altura que más se repite en cada una.`,
  }));
}
