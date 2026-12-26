/**
 * Buses troncales y duales de TransMilenio de hace unos 2 minutos (GET /tm/buses).
 *
 * Un solo Durable Object (BusesVivo, nombre «bogota») es el único que le pide
 * positions.pb a TransMilenio: como mucho una vez por minuto para todo el mundo. Mientras
 * alguien haya pedido buses en los últimos 10 min, una alarma lo despierta cada 60 s; si
 * nadie pidió, deja de sondear y se duerme (ahorra duración, que se comparte con el asistente).
 *
 * Por cada foto: decodifica, deja solo rutas troncales y duales, pega cada bus a la forma de
 * su ruta (el mismo binario que baja el visor) y lo empareja con su foto anterior para dar un
 * par (metro antes, metro ahora, hora antes, hora ahora) con la marca de tiempo DE CADA BUS.
 * Reglas del científico (panel/transmilenio/07): no se empareja si entre las dos marcas del
 * bus pasan más de 95 s, nunca se extrapola, un salto hacia atrás de más de 30 m o a más de
 * 80 km/h no se anima. El bus queda quieto en su última posición medida.
 *
 * Cloudflare saca el objeto de la memoria a los 10 s sin eventos, así que entre una foto y la
 * siguiente siempre se pierde lo que tenía. Por eso la última foto se guarda en su
 * almacenamiento (una fila, se reemplaza cada vez) y se lee al despertar. Dejarlo despierto con un
 * temporizador también serviría, pero gasta unos 11.000 GB-s al día de los 13.000 gratis.
 *
 * Privacidad: vehicle.id no se guarda nunca. Para emparejar se cambia por un número revuelto con
 * una sal al azar (claveBus); ese número y la sal se reemplazan con cada foto y se borran cuando
 * nadie pide buses en 10 min. La placa ni se lee. Nada de esto va a la respuesta: la respuesta
 * nombra cada bus por el índice de su ruta.
 */
import { DurableObject } from "cloudflare:workers";
import { cabecerasCors, origenPermitido } from "./cors";
import { leerFormas, proyectar, type Formas } from "./formas";
import { decodificarPosiciones, type Feed } from "./gtfsrt";
import { leerConfig, type Config } from "./config";
import { error } from "./respuestas";

export const FUENTE_POSICIONES = "https://gtfs.transmilenio.gov.co/positions.pb";
const AGENTE = "Bogotwin/1 (+https://github.com/caamanoluismiguel/gemelo-bogota)";

export const REGLAS = {
  huecoMaxS: 95,
  atrasMaxM: 30,
  velMaxMS: 80 / 3.6,
  edadMaxS: 300,
  distMaxM: 50,
  adelantoMaxS: 60,
  caja: { latMin: 4.4, latMax: 4.9, lonMin: -74.3, lonMax: -73.95 },
} as const;

export const CADA_MS = 60_000;
export const SIN_PEDIDOS_MS = 10 * 60_000;
const FORMAS_VIGENCIA_MS = 6 * 3600_000;
const FORMAS_REINTENTO_MS = 5 * 60_000;
const MAX_BYTES_FUENTE = 8 * 1024 * 1024;
const MAX_BYTES_FORMAS = 4 * 1024 * 1024;
const MAX_BYTES_INDICE = 512 * 1024;
/** Sin ninguna foto todavía, un pedido solo vuelve a intentar pasado este tiempo. */
const FRENO_FRIO_MS = 15_000;
/** Sin formas, cada cuánto se vuelven a pedir (con formas, FORMAS_REINTENTO_MS). */
const FORMAS_REINTENTO_FRIO_MS = 60_000;
/** Retroceso ante fallas que no son 429 (5xx, tiempo agotado, red, archivo roto). */
const ESPERA_FALLA_MIN_MS = 60_000;
const ESPERA_FALLA_MAX_MS = 15 * 60_000;
/** Un encabezado que se aleja más que esto del reloj del Worker no se cree (ms, futuro, roto). */
export const DESFASE_MAX_S = 600;
/** Si lo último guardado tiene más de esto, se acepta un encabezado más viejo (la fuente se reinició). */
const VIEJO_ACEPTA_MS = 10 * 60_000;
const ESPERA_429_MIN_MS = 120_000;
const ESPERA_429_MAX_MS = 30 * 60_000;
/** Cuánto guarda cada isolate la última respuesta antes de volver a preguntarle al objeto. */
const CACHE_ISOLATE_MS = 15_000;

