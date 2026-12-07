// vitest.config.ts corre en Node y lee las muestras del disco. El proyecto no trae los tipos
// de Node (todo lo demás corre en workerd), así que aquí van solo las dos funciones que usa.
declare module "node:fs" {
  export function readdirSync(ruta: string): string[];
  export function readFileSync(ruta: string): Uint8Array<ArrayBuffer>;
}
