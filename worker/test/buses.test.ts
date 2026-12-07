import { runDurableObjectAlarm } from "cloudflare:test";
import { env, exports } from "cloudflare:workers";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  BusesVivo,
  CAB_BYTES,
  codificar,
  decodificar,
  emparejar,
  esperaTras429,
  FUENTE_POSICIONES,
  olvidarCache,
  REGLAS,
  type Estado,
} from "../src/buses";
import { KX, KY, leerFormas, proyectar, type Formas } from "../src/formas";
import { decodificarPosiciones, type Feed } from "../src/gtfsrt";

const ORIGEN = "https://caamanoluismiguel.github.io";
const datos = env as unknown as Record<string, ArrayBuffer | string>;
const bytes = (k: string) => new Uint8Array(datos[k] as ArrayBuffer);
// Patrón de placa colombiana. Se arma aquí para que el archivo de pruebas no traiga ninguna.
const PLACA = /[A-Z]{3}\d{3}/;
const placaFalsa = () => ["Q", "W", "Z"].join("") + String(400 + 17);

// ── Ayudas: un protobuf GTFS-RT a mano y unas formas de juguete ──
const varint = (n: number): number[] => {
  const o: number[] = [];
  while (n > 127) {
    o.push((n % 128) | 128);
    n = Math.floor(n / 128);
  }
  o.push(n);
  return o;
};
const llave = (c: number, w: number) => varint(c * 8 + w);
const campo = (c: number, b: number[]) => [...llave(c, 2), ...varint(b.length), ...b];
const texto = (c: number, s: string) => campo(c, [...new TextEncoder().encode(s)]);
const f32 = (c: number, x: number) => {
  const b = new Uint8Array(4);
  new DataView(b.buffer).setFloat32(0, x, true);
  return [...llave(c, 5), ...b];
};
const entero = (c: number, n: number) => [...llave(c, 0), ...varint(n)];

interface VehPrueba {
  id?: string;
  ruta: string;
  lat: number;
  lon: number;
  ts: number;
  placa?: string;
  etiqueta?: string;
}
function pb(hora: number, vs: VehPrueba[]): Uint8Array {
  const out = [...campo(1, [...texto(1, "2.0"), ...entero(3, hora)])];
  vs.forEach((v, i) => {
    const desc = [...(v.id ? texto(1, v.id) : []), ...(v.etiqueta ? texto(2, v.etiqueta) : []), ...(v.placa ? texto(3, v.placa) : [])];
    const vp = [
      ...campo(1, [...texto(1, "viaje-" + i), ...texto(5, v.ruta)]),
      ...campo(2, [...f32(1, v.lat), ...f32(2, v.lon)]),
      ...entero(5, v.ts),
      ...texto(7, "parada"),
      ...campo(8, desc),
      ...entero(9, 3),
    ];
    out.push(...campo(2, [...texto(1, "e" + i), ...campo(4, vp)]));
  });
  return Uint8Array.from(out);
}

// Dos líneas rectas de este a oeste en la latitud 4,65: R1 troncal y D1 dual (más al sur).
const LAT = 4.65;
const LON0 = -74.1;
function binFormas(): Uint8Array {
  const lineas = [
    { tipo: 1, pts: [[LON0, LAT], [LON0 + 0.05, LAT], [LON0 + 0.1, LAT]] },
    { tipo: 2, pts: [[LON0, LAT - 0.01], [LON0 + 0.1, LAT - 0.01]] },
  ];
  const rutas = [
    { id: "R1", nombre: "B10", forma: 0 },
    { id: "D1", nombre: "8-1", forma: 1 },
  ];
  const o: number[] = [..."TMS1"].map((c) => c.charCodeAt(0));
  const u16 = (n: number) => [n & 255, n >> 8];
  const u32 = (n: number) => [n & 255, (n >> 8) & 255, (n >> 16) & 255, n >>> 24];
  const i32 = (n: number) => u32(n >>> 0);
  o.push(...u16(lineas.length), ...u16(50));
  for (const l of lineas) o.push(...u32(l.pts.length));
  for (const l of lineas) o.push(l.tipo);
  while (o.length % 4) o.push(0);
  let px = 0;
  let py = 0;
  for (const l of lineas)
    for (const [lon, lat] of l.pts) {
      const x = Math.round(lon! * 1e5);
      const y = Math.round(lat! * 1e5);
      o.push(...i32(x - px), ...i32(y - py));
      px = x;
      py = y;
    }
  o.push(...u16(rutas.length));
  for (const r of rutas) o.push(...u16(r.forma), r.id.length, ...[...r.id].map((c) => c.charCodeAt(0)), r.nombre.length, ...[...r.nombre].map((c) => c.charCodeAt(0)));
  return Uint8Array.from(o);
}
const F: Formas = leerFormas(binFormas());
// Longitud que queda a `m` metros del inicio de la línea R1.
const lonEn = (m: number) => LON0 + m / KX;
const OTRAS = new Set(["Z1"]);
const H = 1_796_648_000;