// ── Lógica pura (probada en test/buses.test.ts) ──

export interface Estado {
  ruta: number;
  m0: number;
  t0: number;
  m1: number;
  t1: number;
  /** Quieto porque su última posición nueva llegó más de 95 s después de la anterior. */
  hueco: boolean;
}

export interface Emparejado {
  estados: Map<string, Estado>;
  /** Sin id de vehículo: se muestran quietos, no se pueden emparejar. */
  sueltos: Estado[];
  sinRuta: number;
  descartados: number;
}

const enCaja = (lat: number, lon: number): boolean =>
  lat > REGLAS.caja.latMin && lat < REGLAS.caja.latMax && lon > REGLAS.caja.lonMin && lon < REGLAS.caja.lonMax;

/**
 * Pega cada bus troncal o dual a su forma y lo empareja con su estado anterior.
 * `otras` son las demás rutas del GTFS (zonal, alimentador): se ignoran sin contarlas.
 * Una ruta que no está en ninguna de las dos listas cuenta como «sin ruta».
 */
export function emparejar(feed: Feed, f: Formas, otras: Set<string>, previo: Map<string, Estado>): Emparejado {
  const estados = new Map<string, Estado>();
  const sueltos: Estado[] = [];
  let sinRuta = 0;
  let descartados = 0;
  // Si un id viene dos veces, vale la marca más nueva.
  const ultimos = new Map<string, Feed["vehiculos"][number]>();
  const sinId: Feed["vehiculos"] = [];
  for (const v of feed.vehiculos) {
    const ri = f.porRuta.get(v.ruta);
    if (ri === undefined) {
      if (!otras.has(v.ruta)) sinRuta++;
      continue;
    }
    if (!v.id) {
      sinId.push(v);
      continue;
    }
    const a = ultimos.get(v.id);
    if (!a || v.ts > a.ts) ultimos.set(v.id, v);
  }
  const ajustar = (v: Feed["vehiculos"][number], antes?: Estado): { ruta: number; m: number; ts: number } | null => {
    if (!Number.isFinite(v.lat) || !Number.isFinite(v.lon) || !enCaja(v.lat, v.lon)) return null;
    if (!v.ts || feed.hora - v.ts > REGLAS.edadMaxS || v.ts - feed.hora > REGLAS.adelantoMaxS) return null;
    const ruta = f.porRuta.get(v.ruta)!;
    const cerca = antes && antes.ruta === ruta ? antes.m1 : undefined;
    const p = proyectar(f.formas[f.rutas[ruta]!.forma]!, v.lon, v.lat, cerca, REGLAS.distMaxM);
    if (p.d > REGLAS.distMaxM) return null;
    const m = Math.round(p.m);
    if (m < 0 || m > 65535) return null;
    return { ruta, m, ts: Math.min(v.ts, feed.hora) };
  };
  for (const v of sinId) {
    const a = ajustar(v);
    if (!a) descartados++;
    else sueltos.push({ ruta: a.ruta, m0: a.m, t0: a.ts, m1: a.m, t1: a.ts, hueco: false });
  }
  for (const [id, v] of ultimos) {
    const a = ajustar(v, previo.get(id));
    if (!a) {
      descartados++;
      continue;
    }
    const p = previo.get(id);
    const quieto: Estado = { ruta: a.ruta, m0: a.m, t0: a.ts, m1: a.m, t1: a.ts, hueco: false };
    if (!p || p.ruta !== a.ruta) {
      estados.set(id, quieto);
    } else if (a.ts <= p.t1) {
      // Sin marca nueva del bus (o una vieja que llega tarde): sigue el par de antes.
      estados.set(id, p);
    } else if (a.ts - p.t1 > REGLAS.huecoMaxS) {
      estados.set(id, { ...quieto, hueco: true });
    } else if (a.m < p.m1 - REGLAS.atrasMaxM) {
      estados.set(id, quieto);
    } else {
      const m0 = Math.min(p.m1, a.m);
      const vel = (a.m - m0) / (a.ts - p.t1);
      estados.set(id, vel > REGLAS.velMaxMS ? quieto : { ruta: a.ruta, m0, t0: p.t1, m1: a.m, t1: a.ts, hueco: false });
    }
  }
  return { estados, sueltos, sinRuta, descartados };
}

