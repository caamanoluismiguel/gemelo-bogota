// Escena three compartida por la AR de Android (ar.js, WebXR) y el modo sin cámara (Mac y teléfonos):
// carga el GLB de la zona, pone el sol de sol.js con sombras de three y la sombra de los cerros de
// horizonte.js (un velo sobre el piso y un multiplicador por vértice en las construcciones).
//
// El modelo viene a escala de mesa (metros de la maqueta), centrado en su caja, con lo más bajo en
// y = 0 y el norte en -Z. Nada se escala aquí: la cámara de sombra va en las mismas unidades.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const B = window.Bogotwin;           // sol.js y horizonte.js (scripts clásicos del sitio)
const RAD = Math.PI / 180;
const OSCURO_CERRO = 0.55;           // cuánto oscurece la sombra de un cerro (piso y construcciones)

export function crearEscena(contenedor) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.setClearColor(0x000000, 0);
  contenedor.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const maqueta = new THREE.Group();          // lo que se pone en la mesa (posición y giro)
  maqueta.name = 'maqueta';
  scene.add(maqueta);
  const cielo = new THREE.HemisphereLight(0xf3efe6, 0x77705f, 0.9);
  scene.add(cielo);
  // El sol va dentro de la maqueta: su dirección se calcula en el marco del modelo (norte = -Z),
  // así al girar la maqueta hacia el norte real el sol gira con ella.
  const sol = new THREE.DirectionalLight(0xfff3df, 2.7);
  sol.castShadow = true;
  sol.shadow.mapSize.set(2048, 2048);
  sol.shadow.bias = -0.0004;
  maqueta.add(sol, sol.target);

  // Sombra de contacto: un borde oscuro fijo, apenas más grande que la base, que la asienta en la mesa.
  // No recibe la sombra del sol: el bloque del terreno no echa sombra (los cerros van por el velo), así
  // que las torres del borde dejarían manchas sueltas sobre la mesa.
  const contacto = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  contacto.rotation.x = -Math.PI / 2; contacto.position.y = -0.0005; contacto.name = 'contacto';
  maqueta.add(contacto);

  const estado = { cargado: false, zona: null, base: null, caja: null, sol: null, multiplicador: null, otras: [] };
  let modelo = null, info = null;
  // Cada modelo cargado es una «parte»: la maqueta de siempre (marco = la maqueta) y, en el modo en grupo,
  // las piezas de los demás, cada una en su propio grupo corrido dentro de la maqueta. Cada parte tiene su
  // campo de cerros, su velo y sus construcciones; el sol y su cámara de sombra son uno solo para todas.
  const partes = [];

  function prepararParte(mod, marco, desp) {
    const inf = mod.userData;                   // extras de la escena (generar.mjs)
    const [W, H] = inf.base_m;
    // Un hito suelto (hito.js) trae sus colores y no lleva cerros ni velo.
    if (!inf.cerros) {
      mod.traverse((o) => { if (o.isMesh) { o.castShadow = !o.userData.soloRecibe; o.receiveShadow = true; } });
      const parte = { modelo: mod, info: inf, marco, desp, W, H, campo: null, construcciones: [] };
      partes.push(parte);
      return parte;
    }
    const uVelo = { uVelo: { value: null }, uOscuro: { value: OSCURO_CERRO }, uBase: { value: new THREE.Vector2(W, H) }, uDeMaqueta: { value: new THREE.Matrix4() } };
    // Campo de horizonte de la zona (extras del GLB) en el formato de horizonte.armarCampo.
    const c = inf.cerros, bytes = Uint8Array.from(atob(c.datos), (ch) => ch.charCodeAt(0));
    const nd = c.az.length, tam = c.nx * c.ny, Hh = new Float32Array(nd * tam);
    for (let i = 0; i < Hh.length; i++) Hh[i] = bytes[i] === 255 ? -90 : bytes[i] * c.escala + c.desplazamiento;
    const campo = { nc: c.nx, nf: c.ny, nd, az: c.az, H: Hh };
    const alfaNodos = new Uint8ClampedArray(tam);
    const velo = new THREE.DataTexture(new Uint8Array(tam), c.nx, c.ny, THREE.RedFormat, THREE.UnsignedByteType);
    velo.magFilter = velo.minFilter = THREE.LinearFilter;
    velo.needsUpdate = true;
    uVelo.uVelo.value = velo;
    const construcciones = [];   // { attr (color), u, v (índices fraccionarios en la rejilla) }
    const v = new THREE.Vector3();
    mod.updateMatrixWorld(true);
    const inv = new THREE.Matrix4().copy(mod.matrixWorld).invert();
    mod.traverse((o) => {
      if (!o.isMesh) return;
      const n = o.name || o.parent?.name || '';
      const esTerreno = /terreno/.test(n);
      o.castShadow = !esTerreno;              // los cerros dan sombra por el velo, no por el mapa de sombras
      o.receiveShadow = true;
      if (esTerreno) {
        o.material.onBeforeCompile = (sh) => {
          Object.assign(sh.uniforms, uVelo);
          sh.vertexShader = 'uniform mat4 uDeMaqueta;\nuniform vec2 uBase;\nvarying vec2 vVelo;\n' + sh.vertexShader.replace('#include <project_vertex>',
            '#include <project_vertex>\n\tvec4 enMaqueta = uDeMaqueta * modelMatrix * vec4(transformed, 1.0);\n\tvVelo = vec2(enMaqueta.x / uBase.x + 0.5, enMaqueta.z / uBase.y + 0.5);');
          sh.fragmentShader = 'uniform sampler2D uVelo;\nuniform float uOscuro;\nvarying vec2 vVelo;\n' + sh.fragmentShader.replace('#include <map_fragment>',
            '#include <map_fragment>\n\tdiffuseColor.rgb *= 1.0 - uOscuro * texture2D(uVelo, clamp(vVelo, 0.0, 1.0)).r;');
        };
        o.material.needsUpdate = true;
        o.userData.terreno = true;
        return;
      }
      // Construcciones e hitos: un color por vértice que multiplica (1 al sol, menos a la sombra de un cerro).
      const g = o.geometry, p = g.attributes.position, cnt = p.count;
      const col = new THREE.BufferAttribute(new Float32Array(cnt * 3).fill(1), 3);
      g.setAttribute('color', col);
      o.material.vertexColors = true; o.material.needsUpdate = true;
      const u = new Float32Array(cnt), w = new Float32Array(cnt);
      const m = new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld);
      for (let i = 0; i < cnt; i++) {
        v.fromBufferAttribute(p, i).applyMatrix4(m);
        u[i] = Math.min(Math.max((v.x / W + 0.5) * (c.nx - 1), 0), c.nx - 1);
        w[i] = Math.min(Math.max((v.z / H + 0.5) * (c.ny - 1), 0), c.ny - 1);
      }
      construcciones.push({ attr: col, u, w, nombre: n });
    });
    const parte = { modelo: mod, info: inf, marco, desp, W, H, campo, velo, alfaNodos, uVelo, construcciones };
    partes.push(parte);
    return parte;
  }

  // Cámara de sombra: cubre todas las partes con margen, en metros de la maqueta (la cámara de sombra no
  // hereda escalas; aquí no hay ninguna). Con una sola parte queda centrada en 0, como siempre.
  const centroSombra = new THREE.Vector3();
  function cubrirSombra() {
    let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
    for (const p of partes) {
      x0 = Math.min(x0, p.desp[0] - p.W / 2); x1 = Math.max(x1, p.desp[0] + p.W / 2);
      z0 = Math.min(z0, p.desp[1] - p.H / 2); z1 = Math.max(z1, p.desp[1] + p.H / 2);
    }
    estado.caja = { x0, x1, z0, z1 };
    centroSombra.set((x0 + x1) / 2, 0, (z0 + z1) / 2);
    const r = Math.max(Math.hypot(x1 - x0, z1 - z0) / 2, (info.sombra_m || 0) / 2) * 1.08;
    Object.assign(sol.shadow.camera, { left: -r, right: r, top: r, bottom: -r, near: 0.01, far: 4 * r + 1 });
    sol.shadow.camera.updateProjectionMatrix();
    sol.shadow.normalBias = 0.0006;
    // (con varias piezas la cámara cubre más mesa: el mapa crece para que la sombra no se vuelva gruesa)
    const lado = partes.length > 1 ? 4096 : 2048;
    if (sol.shadow.mapSize.x !== lado) { sol.shadow.mapSize.set(lado, lado); sol.shadow.map?.dispose(); sol.shadow.map = null; }
  }

  const cargar = async (url) => montar((await new GLTFLoader().loadAsync(url)).scene);
  // Pone un modelo ya armado como la maqueta (el del GLB de una zona o el de un hito suelto).
  function montar(escena) {
    modelo = escena;
    info = modelo.userData;
    maqueta.add(modelo);
    const [W, H] = info.base_m;
    estado.base = { ancho: W, fondo: H };
    if (info.redonda) { contacto.geometry.dispose(); contacto.geometry = new THREE.CircleGeometry(0.5, 96); }
    contacto.scale.set(W + 0.012, H + 0.012, 1);
    prepararParte(modelo, maqueta, [0, 0]);
    cubrirSombra();
    estado.cargado = true; estado.zona = info.zona;
    return info;
  }

  // Otra pieza junto a la de siempre (modo en grupo): desp = [este, sur] en metros de la maqueta, desde el
  // centro de la pieza propia. Lleva su propio borde de contacto.
  async function agregar(id, url, desp) {
    if (partes.some((p) => p.id === id)) return;
    const gltf = await new GLTFLoader().loadAsync(url);
    if (partes.some((p) => p.id === id)) return;
    const marco = new THREE.Group(); marco.name = 'otra-' + id; marco.position.set(desp[0], 0, desp[1]);
    const [W, H] = gltf.scene.userData.base_m;
    const ct = contacto.clone(); ct.scale.set(W + 0.012, H + 0.012, 1);
    marco.add(ct, gltf.scene);
    maqueta.add(marco);
    maqueta.updateMatrixWorld(true);
    prepararParte(gltf.scene, marco, desp).id = id;
    cubrirSombra();
    estado.otras = partes.filter((p) => p.id).map((p) => p.id);
    if (estado.sol) ponerSol(estado.sol.ms);
  }
  function quitar(id) {
    const i = partes.findIndex((p) => p.id === id);
    if (i < 0) return;
    const p = partes[i];
    maqueta.remove(p.marco);
    p.marco.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); for (const m of [].concat(o.material)) { m.map?.dispose(); m.dispose(); } } });
    p.velo.dispose();
    partes.splice(i, 1);
    cubrirSombra();
    estado.otras = partes.filter((x) => x.id).map((x) => x.id);
  }

  // Pone el sol de un instante (ms UTC). Devuelve lo que se dibujó.
  function ponerSol(ms) {
    const [lon, lat] = info.centro_lonlat;
    const p = B.sol.posicion(ms, lat, lon);
    const alt = p.altura, az = p.azimut;
    const d = new THREE.Vector3(Math.sin(az * RAD) * Math.cos(alt * RAD), Math.sin(alt * RAD), -Math.cos(az * RAD) * Math.cos(alt * RAD));
    const r = sol.shadow.camera.right;
    sol.position.copy(d).multiplyScalar(2 * r).add(centroSombra);
    sol.target.position.copy(centroSombra);
    const dia = alt > 0;
    sol.visible = dia;
    sol.intensity = dia ? 2.7 * Math.min(1, Math.max(0.25, Math.sin(alt * RAD) * 3)) : 0;
    cielo.intensity = dia ? 0.9 : 0.35;
    // Cerros: alfa por nodo con horizonte.alfas (0 sol pleno, 255 sombra) y el multiplicador, parte por parte.
    let min = 1, bajo = 0, total = 0, r0 = null;
    for (const { campo, alfaNodos, velo, construcciones } of partes) {
    if (!campo) continue;
    const ri = B.horizonte.alfas(campo, p, alfaNodos);
    r0 ??= ri;
    velo.image.data.set(alfaNodos); velo.needsUpdate = true;
    const nx = campo.nc;
    for (const c of construcciones) {
      const a = c.attr.array;
      for (let i = 0; i < c.u.length; i++) {
        const cu = c.u[i], cw = c.w[i];
        const c0 = Math.min(Math.floor(cu), nx - 2), f0 = Math.min(Math.floor(cw), campo.nf - 2), dc = cu - c0, df = cw - f0, k = f0 * nx + c0;
        const al = (alfaNodos[k] * (1 - dc) * (1 - df) + alfaNodos[k + 1] * dc * (1 - df) + alfaNodos[k + nx] * (1 - dc) * df + alfaNodos[k + nx + 1] * dc * df) / 255;
        const mm = dia ? 1 - OSCURO_CERRO * al : 1;
        a[3 * i] = a[3 * i + 1] = a[3 * i + 2] = mm;
        if (mm < min) min = mm;
        if (mm < 0.999) bajo++;
        total++;
      }
      c.attr.needsUpdate = true;
    }
    }
    estado.sol = { ms, altura: alt, azimut: az, alturaGeometrica: p.alturaGeometrica, dir: d.toArray(), nodosEnSombra: r0?.enSombra ?? 0 };
    estado.multiplicador = { min, bajo, total };
    return estado.sol;
  }

  function antesDeDibujar() {
    maqueta.updateMatrixWorld(true);
    for (const p of partes) p.uVelo?.uDeMaqueta.value.copy(p.marco.matrixWorld).invert();
  }

  // Para las pruebas: caja de la base en el mundo, dirección del sol en el mundo, la cámara de sombra
  // y la caja que cubre (en el marco de la maqueta).
  function medir() {
    maqueta.updateMatrixWorld(true);
    let terreno = null;
    modelo?.traverse((o) => { if (o.userData.terreno) terreno = o; });
    const cajaT = terreno ? new THREE.Box3().setFromObject(terreno) : null;
    const tam = cajaT ? cajaT.getSize(new THREE.Vector3()).toArray() : null;
    const ps = sol.getWorldPosition(new THREE.Vector3()), pt = sol.target.getWorldPosition(new THREE.Vector3());
    const cam = sol.shadow.camera;
    return { base: tam, centro: cajaT ? cajaT.getCenter(new THREE.Vector3()).toArray() : null, solMundo: ps.sub(pt).normalize().toArray(),
      sombra: { left: cam.left, right: cam.right, top: cam.top, bottom: cam.bottom, cubre: cam.right >= Math.hypot(estado.base.ancho, estado.base.fondo) / 2 },
      giro: maqueta.rotation.y, posicion: maqueta.position.toArray(), multiplicador: estado.multiplicador };
  }

  return { renderer, scene, maqueta, sol, cargar, montar, agregar, quitar, ponerSol, antesDeDibujar, medir, estado, get info() { return info; }, get modelo() { return modelo; } };
}