function feed(hora: number, vs: VehPrueba[]): Feed {
  return decodificarPosiciones(pb(hora, vs));
}
const R1 = 0;

describe("lector de GTFS Realtime", () => {
  it("lee hora, ruta, posición, marca propia e id, y nunca la placa ni la etiqueta", () => {
    const placa = placaFalsa();
    const f = feed(H, [{ id: "bus-1", ruta: "R1", lat: LAT, lon: lonEn(100), ts: H - 20, placa, etiqueta: "etiqueta-" + placa }]);
    expect(f.hora).toBe(H);
    expect(f.vehiculos).toHaveLength(1);
    const v = f.vehiculos[0]!;
    expect(v).toMatchObject({ id: "bus-1", ruta: "R1", ts: H - 20 });
    expect(v.lat).toBeCloseTo(LAT, 5);
    expect(JSON.stringify(f)).not.toContain(placa);
    expect(JSON.stringify(f)).not.toMatch(PLACA);
  });

  it("rechaza un archivo roto sin colgarse", () => {
    const malo = pb(H, [{ id: "a", ruta: "R1", lat: LAT, lon: lonEn(0), ts: H }]).slice(0, 30);
    expect(() => decodificarPosiciones(malo)).toThrow();
  });

  it("un mensaje anidado que dice medir más que su padre se rechaza, no lee bytes del vecino", () => {
    const vp = [...campo(1, texto(5, "R1")), ...campo(2, [...f32(1, LAT), ...f32(2, lonEn(0))]), ...entero(5, H)];
    // La entidad mide lo justo, pero el vehículo de adentro dice medir 6 bytes más.
    const ent = [...llave(4, 2), ...varint(vp.length + 6), ...vp];
    const resto = campo(1, entero(3, H)); // bytes del vecino: el archivo sí alcanza
    const malo = Uint8Array.from([...campo(2, ent), ...resto, ...resto]);
    expect(() => decodificarPosiciones(malo)).toThrow(/anidado/);
    // Y un campo que termina a mitad de otro tampoco pasa.
    const corto = [...llave(4, 2), ...varint(vp.length - 2), ...vp];
    expect(() => decodificarPosiciones(Uint8Array.from(campo(2, corto)))).toThrow();
  });

  it("una llave enorme no se trunca a 32 bits", () => {
    // Campo 2**29 + 1 con tipo 2: con >>> 3 se confundiría con otro número; aquí se salta.
    const raro = [...varint((2 ** 29 + 1) * 8 + 2), ...varint(3), 1, 2, 3];
    const f = decodificarPosiciones(Uint8Array.from([...raro, ...pb(H, [{ id: "a", ruta: "R1", lat: LAT, lon: lonEn(0), ts: H }])]));
    expect(f.vehiculos).toHaveLength(1);
  });

  it("lee la muestra limpia de hora pico (lunes 7 dic) y mide el tiempo", () => {
    const buf = bytes("MUESTRA_POS_1");
    const t0 = performance.now();
    const f = decodificarPosiciones(buf);
    const ms = performance.now() - t0;
    expect(f.vehiculos.length).toBeGreaterThan(6000);
    expect(f.hora).toBeGreaterThan(1_796_000_000);
    expect(f.vehiculos.every((v) => /^v\d+$/.test(v.id))).toBe(true);
    console.log(`decodificar ${buf.length} B, ${f.vehiculos.length} vehículos: ${ms.toFixed(1)} ms (el reloj de workerd solo avanza con E/S; ver README)`);
  });
});