/**
 * Respuesta binaria, little-endian, en columnas (comprime mejor):
 *   0  «TMB1»
 *   4  u32 hora del encabezado del feed (s)
 *   8  u32 hora del encabezado anterior (s, 0 si no hay)
 *   12 8 B versión de las formas (ASCII)
 *   20 u16 n buses
 *   22 u16 buses con ruta que no está en el GTFS publicado («sin_ruta»)
 *   24 u16 buses troncales o duales descartados (viejos, fuera de Bogotá o lejos de su forma)
 *   26 6 B reservado (ceros)
 *   32 n×u16 ruta (índice en la lista de rutas del binario de formas); van en orden de ruta y de m1
 *      n×u16 m1 como diferencia con el bus anterior de la misma ruta (el primero, tal cual)
 *      n×u16 m1 − m0 (cuánto avanzó; 0 = quieto)
 *      n×u16 e1, segundos de la marca del bus antes de la hora del encabezado
 *      n×u16 e0 − e1 (cuánto duró el par; 0 = quieto)
 *      n×u8  banderas: 1 dual, 2 quieto por hueco de más de 95 s
 *   Las diferencias son números chicos y repetidos: así comprime mejor que con los valores sueltos.
 */
export interface Cabecera {
  hora: number;
  horaPrevia: number;
  version: string;
  sinRuta: number;
  descartados: number;
}

export const CAB_BYTES = 32;

const esU32 = (n: number): boolean => Number.isInteger(n) && n >= 0 && n <= 0xffffffff;

export function codificar(c: Cabecera, buses: Estado[], esDual: (ruta: number) => boolean): Uint8Array {
  if (!esU32(c.hora) || !esU32(c.horaPrevia)) throw new RangeError("hora fuera de rango");
  const lista = [...buses].sort((a, b) => a.ruta - b.ruta || a.m1 - b.m1);
  const n = Math.min(lista.length, 65535);
  const out = new Uint8Array(CAB_BYTES + n * 11);
  const dv = new DataView(out.buffer);
  out.set([0x54, 0x4d, 0x42, 0x31], 0);
  dv.setUint32(4, c.hora, true);
  dv.setUint32(8, c.horaPrevia, true);
  for (let i = 0; i < 8; i++) out[12 + i] = (c.version.charCodeAt(i) || 0x30) & 0x7f;
  dv.setUint16(20, n, true);
  dv.setUint16(22, Math.min(c.sinRuta, 65535), true);
  dv.setUint16(24, Math.min(c.descartados, 65535), true);
  const e = (t: number): number => Math.max(0, Math.min(65535, c.hora - t));
  for (let i = 0; i < n; i++) {
    const b = lista[i]!;
    const antes = i > 0 && lista[i - 1]!.ruta === b.ruta ? lista[i - 1]!.m1 : 0;
    dv.setUint16(CAB_BYTES + 2 * i, b.ruta, true);
    dv.setUint16(CAB_BYTES + 2 * n + 2 * i, b.m1 - antes, true);
    dv.setUint16(CAB_BYTES + 4 * n + 2 * i, b.m1 - b.m0, true);
    dv.setUint16(CAB_BYTES + 6 * n + 2 * i, e(b.t1), true);
    dv.setUint16(CAB_BYTES + 8 * n + 2 * i, e(b.t0) - e(b.t1), true);
    out[CAB_BYTES + 10 * n + i] = (esDual(b.ruta) ? 1 : 0) | (b.hueco ? 2 : 0);
  }
  return out;
}

