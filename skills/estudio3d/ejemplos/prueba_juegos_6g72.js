// Prueba todas las combinaciones de piezas, gasolina y presión del turbo y guarda las mejores: node prueba_juegos_6g72.js pruebas.json
'use strict';
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads'), fs = require('fs'), F = require('./fisica_6g72.js');
const LISTO = { rpm: [2500, 4500, 5000, 5500, 6000, 6500, 7000] };
function casos() {
  const L = [], si = (n, i) => !!(n >> i & 1), gas = [91, 93, 100, 105];
  for (const mas of [{}, { motor34: true }, { nitro: true }, { motor34: true, nitro: true }]) for (const octanos of gas) for (let n = 0; n < 16; n++) {
    const b = { ...mas, escape: si(n, 0), levas: si(n, 1), culatas: si(n, 2), polea: si(n, 3) };
    for (const p of [{}, { pistones: true }, { bajos: true }]) {
      if (!p.bajos) for (let k = 0; k < 4; k++) L.push({ octanos, soplo: 41, partes: { ...b, ...p, colectores: si(k, 0), filtro: si(k, 1) } });
      for (const t of ['turbo', 'turbo2']) for (const soplo of t === 'turbo' ? [41, 55, 69, 83] : [41, 55, 69, 83, 103, 124]) L.push({ octanos, soplo, partes: { ...b, ...p, [t]: true } });
    }
  }
  return L;
}
// los que se enseñan en la página: título, piezas, octanos y presión; se afinan chispa y mezcla y se les pide no golpetear y aguantar diez minutos a fondo
const P = (...k) => Object.fromEntries(k.map(x => [x, true])), RESPIRO = ['escape', 'levas', 'culatas'], CUIDA = ['juntas', 'radiador', 'enfriador', 'bancada_arp', 'correa_fuerte', 'proteccion'], AGUANTA = ['bielas', 'embrague2', ...CUIDA];      // sin la polea de aluminio: no lleva la goma que calma el cigüeñal
// los tres primeros se buscaron para eso: los más fuertes sin golpeteo y con margen en todo; FIABLES lo vuelve a exigir en cada pasada
const FIABLES = 3;
const JUEGOS = [
  ['El más fiable sin turbo', P('filtro', 'colectores', 'pistones', ...RESPIRO, ...AGUANTA), 93, 41], ['El más fiable con turbo', P('turbo2', 'bajos', ...RESPIRO, ...AGUANTA), 91, 55], ['El más fiable de 3,3 litros', P('turbo2', 'bajos', 'motor34', ...RESPIRO, ...AGUANTA), 91, 48],
  ['Lo que se atornilla', P('filtro', 'escape', 'colectores'), 91, 41], ['Sin turbo, completo', P('filtro', 'colectores', ...RESPIRO, 'pistones', 'embrague'), 91, 41], ['Sin turbo, de 3,3 litros', P('filtro', 'colectores', ...RESPIRO, 'pistones', 'motor34', 'bielas', 'embrague'), 93, 41], ['Óxido nitroso y E85, motor de fábrica', P('nitro', 'juntas', 'embrague2'), 105, 41], ['Sin turbo, con E85', P('filtro', 'colectores', ...RESPIRO, 'pistones', 'embrague'), 105, 41],
  ['Turbo suave, pistones de fábrica', P('turbo', 'levas', 'embrague2'), 100, 41], ['Turbo suave con E85', P('turbo', 'embrague2'), 105, 41], ['Como el VR-4', P('turbo', 'bajos', 'embrague2'), 91, 69], ['VR-4 que respira mejor', P('turbo', 'bajos', 'embrague2', ...RESPIRO), 91, 69],
  ['Turbos 15G de calle', P('turbo2', 'bajos', 'escape', ...AGUANTA), 91, 83], ['Turbos 15G, todo puesto', P('turbo2', 'bajos', ...RESPIRO, ...AGUANTA), 91, 103], ['Turbos 15G con E85, de pista', P('turbo2', 'bajos', ...RESPIRO, ...AGUANTA), 105, 124], ['De más fuerza abajo: 3,3 litros, 15G y E85', P('turbo2', 'bajos', 'motor34', 'volante', ...RESPIRO, ...AGUANTA), 105, 124], ['El más potente: 15G, E85 y óxido nitroso', P('turbo2', 'bajos', 'nitro', ...RESPIRO, ...AGUANTA), 105, 124]];
