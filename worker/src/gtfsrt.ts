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
  /**
   * Fin del mensaje anidado que empieza aquí: lee el largo y comprueba que no se pase del
   * mensaje que lo contiene (un largo mentiroso no puede leer bytes del vecino).
   */
  const sub = (finPadre: number): number => {
    const l = largo();
    if (pos + l > finPadre) throw new ErrorProtobuf("anidado");
    return pos + l;
  };
  /** Al salir de un mensaje anidado hay que estar justo en su final. */
  const cerrar = (fin: number): void => {
    if (pos !== fin) throw new ErrorProtobuf("desborde");
  };
  // Número de campo y tipo sin operadores de 32 bits: una llave enorme no se trunca.
  const campoDe = (k: number): number => Math.floor(k / 8);
  const tipoDe = (k: number): number => k % 8;
  const saltar = (tipo: number, fin: number): void => {
    if (tipo === 0) varint();
    else if (tipo === 1) pos += 8;
    else if (tipo === 2) pos = sub(fin);
    else if (tipo === 5) pos += 4;
    else throw new ErrorProtobuf("tipo " + tipo);
    if (pos > fin) throw new ErrorProtobuf("fin");
  };
  const texto = (fin: number): string => {
    const f = sub(fin);
    const s = td.decode(buf.subarray(pos, f));
    pos = f;
    return s;
  };

  let hora = 0;
  const vehiculos: Observacion[] = [];
  const total = buf.length;

  while (pos < total) {
    const k = varint();
    const campo = campoDe(k);
    const tipo = tipoDe(k);
    if (campo === 1 && tipo === 2) {
      const fin = sub(total);
      while (pos < fin) {
        const k2 = varint();
        if (campoDe(k2) === 3 && tipoDe(k2) === 0) hora = varint();
        else saltar(tipoDe(k2), fin);
      }
      cerrar(fin);
    } else if (campo === 2 && tipo === 2) {
      const finEnt = sub(total);
      while (pos < finEnt) {
        const k2 = varint();
        if (campoDe(k2) !== 4 || tipoDe(k2) !== 2) {
          saltar(tipoDe(k2), finEnt);
          continue;
        }
        const finVp = sub(finEnt);
        const v: Observacion = { id: "", ruta: "", lat: NaN, lon: NaN, ts: 0 };
        while (pos < finVp) {
          const k3 = varint();
          const c3 = campoDe(k3);
          const t3 = tipoDe(k3);
          if (c3 === 1 && t3 === 2) {
            const f4 = sub(finVp);
            while (pos < f4) {
              const k4 = varint();
              if (campoDe(k4) === 5 && tipoDe(k4) === 2) v.ruta = texto(f4);
              else saltar(tipoDe(k4), f4);
            }
            cerrar(f4);
          } else if (c3 === 2 && t3 === 2) {
            const f4 = sub(finVp);
            while (pos < f4) {
              const k4 = varint();
              const c4 = campoDe(k4);
              if ((c4 === 1 || c4 === 2) && tipoDe(k4) === 5) {
                if (pos + 4 > f4) throw new ErrorProtobuf("float");
                const x = dv.getFloat32(pos, true);
                pos += 4;
                if (c4 === 1) v.lat = x;
                else v.lon = x;
              } else saltar(tipoDe(k4), f4);
            }
            cerrar(f4);
          } else if (c3 === 5 && t3 === 0) {
            v.ts = varint();
          } else if (c3 === 8 && t3 === 2) {
            const f4 = sub(finVp);
            while (pos < f4) {
              const k4 = varint();
              // Solo el campo 1 (id). label (2) y license_plate (3) se saltan sin leerse.
              if (campoDe(k4) === 1 && tipoDe(k4) === 2) v.id = texto(f4);
              else saltar(tipoDe(k4), f4);
            }
            cerrar(f4);
          } else saltar(t3, finVp);
        }
        cerrar(finVp);
        vehiculos.push(v);
      }
      cerrar(finEnt);
    } else saltar(tipo, total);
  }
  return { hora, vehiculos };
}