export interface BusLeido {
  ruta: number;
  m0: number;
  m1: number;
  t0: number;
  t1: number;
  banderas: number;
}

/** Lo inverso de codificar (para pruebas; el visor tiene su propia copia en buses-vivo.js). */
export function decodificar(buf: Uint8Array): Cabecera & { buses: BusLeido[] } {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  if (String.fromCharCode(buf[0]!, buf[1]!, buf[2]!, buf[3]!) !== "TMB1") throw new Error("no es TMB1");
  const hora = dv.getUint32(4, true);
  const n = dv.getUint16(20, true);
  if (buf.length !== CAB_BYTES + 11 * n) throw new Error("largo");
  const buses: BusLeido[] = [];
  for (let i = 0; i < n; i++) {
    const ruta = dv.getUint16(CAB_BYTES + 2 * i, true);
    const antes = i > 0 && buses[i - 1]!.ruta === ruta ? buses[i - 1]!.m1 : 0;
    const m1 = antes + dv.getUint16(CAB_BYTES + 2 * n + 2 * i, true);
    const e1 = dv.getUint16(CAB_BYTES + 6 * n + 2 * i, true);
    buses.push({
      ruta,
      m0: m1 - dv.getUint16(CAB_BYTES + 4 * n + 2 * i, true),
      m1,
      t0: hora - e1 - dv.getUint16(CAB_BYTES + 8 * n + 2 * i, true),
      t1: hora - e1,
      banderas: buf[CAB_BYTES + 10 * n + i]!,
    });
  }
  return {
    hora,
    horaPrevia: dv.getUint32(8, true),
    version: String.fromCharCode(...buf.subarray(12, 20)),
    sinRuta: dv.getUint16(22, true),
    descartados: dv.getUint16(24, true),
    buses,
  };
}

async function gzip(b: Uint8Array): Promise<Uint8Array> {
  const s = new Blob([b]).stream().pipeThrough(new CompressionStream("gzip"));
  return new Uint8Array(await new Response(s).arrayBuffer());
}

async function sha256hex(b: Uint8Array): Promise<string> {
  const h = await crypto.subtle.digest("SHA-256", b);
  return [...new Uint8Array(h)].map((x) => x.toString(16).padStart(2, "0")).join("");
}

/**
 * Clave para emparejar un bus con su foto anterior sin guardar su id: 53 bits revueltos con la sal
 * del objeto (dos mezclas de 32 bits, estilo MurmurHash). No es un resumen criptográfico; lo que
 * protege es que la sal es al azar y se borra con la foto.
 */