describe("recorridos", () => {
  it("leen el binario del sitio: 153 formas troncales y duales con su ruta", () => {
    const f = leerFormas(bytes("FORMAS_BIN"));
    expect(f.formas.length).toBeGreaterThan(100);
    expect(f.rutas.length).toBe(f.porRuta.size);
    expect(f.formas.every((x) => x.tipo === 1 || x.tipo === 2)).toBe(true);
    expect(Math.max(...f.formas.map((x) => x.largo))).toBeLessThan(65535);
    const idx = JSON.parse(new TextDecoder().decode(bytes("FORMAS_JSON"))) as { version: string; formas: Array<{ m: number }> };
    expect(String(datos.NOMBRE_FORMAS)).toBe(`tm-shapes-${idx.version}.bin`);
    // Los metros que cuenta el Worker son los mismos que anota el pipeline.
    f.formas.forEach((x, i) => expect(Math.abs(x.largo - idx.formas[i]!.m)).toBeLessThan(1));
  });

  it("un punto sobre la línea cae a 0 m y en su metro", () => {
    const p = proyectar(F.formas[0]!, lonEn(2500), LAT);
    expect(p.d).toBeLessThan(1);
    expect(Math.abs(p.m - 2500)).toBeLessThan(2);
    const lejos = proyectar(F.formas[0]!, lonEn(2500), LAT + 80 / KY);
    expect(Math.abs(lejos.d - 80)).toBeLessThan(1.5);
  });
});

describe("proyectar con ventana", () => {
  it("con el metro anterior da lo mismo que recorrer la forma entera, en todas las formas reales", () => {
    const f = leerFormas(bytes("FORMAS_BIN"));
    let n = 0;
    for (const forma of f.formas) {
      for (let i = 0; i < forma.x.length; i += 7) {
        // Un punto a 10 m al norte del vértice, con el bus visto 300 m antes.
        const lon = forma.x[i]! / KX;
        const lat = (forma.y[i]! + 10) / KY;
        const todo = proyectar(forma, lon, lat);
        const vent = proyectar(forma, lon, lat, Math.max(0, todo.m - 300), 50);
        if (todo.d <= 50) {
          expect(vent.d).toBeCloseTo(todo.d, 3);
          n++;
        }
      }
    }
    expect(n).toBeGreaterThan(500);
  });

  it("si en la ventana no queda cerca, busca en toda la forma", () => {
    const p = proyectar(F.formas[0]!, lonEn(9000), LAT, 100, 50);
    expect(p.d).toBeLessThan(1);
    expect(Math.abs(p.m - 9000)).toBeLessThan(2);
  });
});