const hp = (n, par) => par * n * Math.PI / 30 / 745.7;
function mide(o) {
  // la inyección más chica que alcanza
  const m = new F.Motor(), pobre = () => LISTO.rpm.some(r => { m.w = r * Math.PI / 30; m.colector = F.aFondo(r); return m.lambda > .93 });
  for (const e of [{}, { inyectores: true }, { bomba: true }, { inyectores: true, bomba: true }, { inyectores2: true }, { inyectores2: true, bomba: true }]) { F.ajusta({ ...F.FABRICA(), ...o, partes: { ...o.partes, ...e } }); if (!pobre()) break }
  const r = lee(m); r.pobre = pobre(); return { ...F.ecu, uso: undefined, ...r };
}
function lee(m) { let r = { hp: 0, par: 0, quita: 0 }; for (const n of LISTO.rpm) { const b = m.enBanco(n), h = hp(n, b.par); if (h > r.hp) { r.hp = h; r.rpm = n } r.par = Math.max(r.par, b.par); r.quita = Math.max(r.quita, b.atraso) } return r }
// lo que queda sin margen y si el juego merece llamarse fiable (118 °C: desde ahí el letrero dice «demasiado caliente»)
function juzga({ resiste: r, quita, metal }) {
  const flojo = [['', 'las bielas van al límite', 'las bielas se doblan'][r.biela.nivel], ['', 'el embrague va justo', 'el embrague patina'][r.embrague.nivel]].filter(Boolean);
  return { flojo, caja: Math.round(r.caja.veces * 10) / 10, fiable: !flojo.length && !quita && metal < 118 };
}
function afina(o) {
  F.ajusta({ ...F.FABRICA(), ...o, uso: {} }); const m = new F.Motor(); for (let i = 0; i < 6; i++) m.afina(i); const r = lee(m);
  // aguante: diez minutos a fondo a 6000
  const c = new F.Motor(); Object.assign(c, { fijo: true, tAgua: 85, tMetal: 95, tAceite: 100, tCojinete: 100, presion: 400 }); for (let i = 0; i < 1500; i++) { c.w = 6000 * Math.PI / 30; c.paso(.002, { pedal: 1, llave: true, prisa: 200 }) }
  return { ...o, chispa: F.ecu.chispa, mezcla: F.ecu.mezcla, ...r, resiste: F.resiste(m.curva()), aguanta: !c.gripado && c.junta && c.luz >= 0 && !c.hierve, metal: Math.round(c.tMetal) };
}
if (!isMainThread) { parentPort.on('message', ([i, k, o]) => parentPort.postMessage([i, k === 'mide' ? mide(o) : afina(o)])) } else (async () => {
  const obreros = Array.from({ length: 4 }, () => new Worker(__filename)), reparte = (k, L) => new Promise(ok => { const R = []; let i = 0, faltan = L.length; for (const w of obreros) { w.removeAllListeners('message'); const da = () => i < L.length && w.postMessage([i, k, L[i++]]); w.on('message', ([j, r]) => { R[j] = r; --faltan ? da() : ok(R) }); da() } });
  const hecho = process.argv[2] + '.todas', T = process.argv[3] === 'solo' ? JSON.parse(fs.readFileSync(hecho)) : await reparte('mide', casos()); fs.writeFileSync(hecho, JSON.stringify(T));      // `solo`: sin repetir las casi 10 000
  const J = await reparte('mide', JUEGOS.map(([, partes, octanos, soplo]) => ({ partes, octanos, soplo }))), A = await reparte('afina', J), rgb = x => Math.round(x * 1e4) / 1e4;
  fs.writeFileSync(process.argv[2], JSON.stringify({ probados: T.length, juegos: A.map((a, i) => ({ t: JUEGOS[i][0], partes: Object.keys(a.partes).filter(k => a.partes[k]), octanos: a.octanos, soplo: a.soplo, chispa: a.chispa, mezcla: a.mezcla.map(f => f.map(rgb)), hp: Math.round(a.hp), par: Math.round(a.par), rpm: a.rpm, metal: a.metal, ...juzga(a) })) }));
  let mal = 0; A.forEach((a, i) => { const ok = a.quita < 1.5 && a.aguanta && !a.pobre && (i >= FIABLES || juzga(a).fiable); mal += !ok; console.log(ok ? 'bien' : 'MAL ', JUEGOS[i][0], Math.round(J[i].hp), '->', Math.round(a.hp), 'hp', Math.round(a.par), 'N·m, quita', a.quita.toFixed(1), 'metal', a.metal, Object.keys(a.partes).filter(k => a.partes[k]).join('+')) });
  for (const w of obreros) w.terminate(); process.exitCode = mal ? 1 : 0;
})();
module.exports = { afina, mide, lee };
