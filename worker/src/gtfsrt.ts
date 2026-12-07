/**
 * Lector mínimo de GTFS Realtime (VehiclePositions), sin dependencias.
 *
 * Solo lee lo que hace falta para mover los buses: la hora del encabezado y, por vehículo,
 * route_id, latitud, longitud, su propia marca de tiempo y vehicle.id. vehicle.id sirve
 * únicamente para emparejar un bus con su foto anterior en la memoria del Durable Object;
 * nunca se guarda ni sale en una respuesta. La placa (vehicle.license_plate), la etiqueta
 * (vehicle.label), el id de la entidad y el trip_id ni siquiera se leen: se saltan sin
 * convertirlos en texto.
 *
 * Campos (gtfs-realtime.proto):
 *   FeedMessage   1 header, 2 entity
 *   FeedHeader    3 timestamp
 *   FeedEntity    4 vehicle (VehiclePosition)
 *   VehiclePosition 1 trip, 2 position, 5 timestamp, 8 vehicle
 *   TripDescriptor  5 route_id
 *   Position        1 latitude (float), 2 longitude (float)
 *   VehicleDescriptor 1 id
 */

export interface Observacion {
  /** vehicle.id: solo en memoria. */
  id: string;
  ruta: string;
  lat: number;
  lon: number;
  /** Marca de tiempo propia del vehículo, en segundos. */
  ts: number;
}

export interface Feed {
  hora: number;
  vehiculos: Observacion[];
}

export class ErrorProtobuf extends Error {}

export function decodificarPosiciones(buf: Uint8Array): Feed {
  const dv = new DataView(buf.buffer, buf.byteOffset, buf.byteLength);
  const td = new TextDecoder();
  let pos = 0;

  const varint = (): number => {
    let r = 0;
    let s = 0;
    let b: number;
    do {
      if (pos >= buf.length || s > 63) throw new ErrorProtobuf("varint");
      b = buf[pos++]!;
      r += (b & 0x7f) * 2 ** s;
      s += 7;
    } while (b & 0x80);
    return r;
  };
  const largo = (): number => {
    const l = varint();
    if (pos + l > buf.length) throw new ErrorProtobuf("largo");
    return l;
  };
  /** Fin del mensaje que empieza aquí (lee el largo primero, luego suma). */
  const hasta = (): number => {
    const l = largo();
    return pos + l;
  };
  const saltar = (tipo: number): void => {
    if (tipo === 0) varint();
    else if (tipo === 1) pos += 8;
    else if (tipo === 2) pos = hasta();
    else if (tipo === 5) pos += 4;
    else throw new ErrorProtobuf("tipo " + tipo);
    if (pos > buf.length) throw new ErrorProtobuf("fin");
  };
  const texto = (): string => {
    const l = largo();
    const s = td.decode(buf.subarray(pos, pos + l));
    pos += l;
    return s;
  };

  let hora = 0;
  const vehiculos: Observacion[] = [];

  while (pos < buf.length) {
    const k = varint();
    const campo = Math.floor(k / 8);
    const tipo = k & 7;
    if (campo === 1 && tipo === 2) {
      const fin = hasta();
      while (pos < fin) {
        const k2 = varint();
        if (k2 >>> 3 === 3 && (k2 & 7) === 0) hora = varint();
        else saltar(k2 & 7);
      }
    } else if (campo === 2 && tipo === 2) {
      const finEnt = hasta();
      while (pos < finEnt) {
        const k2 = varint();
        if (k2 >>> 3 !== 4 || (k2 & 7) !== 2) {
          saltar(k2 & 7);
          continue;
        }
        const finVp = hasta();
        const v: Observacion = { id: "", ruta: "", lat: NaN, lon: NaN, ts: 0 };
        while (pos < finVp) {
          const k3 = varint();
          const c3 = k3 >>> 3;
          const t3 = k3 & 7;
          if (c3 === 1 && t3 === 2) {
            const f4 = hasta();
            while (pos < f4) {
              const k4 = varint();
              if (k4 >>> 3 === 5 && (k4 & 7) === 2) v.ruta = texto();
              else saltar(k4 & 7);
            }
          } else if (c3 === 2 && t3 === 2) {
            const f4 = hasta();
            while (pos < f4) {
              const k4 = varint();
              const c4 = k4 >>> 3;
              if ((c4 === 1 || c4 === 2) && (k4 & 7) === 5) {
                if (pos + 4 > buf.length) throw new ErrorProtobuf("float");
                const x = dv.getFloat32(pos, true);
                pos += 4;
                if (c4 === 1) v.lat = x;
                else v.lon = x;
              } else saltar(k4 & 7);
            }
          } else if (c3 === 5 && t3 === 0) {
            v.ts = varint();
          } else if (c3 === 8 && t3 === 2) {
            const f4 = hasta();
            while (pos < f4) {
              const k4 = varint();
              // Solo el campo 1 (id). label (2) y license_plate (3) se saltan sin leerse.
              if (k4 >>> 3 === 1 && (k4 & 7) === 2) v.id = texto();
              else saltar(k4 & 7);
            }
          } else saltar(t3);
        }
        vehiculos.push(v);
      }
    } else saltar(tipo);
  }
  return { hora, vehiculos };
}