describe("emparejar: reglas del científico", () => {
  const paso = (previo: Map<string, Estado>, hora: number, vs: VehPrueba[]) => emparejar(feed(hora, vs), F, OTRAS, previo);
  const en = (m: number, ts: number, id = "a", ruta = "R1"): VehPrueba => ({ id, ruta, lat: LAT, lon: lonEn(m), ts });

  it("primera vez: quieto; segunda: par con la marca de CADA bus, no la del encabezado", () => {
    const a = paso(new Map(), H, [en(1000, H - 30)]);
    expect(a.estados.get("a")).toMatchObject({ m0: 1000, m1: 1000, t0: H - 30, t1: H - 30 });
    const b = paso(a.estados, H + 60, [en(1400, H + 25)]);
    expect(b.estados.get("a")).toMatchObject({ ruta: R1, m0: 1000, t0: H - 30, m1: 1400, t1: H + 25, hueco: false });
  });

  it("hueco de más de 95 s entre dos marcas del bus: no se anima, queda quieto en lo último medido", () => {
    const a = paso(new Map(), H, [en(1000, H)]);
    const b = paso(a.estados, H + 120, [en(1600, H + 96)]);
    expect(b.estados.get("a")).toMatchObject({ m0: 1600, m1: 1600, t0: H + 96, t1: H + 96, hueco: true });
    const c = paso(a.estados, H + 120, [en(1600, H + REGLAS.huecoMaxS)]);
    expect(c.estados.get("a")).toMatchObject({ m0: 1000, m1: 1600, hueco: false });
  });

  it("nunca extrapola: el final del par es siempre la última posición medida", () => {
    let prev = new Map<string, Estado>();
    const medidas = [1000, 1300, 1310, 1800, 2100];
    medidas.forEach((m, i) => {
      const r = paso(prev, H + 60 * i, [en(m, H + 60 * i - 10)]);
      const e = r.estados.get("a")!;
      expect(e.m1).toBe(m);
      expect(e.t1).toBe(H + 60 * i - 10);
      expect(e.t1).toBeLessThanOrEqual(H + 60 * i);
      prev = r.estados;
    });
  });

  it("un salto hacia atrás de más de 30 m no se anima; uno chico queda quieto sin retroceder", () => {
    const a = paso(new Map(), H, [en(1000, H)]);
    expect(paso(a.estados, H + 60, [en(969, H + 60)]).estados.get("a")).toMatchObject({ m0: 969, m1: 969, t0: H + 60 });
    expect(paso(a.estados, H + 60, [en(990, H + 60)]).estados.get("a")).toMatchObject({ m0: 990, m1: 990, t0: H, t1: H + 60 });
  });

  it("más de 80 km/h entre dos marcas no se anima", () => {
    const a = paso(new Map(), H, [en(1000, H)]);
    expect(paso(a.estados, H + 60, [en(1000 + 1400, H + 60)]).estados.get("a")).toMatchObject({ m0: 2400, m1: 2400 });
  });

  it("sin marca nueva del bus sigue el mismo par; si cambia de ruta, empieza quieto", () => {
    const a = paso(new Map(), H, [en(1000, H)]);
    const b = paso(a.estados, H + 60, [en(1300, H + 50)]);
    const c = paso(b.estados, H + 120, [en(1300, H + 50)]);
    expect(c.estados.get("a")).toEqual(b.estados.get("a"));
    const d = paso(b.estados, H + 120, [{ ...en(0, H + 110), ruta: "D1", lat: LAT - 0.01, lon: lonEn(1500) }]);
    expect(d.estados.get("a")).toMatchObject({ m0: d.estados.get("a")!.m1, t0: H + 110 });
  });

  it("cuenta aparte las rutas que no están en el GTFS y descarta viejos, fuera de Bogotá o lejos de su forma", () => {
    const r = paso(new Map(), H, [
      en(100, H, "a"),
      en(100, H, "b", "NO-ESTA"),
      en(100, H, "c", "Z1"),
      en(100, H - REGLAS.edadMaxS - 1, "d"),
      { id: "e", ruta: "R1", lat: 0, lon: 0, ts: H },
      { id: "f", ruta: "R1", lat: LAT + 60 / KY, lon: lonEn(100), ts: H },
    ]);
    expect(r.sinRuta).toBe(1);
    expect(r.descartados).toBe(3);
    expect([...r.estados.keys()]).toEqual(["a"]);
  });

  it("los buses que no estaban en la foto se olvidan (el id no se queda en memoria)", () => {
    const a = paso(new Map(), H, [en(1000, H, "a"), en(2000, H, "b")]);
    const b = paso(a.estados, H + 60, [en(1100, H + 60, "a")]);
    expect([...b.estados.keys()]).toEqual(["a"]);
  });
});