export function claveBus(id: string, sal: number): string {
  let a = (0xdeadbeef ^ sal) >>> 0;
  let b = (0x41c6ce57 ^ Math.imul(sal, 0x9e3779b1)) >>> 0;
  for (let i = 0; i < id.length; i++) {
    const c = id.charCodeAt(i);
    a = Math.imul(a ^ c, 2654435761);
    b = Math.imul(b ^ c, 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return (4294967296 * (2097151 & b) + (a >>> 0)).toString(36);
}

/** Espera tras una falla que no es 429: dobla desde 1 min hasta 15 min. */
export function esperaTrasFalla(anterior: number): number {
  return Math.min(ESPERA_FALLA_MAX_MS, Math.max(ESPERA_FALLA_MIN_MS, anterior * 2));
}

/** El encabezado del feed sirve si es un entero en segundos cerca del reloj del Worker. */
export function horaCreible(hora: number, ahoraMs: number): boolean {
  return esU32(hora) && Math.abs(hora - ahoraMs / 1000) <= DESFASE_MAX_S;
}

/** Lee el cuerpo contando bytes y corta apenas pasa de `max` (no confía en content-length). */
export async function leerConTope(r: Response, max: number): Promise<Uint8Array> {
  if (Number(r.headers.get("content-length") ?? 0) > max) {
    await r.body?.cancel();
    throw new Error("muy grande");
  }
  if (!r.body) return new Uint8Array(0);
  const lector = r.body.getReader();
  const partes: Uint8Array[] = [];
  let n = 0;
  for (;;) {
    const { done, value } = await lector.read();
    if (done) break;
    n += value.byteLength;
    if (n > max) {
      await lector.cancel();
      throw new Error("muy grande");
    }
    partes.push(value);
  }
  const out = new Uint8Array(n);
  let o = 0;
  for (const p of partes) {
    out.set(p, o);
    o += p.byteLength;
  }
  return out;
}

/** Día en Bogotá (UTC−5), para el tope diario de refrescos. */
const diaBogota = (ms: number): string => new Date(ms - 5 * 3600_000).toISOString().slice(0, 10);

export function esperaTras429(retryAfter: string | null, anterior: number): number {
  const s = Number(retryAfter);
  const pedida = Number.isFinite(s) && s > 0 ? s * 1000 : 0;
  const doble = anterior ? anterior * 2 : ESPERA_429_MIN_MS;
  return Math.min(ESPERA_429_MAX_MS, Math.max(ESPERA_429_MIN_MS, pedida, doble));
}

// ── Durable Object ──

export interface Paquete {
  cuerpo: Uint8Array;
  gz: Uint8Array;
  /** Hora del encabezado del feed, en segundos. */
  hora: number;
  /** «ok» si el último intento contra la fuente salió bien; «falla» si no. */
  fuente: "ok" | "falla";
}

/** Lo que el objeto necesita recordar entre una foto y la siguiente (fila «foto»). */
interface Guardado {
  sal: number;
  estados: Map<string, Estado>;
  ultimo: { cuerpo: Uint8Array; gz: Uint8Array; hora: number; en: number } | null;
  version: string;
  ultimoIntento: number;
  esperaHasta: number;
  espera: number;
  falla: boolean;
}
/** Los recorridos ya comprobados (fila «formas»), para no bajarlos en cada despertar. */
interface FormasGuardadas {
  version: string;
  bin: Uint8Array;
  otras: string[];
  en: number;
}
/** Una fila de este almacenamiento admite hasta 2 MB; los recorridos pesan unos 16 KB. */
const MAX_BYTES_FILA = 1_500_000;

export class BusesVivo extends DurableObject<Env> {
  private formas: Formas | null = null;
  private version = "";
  private otras = new Set<string>();
  private formasEn = 0;
  private formasIntento = 0;
  private estados = new Map<string, Estado>();
  private ultimo: { cuerpo: Uint8Array; gz: Uint8Array; hora: number; en: number } | null = null;
  private ultimoPedido = 0;
  private ultimoIntento = 0;
  private esperaHasta = 0;
  private espera = 0;
  private falla = false;
  private alarmaPuesta = false;
  private enCurso: Promise<void> | null = null;
  private sal = 0;
  private cargado = false;
  private pedidoGuardado = 0;

  /** Al despertar: vuelve a la foto, los recorridos y las esperas que dejó guardados. */
  private cargar(): void {
    if (this.cargado) return;
    this.cargado = true;
    const kv = this.ctx.storage.kv;
    this.ultimoPedido = this.pedidoGuardado = kv.get<number>("pedido") ?? 0;
    const f = kv.get<FormasGuardadas>("formas");
    if (f) {
      try {
        this.formas = leerFormas(f.bin);
        this.version = f.version;
        this.otras = new Set(f.otras);
        this.formasEn = f.en;
      } catch {
        kv.delete("formas");
      }
    }
    const g = kv.get<Guardado>("foto");
    this.sal = g?.sal ?? crypto.getRandomValues(new Uint32Array(1))[0]!;
    if (!g) return;
    this.ultimoIntento = g.ultimoIntento;
    this.esperaHasta = g.esperaHasta;
    this.espera = g.espera;
    this.falla = g.falla;
    this.ultimo = g.ultimo;
    // Los metros de los pares solo valen con los mismos recorridos.
    if (this.formas && g.version === this.version) this.estados = g.estados;
  }

  private guardar(): void {
    const g: Guardado = {
      sal: this.sal,
      estados: this.estados,
      ultimo: this.ultimo,
      version: this.version,
      ultimoIntento: this.ultimoIntento,
      esperaHasta: this.esperaHasta,
      espera: this.espera,
      falla: this.falla,
    };
    this.ctx.storage.kv.put("foto", g);
  }

  /** Nadie mira: se borra lo que servía para emparejar (la última respuesta ya no sirve). */
  private olvidar(): void {
    this.ctx.storage.kv.delete("foto");
    this.ctx.storage.kv.delete("pedido");
    this.estados = new Map();
    this.ultimo = null;
    this.cargado = false;
  }

  async buses(): Promise<Paquete | null> {
    if (!leerConfig(this.env).busesActivo) return null;
    const ahora = Date.now();
    this.cargar();
    this.ultimoPedido = ahora;
    // La alarma necesita saber si alguien pidió hace poco, aunque el objeto haya dormido. Una
    // escritura por minuto basta.
    if (ahora - this.pedidoGuardado >= CADA_MS || ahora < this.pedidoGuardado) {
      this.pedidoGuardado = ahora;
      this.ctx.storage.kv.put("pedido", ahora);
    }
    if (!this.alarmaPuesta) {
      // Recién despierto no sabe si ya había una: ponerla otra vez la correría.
      if ((await this.ctx.storage.getAlarm()) === null) await this.ctx.storage.setAlarm(ahora + CADA_MS);
      this.alarmaPuesta = true;
    }
    // Con datos, como mucho un intento por minuto; sin ninguno, uno cada 15 s. Los pedidos de
    // en medio reciben lo que haya (o nada) sin tocar la fuente.
    const freno = this.ultimo ? CADA_MS - 5000 : FRENO_FRIO_MS;
    if (ahora - this.ultimoIntento >= freno) await this.refrescar();
    const u = this.ultimo;
    return u ? { cuerpo: u.cuerpo, gz: u.gz, hora: u.hora, fuente: this.falla ? "falla" : "ok" } : null;
  }

  override async alarm(): Promise<void> {
    this.alarmaPuesta = false;
    // Apagado desde las variables, o nadie pidió buses en 10 min: no se vuelve a programar.
    if (!leerConfig(this.env).busesActivo) return;
    this.cargar();
    if (Date.now() - this.ultimoPedido > SIN_PEDIDOS_MS) {
      this.olvidar();
      return;
    }
    await this.refrescar();
    await this.ctx.storage.setAlarm(Date.now() + CADA_MS);
    this.alarmaPuesta = true;
  }

  private refrescar(): Promise<void> {
    if (!this.enCurso) this.enCurso = this.refrescarYa().finally(() => {
      this.enCurso = null;
      this.guardar();
    });
    return this.enCurso;
  }

  /**
   * Cuenta un refresco del día (hora de Bogotá) y dice si todavía cabe en el tope.
   * Va en su propia fila: no se borra cuando el objeto olvida la foto.
   */
  private contarRefresco(ahora: number): boolean {
    const tope = leerConfig(this.env).topeRefrescosDia;
    const dia = diaBogota(ahora);
    const c = this.ctx.storage.kv.get<{ dia: string; n: number }>("refrescos");
    const n = c && c.dia === dia ? c.n : 0;
    if (n >= tope) return false;
    this.ctx.storage.kv.put("refrescos", { dia, n: n + 1 });
    return true;
  }

  private async refrescarYa(): Promise<void> {
    const ahora = Date.now();
    if (ahora < this.esperaHasta) return;
    this.ultimoIntento = ahora;
    if (!this.contarRefresco(ahora)) {
      this.falla = true;
      // Hasta mañana en Bogotá no hay más; se vuelve a mirar cada 15 min por si suben el tope.
      this.esperaHasta = ahora + ESPERA_FALLA_MAX_MS;
      console.warn(JSON.stringify({ evento: "tm_tope_dia" }));
      return;
    }
    try {
      await this.asegurarFormas(ahora);
      const r = await fetch(FUENTE_POSICIONES, {
        headers: { "user-agent": AGENTE, accept: "application/x-protobuf, application/octet-stream" },
        signal: AbortSignal.timeout(15_000),
      });
      if (r.status === 429) {
        await r.body?.cancel();
        this.espera = esperaTras429(r.headers.get("retry-after"), this.espera);
        this.esperaHasta = ahora + this.espera;
        this.falla = true;
        console.warn(JSON.stringify({ evento: "tm_429", espera_s: Math.round(this.espera / 1000) }));
        return;
      }
      if (!r.ok) {
        await r.body?.cancel();
        throw new Error("estado " + r.status);
      }
      const feed = decodificarPosiciones(await leerConTope(r, MAX_BYTES_FUENTE));
      for (const v of feed.vehiculos) if (v.id) v.id = claveBus(v.id, this.sal);
      // Un encabezado en milisegundos, en el futuro o roto congelaría el objeto: es una falla.
      if (!horaCreible(feed.hora, ahora)) throw new Error("hora del encabezado");
      this.espera = 0;
      this.falla = false;
      const u = this.ultimo;
      // Encabezado igual: la fuente no avanzó; no se rehacen los pares.
      if (u && feed.hora === u.hora) return;
      // Más viejo que lo guardado: se ignora, salvo que lo guardado ya tenga más de 10 min
      // (la fuente se reinició o corrigió su reloj). Entonces se empieza de cero, sin pares.
      const reinicio = !!u && feed.hora < u.hora;
      if (reinicio && ahora - u.en < VIEJO_ACEPTA_MS) return;
      if (reinicio) this.estados.clear();
      const f = this.formas!;
      const r2 = emparejar(feed, f, this.otras, this.estados);
      this.estados = r2.estados;
      if (r2.sinRuta > 50 && ahora - this.formasEn > 30 * 60_000) this.formasEn = 0;
      const cuerpo = codificar(
        { hora: feed.hora, horaPrevia: u && !reinicio ? u.hora : 0, version: this.version, sinRuta: r2.sinRuta, descartados: r2.descartados },
        [...r2.estados.values(), ...r2.sueltos],
        (ri) => f.formas[f.rutas[ri]!.forma]!.tipo === 2,
      );
      this.ultimo = { cuerpo, gz: await gzip(cuerpo), hora: feed.hora, en: ahora };
    } catch (e) {
      // 5xx, tiempo agotado, red, archivo roto, hora increíble o sin formas: retroceso que dobla.
      this.falla = true;
      this.espera = esperaTrasFalla(this.espera);
      this.esperaHasta = ahora + this.espera;
      console.warn(
        JSON.stringify({
          evento: "tm_falla",
          tipo: (e as Error)?.name ?? "desconocido",
          msg: String((e as Error)?.message ?? "").slice(0, 80),
          espera_s: Math.round(this.espera / 1000),
        }),
      );
    }
  }

  /** Baja el índice y el binario de formas de la primera base que responda. */
  private async asegurarFormas(ahora: number): Promise<void> {
    if (this.formas && ahora - this.formasEn < FORMAS_VIGENCIA_MS) return;
    // Freno también sin formas: si Pages está caído no se le pregunta en cada pedido.
    const reintento = this.formas ? FORMAS_REINTENTO_MS : FORMAS_REINTENTO_FRIO_MS;
    if (this.formasIntento && ahora - this.formasIntento < reintento) {
      if (this.formas) return;
      throw new Error("sin formas");
    }
    this.formasIntento = ahora;
    const bases = (this.env.BASES_TM ?? "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    for (const base of bases) {
      try {
        const ri = await fetch(base + "tm-shapes.json", { headers: { "user-agent": AGENTE }, signal: AbortSignal.timeout(10_000) });
        if (!ri.ok) {
          await ri.body?.cancel();
          continue;
        }
        const idx = JSON.parse(new TextDecoder().decode(await leerConTope(ri, MAX_BYTES_INDICE))) as {
          version?: string;
          sha256?: string;
          otras_rutas?: unknown;
        };
        if (typeof idx.version !== "string" || !/^[0-9a-f]{8}$/.test(idx.version) || typeof idx.sha256 !== "string") continue;
        const otras = new Set(Array.isArray(idx.otras_rutas) ? idx.otras_rutas.map(String) : []);
        if (idx.version === this.version && this.formas) {
          this.otras = otras;
          this.formasEn = ahora;
          const fila = this.ctx.storage.kv.get<FormasGuardadas>("formas");
          if (fila) this.ctx.storage.kv.put("formas", { ...fila, otras: [...otras], en: ahora });
          return;
        }
        const rb = await fetch(`${base}tm-shapes-${idx.version}.bin`, { headers: { "user-agent": AGENTE }, signal: AbortSignal.timeout(10_000) });
        if (!rb.ok) {
          await rb.body?.cancel();
          continue;
        }
        const bin = await leerConTope(rb, MAX_BYTES_FORMAS);
        if ((await sha256hex(bin)) !== idx.sha256) continue;
        const formas = leerFormas(bin);
        // Todo junto y solo después de comprobar el sha: formas, versión y rutas «otras».
        this.formas = formas;
        this.version = idx.version;
        this.otras = otras;
        this.formasEn = ahora;
        // Con formas nuevas los metros de antes ya no valen: se empieza sin pares.
        this.estados.clear();
        if (bin.byteLength <= MAX_BYTES_FILA) {
          const fila: FormasGuardadas = { version: idx.version, bin, otras: [...otras], en: ahora };
          this.ctx.storage.kv.put("formas", fila);
        }
        return;
      } catch {
        /* sigue con la otra base */
      }
    }
    if (!this.formas) throw new Error("sin formas");
  }
}

// ── Ruta del Worker ──

/** Lo último que respondió el objeto en este isolate, también «nada» (el 503), por 15 s. */
let cacheIsolate: { vence: number; p: Paquete | null } | null = null;

/** Solo para pruebas: olvida la respuesta guardada en este isolate. */
export function olvidarCache(): void {
  cacheIsolate = null;
}

export async function responderBuses(request: Request, env: Env, config: Pick<Config, "origenes" | "busesActivo">): Promise<Response> {
  const origen = origenPermitido(request, config.origenes);
  const cors = cabecerasCors(origen);
  if (!origen) return error("origen", 403, cors);
  if (request.method !== "GET") return error("metodo", 405, { allow: "GET, OPTIONS" });
  // Apagado desde las variables: ni se despierta al objeto.
  if (!config.busesActivo) return error("tmNoDisponible", 503, cors);
  const ahora = Date.now();
  let p: Paquete | null;
  if (cacheIsolate && ahora < cacheIsolate.vence) p = cacheIsolate.p;
  else {
    p = await env.BUSES_VIVO.getByName("bogota").buses();
    cacheIsolate = { vence: ahora + CACHE_ISOLATE_MS, p };
  }
  if (!p) return error("tmNoDisponible", 503, cors);
  const h = new Headers(cors);
  h.set("content-type", "application/octet-stream");
  h.set("cache-control", "public, max-age=15");
  h.set("x-content-type-options", "nosniff");
  h.set("x-tm-ahora", String(Math.floor(ahora / 1000)));
  h.set("x-tm-fuente", p.fuente);
  h.set("access-control-expose-headers", "x-tm-ahora, x-tm-fuente");
  h.append("vary", "Accept-Encoding");
  if (/\bgzip\b/.test(request.headers.get("accept-encoding") ?? "")) {
    h.set("content-encoding", "gzip");
    return new Response(p.gz, { status: 200, headers: h, encodeBody: "manual" });
  }
  return new Response(p.cuerpo, { status: 200, headers: h });
}
