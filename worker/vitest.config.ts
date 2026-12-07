import { readdirSync, readFileSync } from "node:fs";
import { cloudflareTest } from "@cloudflare/vitest-plugin";
import { defineConfig } from "vitest/config";

// Archivos de muestra para las pruebas de /tm/buses: dos fotos de positions.pb ya limpias
// (sin placas ni códigos de bus, ver scripts/limpiar-muestra.mjs) y los recorridos que publica
// el sitio. Se pasan como datos porque las pruebas corren dentro de workerd, sin disco.
const transporte = "../site/datos/transporte/";
const binFormas = readdirSync(transporte).find((f) => /^tm-shapes-[0-9a-f]{8}\.bin$/.test(f));
if (!binFormas) throw new Error("falta site/datos/transporte/tm-shapes-<version>.bin");
const datos = (ruta: string) => new Uint8Array(readFileSync(ruta));

export default defineConfig({
  plugins: [
    cloudflareTest({
      wrangler: { configPath: "./wrangler.toml" },
      miniflare: {
        // Valores falsos solo para pruebas. Nunca una clave real.
        bindings: {
          ANTHROPIC_API_KEY: "clave-falsa-de-prueba",
          TURNSTILE_SECRET: "secreto-falso-de-prueba",
          BASES_TM: "https://vivo.prueba/tm/,https://sitio.prueba/datos/transporte/",
          NOMBRE_FORMAS: binFormas,
        },
        dataBlobBindings: {
          MUESTRA_POS_1: datos("test/posiciones-muestra-1.pb"),
          MUESTRA_POS_2: datos("test/posiciones-muestra-2.pb"),
          FORMAS_BIN: datos(transporte + binFormas),
          FORMAS_JSON: datos(transporte + "tm-shapes.json"),
        },
      },
    }),
  ],
});