describe("respuesta binaria", () => {
  it("ida y vuelta, en columnas, sin ningún texto del bus", () => {
    const buses: Estado[] = [
      { ruta: 1, m0: 10, t0: H - 80, m1: 90, t1: H - 20, hueco: false },
      { ruta: 0, m0: 500, t0: H - 200, m1: 500, t1: H - 200, hueco: true },
    ];
    const b = codificar({ hora: H, horaPrevia: H - 60, version: "18ec46ec", sinRuta: 7, descartados: 2 }, buses, (r) => r === 1);
    expect(b.length).toBe(CAB_BYTES + 11 * 2);
    const d = decodificar(b);
    expect(d).toMatchObject({ hora: H, horaPrevia: H - 60, version: "18ec46ec", sinRuta: 7, descartados: 2 });
    expect(d.buses).toEqual([
      { ruta: 0, m0: 500, m1: 500, t0: H - 200, t1: H - 200, banderas: 2 },
      { ruta: 1, m0: 10, m1: 90, t0: H - 80, t1: H - 20, banderas: 1 },
    ]);
  });

  it("con dos fotos reales: pares, peso y ni placas ni ids en la respuesta", async () => {
    const f = leerFormas(bytes("FORMAS_BIN"));
    const idx = JSON.parse(new TextDecoder().decode(bytes("FORMAS_JSON"))) as { version: string; otras_rutas: string[] };
    const otras = new Set(idx.otras_rutas);
    const f1 = decodificarPosiciones(bytes("MUESTRA_POS_1"));
    const f2 = decodificarPosiciones(bytes("MUESTRA_POS_2"));
    const a = emparejar(f1, f, otras, new Map());
    const t0 = performance.now();
    const b = emparejar(f2, f, otras, a.estados);
    const ms = performance.now() - t0;
    const lista = [...b.estados.values(), ...b.sueltos];
    const cuerpo = codificar({ hora: f2.hora, horaPrevia: f1.hora, version: idx.version, sinRuta: b.sinRuta, descartados: b.descartados }, lista, (r) => f.formas[f.rutas[r]!.forma]!.tipo === 2);
    const gz = new Uint8Array(await new Response(new Blob([cuerpo]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer());
    const animados = lista.filter((x) => x.t1 > x.t0).length;
    console.log(
      `foto 2: ${lista.length} buses troncales y duales, ${animados} con par, sin_ruta ${b.sinRuta}, descartados ${b.descartados}; ` +
        `respuesta ${cuerpo.length} B, gzip ${gz.length} B; emparejar ${ms.toFixed(1)} ms`,
    );
    expect(lista.length).toBeGreaterThan(1000);
    expect(animados / lista.length).toBeGreaterThan(0.5);
    expect(b.sinRuta).toBeGreaterThan(0);
    expect(gz.length).toBeLessThan(14_000);
    const comoTexto = new TextDecoder("latin1").decode(cuerpo);
    expect(comoTexto).not.toMatch(PLACA);
    expect(comoTexto).not.toMatch(/v\d{2,}/);
    // Ningún par retrocede ni pasa de 95 s ni de 80 km/h, y ninguno termina después del encabezado.
    for (const x of lista) {
      expect(x.m1).toBeGreaterThanOrEqual(x.m0);
      expect(x.t1 - x.t0).toBeLessThanOrEqual(REGLAS.huecoMaxS);
      if (x.t1 > x.t0) expect((x.m1 - x.m0) / (x.t1 - x.t0)).toBeLessThanOrEqual(REGLAS.velMaxMS);
      expect(x.t1).toBeLessThanOrEqual(f2.hora);
    }
  });

  it("espera tras un 429: respeta Retry-After y dobla sin pasar de 30 min", () => {
    expect(esperaTras429("300", 0)).toBe(300_000);
    expect(esperaTras429(null, 0)).toBe(120_000);
    expect(esperaTras429(null, 120_000)).toBe(240_000);
    expect(esperaTras429(null, 29 * 60_000)).toBe(30 * 60_000);
  });
});

// ── La ruta del Worker y el Durable Object, con la fuente simulada ──
interface Sim {
  pedidosFuente: number;
  pedidosFormas: number;
  fuente: () => Response;
}
let sim: Sim;
let foto = 1;

beforeEach(() => {
  olvidarCache();
  foto = 1;
  sim = {
    pedidosFuente: 0,
    pedidosFormas: 0,
    fuente: () => new Response(bytes(foto === 1 ? "MUESTRA_POS_1" : "MUESTRA_POS_2")),
  };
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const req = new Request(input as RequestInfo, init as RequestInit);
    const url = req.url;
    if (url === FUENTE_POSICIONES) {
      sim.pedidosFuente++;
      return sim.fuente();
    }
    if (url.startsWith("https://vivo.prueba/")) return new Response("no", { status: 404 });
    if (url === "https://sitio.prueba/datos/transporte/tm-shapes.json") {
      sim.pedidosFormas++;
      return new Response(bytes("FORMAS_JSON"));
    }
    if (url === `https://sitio.prueba/datos/transporte/${String(datos.NOMBRE_FORMAS)}`) return new Response(bytes("FORMAS_BIN"));
    throw new Error(`fetch inesperado a ${url}`);
  });
});
afterEach(() => {
  vi.restoreAllMocks();
});

const pedir = (h: Record<string, string> = { origin: ORIGEN, "accept-encoding": "gzip" }) =>
  exports.default.fetch("https://asistente.prueba/tm/buses", { headers: h });

describe("GET /tm/buses", () => {
  it("solo para el origen del sitio", async () => {
    const r = await pedir({});
    expect(r.status).toBe(403);
    expect(r.headers.get("access-control-allow-origin")).toBeNull();
    const r2 = await pedir({ origin: "https://otro.ejemplo" });
    expect(r2.status).toBe(403);
    expect(sim.pedidosFuente).toBe(0);
  });

  it("sin ningún dato y con la fuente caída: 503 claro, nunca inventa", async () => {
    sim.fuente = () => new Response("caída", { status: 500 });
    const r = await pedir();
    expect(r.status).toBe(503);
    expect(r.headers.get("access-control-allow-origin")).toBe(ORIGEN);
    expect(((await r.json()) as { mensaje: string }).mensaje).toBe("Buses no disponibles por ahora.");
  });

  it("responde el binario con CORS, caché corta y la versión de las formas", async () => {
    const r = await pedir();
    expect(r.status).toBe(200);
    expect(r.headers.get("access-control-allow-origin")).toBe(ORIGEN);
    expect(r.headers.get("cache-control")).toMatch(/max-age=(\d|[1-5]\d)\b/);
    expect(r.headers.get("x-tm-fuente")).toBe("ok");
    expect(r.headers.get("access-control-expose-headers")).toContain("x-tm-ahora");
    const cuerpo = new Uint8Array(await r.arrayBuffer());
    const d = decodificar(cuerpo);
    const idx = JSON.parse(new TextDecoder().decode(bytes("FORMAS_JSON"))) as { version: string };
    expect(d.version).toBe(idx.version);
    expect(d.buses.length).toBeGreaterThan(1000);
    expect(new TextDecoder("latin1").decode(cuerpo)).not.toMatch(PLACA);
    // Un segundo pedido inmediato no vuelve a tocar la fuente.
    olvidarCache();
    await pedir();
    expect(sim.pedidosFuente).toBe(1);
  });

  it("si la fuente responde 429, espera y sirve lo último que tenía, marcado", async () => {
    const id = env.BUSES_VIVO.idFromName("prueba-429");
    const obj = env.BUSES_VIVO.get(id);
    const p1 = await obj.buses();
    expect(p1?.fuente).toBe("ok");
    sim.fuente = () => new Response("calma", { status: 429, headers: { "retry-after": "600" } });
    // La alarma intenta, recibe 429 y queda en espera.
    vi.setSystemTime(Date.now() + 61_000);
    await runDurableObjectAlarm(obj);
    const antes = sim.pedidosFuente;
    const p2 = await obj.buses();
    expect(p2?.fuente).toBe("falla");
    expect(p2?.hora).toBe(p1?.hora);
    await runDurableObjectAlarm(obj);
    expect(sim.pedidosFuente).toBe(antes);
    vi.useRealTimers();
  });

  it("encabezado igual: no rehace los pares; encabezado nuevo: empareja", async () => {
    const obj = env.BUSES_VIVO.get(env.BUSES_VIVO.idFromName("prueba-pares"));
    const a = await obj.buses();
    vi.setSystemTime(Date.now() + 61_000);
    await runDurableObjectAlarm(obj);
    const b = await obj.buses();
    expect(b?.cuerpo).toEqual(a?.cuerpo);
    foto = 2;
    vi.setSystemTime(Date.now() + 61_000);
    await runDurableObjectAlarm(obj);
    const c = await obj.buses();
    const d = decodificar(c!.cuerpo);
    expect(d.horaPrevia).toBe(decodificar(a!.cuerpo).hora);
    expect(d.buses.filter((x) => x.t1 > x.t0).length).toBeGreaterThan(500);
    vi.useRealTimers();
  });

  it("si nadie pide buses en 10 min, la alarma no se vuelve a programar", async () => {
    const obj = env.BUSES_VIVO.get(env.BUSES_VIVO.idFromName("prueba-dormir"));
    await obj.buses();
    vi.setSystemTime(Date.now() + 11 * 60_000);
    const n = sim.pedidosFuente;
    expect(await runDurableObjectAlarm(obj)).toBe(true);
    expect(sim.pedidosFuente).toBe(n);
    // Ya no queda alarma.
    expect(await runDurableObjectAlarm(obj)).toBe(false);
    vi.useRealTimers();
  });
});

void BusesVivo;
