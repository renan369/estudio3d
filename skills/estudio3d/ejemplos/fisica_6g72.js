// Física del 6G72 DOHC sin turbo: par de los gases, mecanismo, calor, aceite y avería. La usa pagina_6g72.html; se comprueba con `node prueba_fisica_6g72.js`.
// De fábrica (manual): diámetro, carrera, biela, compresión 10, ralentí 700, termostato 76,5-90, tapón 75-105 kPa, luz del pistón 0,01-0,04, planitud límite 0,2, 8,0 l de agua y 4,3 de aceite.
// Ajustado a 278 N·m a 4500 y 165 kW a 6000. Estimado: reparto del calor, masas térmicas, rigidez de la falda y todo lo que lleve «est.».
(function (raiz) {
'use strict';
const R = Math.PI / 180, RAD = Math.PI / 30;
const DIAM = .0911, BIELA = .141, AREA = Math.PI / 4 * DIAM ** 2;
let RADIO = .038, VCIL = AREA * 2 * RADIO, VTOT = 6 * VCIL;      // cambian con el cigüeñal de 84 mm (motor34)
const AIRE = 287, TAIRE = 298, ATM = 101.3e3, GAMMA = 1.3, PCI = 44e6, MEZCLA = 14.7;
const ALIGERA = .046;                                // lo que quita el volante de aluminio de 3,8 kg, medido en el modelo
const I0 = .17, MALT = .66;                       // kg·m² del cigüeñal, volante y poleas, y kg que suben y bajan por cilindro: medidos en el modelo (la prensa, est. en 0,05)
const FRENO = 263 / 628.3 ** 2;                    // carga de carretera: con el pedal a fondo se queda en 6000
const GUIA = 22e-6, HIERRO = 11e-6;                // dilatación del aluminio y del hierro, por °C
const suave = (x, a, b) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x) };
const entre = (x, p) => { let i = 1; while (i < p.length - 1 && x > p[i][0]) i++; const [a, u] = p[i - 1], [b, v] = p[i]; return u + (v - u) * Math.min(1, Math.max(0, (x - a) / (b - a))) };
const LLENADO = [[0, .6], [700, .72], [2500, .955], [4500, 1.13], [6000, 1.147], [7500, .8]];      // llenado de los cilindros según las vueltas, con el aire a 330 K; ajustado a los dos datos de fábrica
const RINDE = .84;                                 // parte del calor de la gasolina que llega al gas; el resto pasa a las paredes o no se quema
// Grados desde el PMS de encendido en que abren y cierran las válvulas (11E-13), alzada (Stealth316) y diámetro de cabeza de las dos de cada lado, medido en el modelo
const VALVULA = { escape: { abre: 132, cierra: 375, d: .0305 }, admision: { abre: 344, cierra: 595, d: .035 } }, ALZADA = 8.94e-3;
// Avance de la chispa: 5° de arranque y unos 15° al ralentí, del manual (11-9), que a 2000 vueltas sin carga pide de 30 a 50° (13A-159).
// SUELTO: fila de poca carga de una ECU de fábrica, la del 3000GT VR4 de 1995, con turbo (Stealth316); la del motor sin turbo no aparece, pero esa fila cumple su manual. A fondo, est.
const SUELTO = [[1000, 15], [1250, 20], [1500, 26], [1750, 29], [2000, 31], [2500, 33], [3000, 34], [4000, 36], [5000, 38], [6000, 40], [7000, 42], [7500, 43]];
const avance = (rpm, carga) => { if (rpm < 350) return 5; const fondo = 15 + 12 * suave(rpm, 800, 3500) - 12 * Math.max(0, carga - 1);      // con turbo, algo menos (est., para dar con 8 de compresión lo que el VR-4)
  return fondo + Math.max(0, entre(rpm, SUELTO) - fondo) * (1 - suave(carga, .3, 1)) };
// ---------- la ECU programable: lo que se le puede cambiar ----------
// Dos mapas de vueltas por carga con lo que se suma a los de fábrica (grados de chispa y lambda), corte, ralentí y octanos de bomba (AKI). A cero, el motor es el de fábrica.
// `uso`: kilómetros de cada pieza de mantenimiento desde que se cambió. TOCA: cada cuánto se cambia (manual 00-43; correa, 60 000 millas del plan corriente; filtro de gasolina y anticongelante, est.)
const TOCA = { bujias: 96e3, cables: 96e3, aire: 48e3, gasolina: 96e3, aceite: 12e3, agua: 48e3, correa: 96e3 };
const EJE = { rpm: [800, 1500, 2500, 3500, 4500, 6000], carga: [.3, .5, .75, 1, 1.3, 1.6] }, nada = () => EJE.carga.map(() => EJE.rpm.map(() => 0));
// Piezas de potencia: cuánto aire más deja entrar cada una según las vueltas. Colectores largos y escape libre, ajustados a los 10 y 20 hp en las ruedas que midió 3SX; filtro, al hp que cuenta la guía de 3SGTO; levas y culatas, est.
const RESPIRA = { filtro: [[3000, 1], [6000, 1.006]], colectores: [[2500, 1], [4500, 1.02], [6000, 1.04], [7500, 1.07]], escape: [[2500, 1], [4500, 1.015], [6000, 1.03], [7500, 1.07]], culatas: [[2500, 1], [4500, 1.01], [6000, 1.025], [7500, 1.05]], levas: [[1000, .92], [2500, .96], [4500, 1], [6000, 1.04], [7000, 1.11], [7500, 1.17]] };
// CHOCAN: las que no caben juntas; el turbo usa los colectores de fábrica y trae sus filtros
const PARTES = [...Object.keys(RESPIRA), 'pistones', 'polea', 'inyectores', 'turbo', 'bajos', 'turbo2', 'inyectores2', 'bomba', 'nitro', 'motor34', 'bielas', 'juntas', 'volante', 'radiador', 'enfriador', 'embrague', 'embrague2', 'bancada_arp', 'correa_fuerte', 'proteccion', 'acelerador'], lleva = k => ecu.partes[k], sopla2 = () => lleva('turbo') || lleva('turbo2');
const CHOCAN = { turbo: ['colectores', 'filtro', 'turbo2'], turbo2: ['colectores', 'filtro', 'turbo'], colectores: ['turbo', 'turbo2'], filtro: ['turbo', 'turbo2'], bajos: ['pistones'], pistones: ['bajos'], inyectores: ['inyectores2'], inyectores2: ['inyectores'], embrague: ['embrague2'], embrague2: ['embrague'] };
// Óxido nitroso, juego de 75 hp con su propia gasolina: calor (W) que añade a fondo por encima de 3000 vueltas, para dar esos 75 hp al freno (est.)
const nitro = (rpm, carga) => lleva('nitro') ? 132e3 * suave(carga, .85, .97) * suave(rpm, 2400, 3000) : 0;
// ---------- turbo: dos TD04-09B, los de fábrica del 3000GT VR-4, con intercambiador de aire ----------
// Stealth316: cada uno mueve como mucho unos 250 pies cúbicos por minuto (0,28 kg/s los dos). Rendimiento 0,68, intercambiador 0,7 y arranque de la turbina, est.
// turbo2, dos TD04-15G: el vendedor (Kinugawa) los da para 450 a 500 hp; de ahí sale el caudal de 0,40. Llegan más tarde a la presión (est.)
const TOPE_TURBO = () => lleva('turbo2') ? .40 : .28, calienta = carga => sopla2() && carga > 1 ? .3 * TAIRE * ((1.03 * carga) ** .286 - 1) / (lleva('turbo2') ? .72 : .68) : 0;      // °C de más al llegar a los cilindros
// presión de más (Pa) que pueden dar con ese caudal de escape, hasta la que pide la ECU y hasta donde se ahogan
const sopla_ = (rpm, traga) => sopla2() ? Math.max(0, Math.min(ecu.soplo * 1e3, 130e3 * (lleva('turbo2') ? suave(traga, .045, .15) : suave(traga, .035, .11)), TOPE_TURBO() * 120 * AIRE * 330 / (llenado(rpm, 1.4) * VTOT * Math.max(rpm, 300)) - ATM)) : 0;
const FABRICA = () => ({ partes: Object.fromEntries(PARTES.map(k => [k, false])), chispa: nada(), mezcla: nada(), corte: 7300, ralenti: 700, octanos: 91, soplo: 41, vic: 0, uso: Object.fromEntries(Object.keys(TOCA).map(k => [k, 0])) });
let ecu = FABRICA(), version = 0;
const vieja = k => Math.min(3, ecu.uso[k] / TOCA[k]);                                                   // 0 nueva, 1 le toca cambio, 3 abandonada
// Parte de las explosiones que no prenden: la chispa necesita más voltaje con la bujía abierta, el cable gastado y mucha carga (est.)
const fallos = carga => .25 * suave(.1 * vieja('bujias') + .09 * vieja('cables') + .45 * Math.min(carga, 1) + .06 * Math.max(0, carga - 1), .5, 1);      // el turbo lleva bujías más cerradas
// presión de gasolina que queda tras un filtro tapado, de 0 a 1 (est.)
const pasaGas = (rpm, carga) => Math.sqrt(1 - .04 * vieja('gasolina') ** 2 * Math.min(1, rpm * carga / 6000) ** 2);
// Admisión variable: LLENADO es el motor de fábrica, que abre la válvula a 5000 (manual 13A). Trabada en un sitio, pierde aire en el otro lado (cuánto, est.)
const VIC = [[[0, 1], [1, 1]], [[0, 1], [5000, 1], [6000, .92], [7500, .88]], [[0, 1], [1000, .99], [2500, .92], [4000, .94], [5000, 1]]];
// E85: se pone como 105 octanos. Enfría el aire al evaporarse (3 % más de aire y 20 K menos, est.) y pide 1,42 veces más litros (mezcla justa 9,8 frente a 14,7 y 0,78 kg/l frente a 0,74)
const alcohol = () => ecu.octanos >= 105;
const llenado = (rpm, carga = 1) => (alcohol() ? 1.03 : 1) * 330 / (330 + calienta(carga)) * Object.keys(RESPIRA).reduce((s, k) => lleva(k) ? s * entre(rpm, RESPIRA[k]) : s, entre(rpm * (1 + RADIO / .038) / 2, LLENADO) * entre(rpm, VIC[ecu.vic])), vicAbierta = rpm => ecu.vic === 2 || !ecu.vic && rpm >= 5000;
// lo que la ECU suma al ralentí con el motor frío: centro de los rangos del manual (13A, dato 22), 1400 a -20 °C hasta 700 a 80
const enFrio = t => entre(t, [[-20, 700], [0, 650], [20, 500], [40, 350], [80, 0]]);
const LIMITE = { chispa: [-10, 45], lambda: [.65, 1.3], corte: [3000, 7500], ralenti: [600, 1100], octanos: [85, 105], soplo: [20, 124] }, tope = (x, [a, b]) => Math.min(b, Math.max(a, x));
function suma(m, rpm, carga) {                      // lo que añade el mapa en ese punto, interpolado entre sus casillas
  const donde = (v, L) => { let i = 0; while (i < L.length - 2 && v > L[i + 1]) i++; return [i, tope((v - L[i]) / (L[i + 1] - L[i]), [0, 1])] }, [i, u] = donde(rpm, EJE.rpm), [j, v] = donde(carga, EJE.carga);
  return (m[j][i] * (1 - u) + m[j][i + 1] * u) * (1 - v) + (m[j + 1][i] * (1 - u) + m[j + 1][i + 1] * u) * v;
}
const pide = (rpm, carga) => rpm < 350 ? 5 : tope(avance(rpm, carga) + suma(ecu.chispa, rpm, carga), LIMITE.chispa);
const lambda0 = carga => 1 - .15 * suave(carga, .6, .95) - .07 * suave(carga, 1, 1.4);                                              // fábrica: 14,7 a media carga y 12,5 a fondo (est.)
const aireCil = (rpm, carga) => llenado(rpm, carga) * carga * ATM * VCIL / (AIRE * 330);                 // kg de aire que entran en un cilindro por ciclo
const inyecta = () => (lleva('inyectores2') ? 1000e-6 : lleva('inyectores') ? 360e-6 : 210e-6) * 740 / 60e3 / (alcohol() ? 1.42 : 1), MUERTO = .8;                 // kg por ms: 210 cm³/min el de fábrica y 360 el del turbo (Stealth316); ms que tarda en abrir, ajustado a los tiempos del manual (13A-159)
// lo que pide el mapa; pero abierto todo el ciclo el inyector no da más, y la mezcla se queda pobre
// con poca carga la sonda corrige un filtro tapado; a fondo, no
const lambda = (rpm, carga) => Math.max(tope(lambda0(carga) + suma(ecu.mezcla, rpm, carga), LIMITE.lambda) / (1 - (1 - pasaGas(rpm, carga)) * suave(carga, .5, .7)), aireCil(rpm, carga) / MEZCLA / (inyecta() * pasaGas(rpm, carga) * Math.max(1, 120e3 / Math.max(rpm, 60) - MUERTO)), aireCil(rpm, carga) * rpm / 20 / MEZCLA / Math.max(1e-3, bombea() - nitro(rpm, carga) / PCI));
// con más carrera, las mismas culatas se llenan un poco antes: la mitad de la carrera de más (est.)
// la bomba también tiene un tope, en kg/s: la de fábrica, 140 litros por hora (est.; la del VR-4 da unos 180); la Walbro F90000267, 400: las tiendas dan 420 a 3 bar y 330 a 5 con 12 V, y aquí trabaja a unos 3,8 bar con algo más de voltaje
const bombea = () => (lleva('bomba') ? 400 : 140) * .74 / 3600 / (alcohol() ? 1.42 : 1);
const FUERZA = [[.65, .86], [.75, .95], [.82, .985], [.88, 1], [1, .965], [1.1, .9], [1.2, .78], [1.3, .5]];      // trabajo según la mezcla con el mismo aire (forma de Heywood, est.): da más algo rica y falla muy pobre
// Golpeteo: integral de Livengood-Wu con el retardo de Douglas y Eyzat, 17,68·(ON/100)^3,402·p^-1,7·e^(3800/T) ms; si llega a 1 antes de que se queme el 85 %, el gas que falta estalla solo.
// T0, la temperatura del aire al cerrar la admisión, está ajustada para que de fábrica quede margen con 91 y falle con 87 a fondo (est.)
const T0 = 338;
function pica(p, rpm, av, du, lam, calor = 0) {
  const p0 = p[Math.ceil(valvulas().admision.cierra) + 1], t0 = T0 + calor - 90 * (1 - lam) - (alcohol() ? 20 : 0), fin = 720 - av + .75 * du; let s = 0;
  for (let a = 600; a < fin; a++) { const P = p[a % 720], T = t0 * (P / p0) ** .25; s += 1000 / (6 * rpm) / (17.68 * ((ecu.octanos + 4.5) / 100) ** 3.402 * (P / 101325) ** -1.7 * Math.exp(3800 / T)) }
  return s;
}
function ajusta(o) {                                  // valida lo que llega y olvida los ciclos ya calculados con el ajuste anterior
  const f = FABRICA(), mapa_ = (m, l) => Array.isArray(m) ? f.chispa.map((fila, j) => fila.map((_, i) => tope(+(m[j] || [])[i] || 0, [-l, l]))) : nada();
  ecu = { chispa: mapa_(o.chispa, 25), mezcla: mapa_(o.mezcla, .4) }; for (const k of ['corte', 'ralenti', 'octanos', 'soplo']) ecu[k] = tope(+o[k] || f[k], LIMITE[k]);
  ecu.vic = [1, 2].includes(+o.vic) ? +o.vic : 0; ecu.uso = f.uso; for (const k in TOCA) ecu.uso[k] = tope(+(o.uso || {})[k] || 0, [0, 1e6]);
  for (const k of PARTES) f.partes[k] = (o.partes || {})[k] === true; for (const k of ['turbo2', 'turbo', 'bajos', 'inyectores2', 'embrague2']) if (f.partes[k]) for (const x of CHOCAN[k]) f.partes[x] = false; ecu.partes = f.partes;
  for (const k in hechos) delete hechos[k];
  RADIO = lleva('motor34') ? .042 : .038; VCIL = AREA * 2 * RADIO; VTOT = 6 * VCIL; inercias();
  version++; return ecu;
}
const dura = (rpm, carga) => 50 + 10 * rpm / 6000 + 32 * (1 - carga);      // grados que tarda en quemarse (est.)

// x: metros que baja el pistón desde arriba; xp: metros por radián de cigüeñal
const x = a => RADIO + BIELA - RADIO * Math.cos(a) - Math.sqrt(BIELA ** 2 - (RADIO * Math.sin(a)) ** 2);
const xp = a => RADIO * Math.sin(a) + RADIO ** 2 * Math.sin(a) * Math.cos(a) / Math.sqrt(BIELA ** 2 - (RADIO * Math.sin(a)) ** 2);

// Las dos vueltas de un cilindro, grado a grado: primer principio, combustión de Wiebe y gas que cruza las válvulas como por un orificio.
// Devuelve la presión (Pa), los kg/s que salen por el escape y los que entran por la admisión, y el gasto por ciclo. El grado 0 es el PMS de encendido.
// Levas Brian Crower 266/272: duración y alzada del vendedor (0,401 y 0,381 pulgadas), sobre los mismos centros que las de fábrica
const LEVAS = { escape: { abre: 117.5, cierra: 389.5, d: .0305, alto: 9.68e-3 }, admision: { abre: 336.5, cierra: 602.5, d: .035, alto: 10.19e-3 } };
const valvulas = () => lleva('levas') ? LEVAS : VALVULA, camara = () => VCIL / (lleva('pistones') ? 10 : lleva('bajos') ? 7 : 9);      // pistones de compresión 11, y de 8 para el turbo
const alza = (v, a) => a > v.abre && a < v.cierra ? (v.alto || ALZADA) * Math.sin(Math.PI * (a - v.abre) / (v.cierra - v.abre)) ** 2 : 0;
function orificio(area, p1, t1, p2) {                // kg/s de p1 a p2
  const r = Math.max(p2 / p1, .546);
  return area * p1 / Math.sqrt(AIRE * t1) * Math.sqrt(2 * GAMMA / (GAMMA - 1) * (r ** (2 / GAMMA) - r ** ((GAMMA + 1) / GAMMA)));
}
function ciclo(rpm, colector, quema, atraso = 0) {
  const VCAM = camara(), VALVULA = valvulas(), p = new Float32Array(720), sale = new Float32Array(720), entra = new Float32Array(720), h = .5, seg = h / (6 * rpm), carga = colector / ATM;
  const meta = llenado(rpm, carga) * colector * VCIL / (AIRE * 330), lam = lambda(rpm, carga), Q = quema ? RINDE * meta / MEZCLA * PCI * entre(lam, FUERZA) / entre(lambda0(Math.min(carga, 1)), FUERZA) + nitro(rpm, carga) * 20 / rpm : 0, av = pide(rpm, carga) - atraso, du = dura(rpm, carga);
  const w = a => a < -av ? 0 : 1 - Math.exp(-5 * Math.min(1.2, (a + av) / du) ** 3), atras = ATM * (1.02 + (.13 - .04 * lleva('colectores') - .06 * lleva('escape')) * (rpm * carga / 6000) ** 2 + sopla2() * (.08 * (rpm * carga / 6000) ** 2 + Math.max(0, carga - 1)));      // la turbina frena el escape más o menos lo que sopla el compresor (est.)
  const pic = p => pica(p, rpm, av, du, lam, calienta(carga));
  let P = colector, m = P * (VCAM + VCIL) / (AIRE * 360), sopla = 1, nuevo = 0;      // `sopla`: lo que la columna de aire empuja o frena, hasta que entra el llenado medido
  for (let vuelta = 0; vuelta < 5; vuelta++) {
    nuevo = 0;
    for (let k = 0; k < 720 / h; k++) {
      const g = 595 + k * h, a = g >= 720 ? g - 720 : g, e = a > 360 ? a - 720 : a, V = VCAM + AREA * x(a * R), V2 = VCAM + AREA * x((a + h) * R);
      // la columna de aire primero se resiste y al final empuja sola
      const T = P * V / (m * AIRE), pa = colector * (.92 + (sopla - .92) * suave(a, 430, 560)); let dE = 0, dm = 0, mE = 0, mA = 0;
      for (const [v, fuera, tf, l] of [[VALVULA.escape, atras, 900, 1], [VALVULA.admision, pa, 330, -1]]) {
        const s = alza(v, a); if (!s) continue;
        const area = .62 * 2 * Math.PI * v.d * Math.min(s, v.d / 4), hacia = P > fuera, tope = Math.abs(P - fuera) * V / (GAMMA * AIRE * (hacia ? T : tf)) * .6;      // no pasa más que lo que iguala las dos presiones
        const d = Math.min(tope, orificio(area, Math.max(P, fuera), hacia ? T : tf, Math.min(P, fuera)) * seg) * (hacia ? -1 : 1);
        dm += d; dE += d * GAMMA * AIRE * (hacia ? T : tf); if (l > 0) mE -= d; else mA += d;
      }
      const i = Math.floor(a); if (a === i) p[i] = P; sale[i] += mE / seg * h; entra[i] += mA / seg * h; nuevo += mA;
      P = Math.max(2e3, P + ((GAMMA - 1) * Q * (e >= -av - h && e < 180 ? w(e + h) - w(e) : 0) + dE - GAMMA * P * (V2 - V)) / ((V + V2) / 2)); m = Math.max(1e-6, m + dm);
    }
    sopla = Math.min(1.6, Math.max(.6, sopla * (meta / Math.max(nuevo, meta / 3)) ** .7));
  }
  // el sensor oye el golpeteo y la ECU atrasa la chispa de grado y medio en grado y medio, hasta 12
  if (quema && rpm > 500 && atraso < 12 && pic(p) > 1) return ciclo(rpm, colector, quema, atraso + 1.5);
  return { p, sale, entra, aire: nuevo, avance: av, atraso, pica: quema ? pic(p) : 0 };
}
// Los ciclos de todo el campo de trabajo, con chispa y sin ella; entre uno y otro se interpola
const VUELTAS = [120, 300, 700, 1200, 2000, 3000, 4000, 5000, 6000, 7300], CARGAS = [.15, .25, .35, .5, .75, 1, 1.3, 1.6, 2, 2.4], hechos = [];
function mapa(quema, i, j) { const k = (quema ? 100 : 0) + i * 10 + j; return hechos[k] = hechos[k] || ciclo(VUELTAS[i], CARGAS[j] * ATM, quema) }
function sitio(rpm, colector) {
  const donde = (v, L) => { let i = 0; while (i < L.length - 2 && v > L[i + 1]) i++; return [i, Math.min(1, Math.max(0, (v - L[i]) / (L[i + 1] - L[i])))] };
  const [i, u] = donde(rpm, VUELTAS), [j, v] = donde(colector / ATM, CARGAS);
  return [[i, j, (1 - u) * (1 - v)], [i + 1, j, u * (1 - v)], [i, j + 1, (1 - u) * v], [i + 1, j + 1, u * v]];
}
// mezcla en `a` (tres curvas de 720) el ciclo que toca ahora; la usan el par y el sonido
function mezcla(a, rpm, colector, quema) {
  const c = sitio(rpm, colector).map(([i, j, k]) => [mapa(quema, i, j), k]);
  for (const n in a) { const s = a[n]; for (let g = 0; g < 720; g++) s[g] = c[0][0][n][g] * c[0][1] + c[1][0][n][g] * c[1][1] + c[2][0][n][g] * c[2][1] + c[3][0][n][g] * c[3][1] }
  return a;
}
const FONDO = ciclo(4500, ATM, true), PRESION = FONDO.p;      // el ciclo a pedal a fondo que enseña la página
// Inercia de las seis piezas que suben y bajan, reducida al cigüeñal, y su derivada
const inercia = a => { let s = I0 - ALIGERA * lleva('volante'); for (let n = 0; n < 6; n++) s += MALT * xp(a - n * 120 * R) ** 2; return s };
const INER = new Float64Array(120), DINER = new Float64Array(120), inercias = () => { for (let i = 0; i < 120; i++) { INER[i] = inercia(i * R); DINER[i] = (inercia((i + .5) * R) - inercia((i - .5) * R)) / R } };
inercias();

// Viscosidad del 10W-30 (Walther, 66 y 10,5 cSt a 40 y 100 °C), en mPa·s
const doble = v => Math.log10(Math.log10(v + .7)), LB = (doble(66) - doble(10.5)) / (Math.log10(373.15) - Math.log10(313.15)), LA = doble(66) + LB * Math.log10(313.15);
const visco = t => .85 * (10 ** 10 ** (LA - LB * Math.log10(Math.max(233, t + 273.15))) - .7), V100 = visco(100);
const TAPON = { ok: 129, roto: 108 };              // hierve al 50 % de anticongelante con 90 kPa de tapón, y sin presión

class Motor {
  constructor() { this.repara() }
  repara() {
    Object.assign(this, { w: 0, a: 0, colector: ATM, agua: 8, aceite: 4.3, tAgua: 25, tMetal: 25, tAceite: 25, tCojinete: 25, desgaste: 0, junta: true, gripado: '', presion: 0, par: 0, roce: 0, hierve: false, alabeo: 0, luz: .02, ralenti: .5, tapado: false, girado: 0, azar: 7, tocado: 0, cortado: false, ventila: 0, traga: 0, soplo: 0, guarda: '', seco: 0, mando: 0, sube: 0, antes: 0, fijo: false, fuerza: [1, 1, 1, 1, 1, 1], con: { p: new Float32Array(720) }, sin: { p: new Float32Array(720) }, visto: [-1, -1, -1] });
  }
  get rpm() { return this.w / RAD }
  suerte() { this.azar = this.azar * 16807 % 2147483647; return this.azar / 2147483647 }      // de 0 a 1, siempre en el mismo orden
  get atraso() { return this.rpm < 500 ? 0 : sitio(this.rpm, this.colector).reduce((s, [i, j, k]) => s + (k > 1e-6 ? k * mapa(true, i, j).atraso : 0), 0) }      // grados que quita la ECU por golpeteo
  get avance() { return pide(this.rpm, this.colector / ATM) - this.atraso }
  get fallos() { return fallos(this.colector / ATM) }
  get techoVueltas() { return this.guarda ? Math.min(3500, ecu.corte) : ecu.corte }
  // grados que está abierta la mariposa electrónica: lo del pedal más el aire de ralentí, que ya no pasa por otro lado; sin corriente descansa a unos 7,5° (Loh, 2013)
  get disco() { const c = 1 - Math.cos(80 * R), aire = 9e-5 / (Math.PI / 4 * .06 ** 2) * Math.max(.02, this.ralenti); return this.w ? Math.acos(1 - Math.min(c, (1 - Math.cos((this.mando || 0) * 80 * R)) + aire * c)) / R : 7.5 }
  get vic() { return vicAbierta(this.rpm) }
  get pideRalenti() { return ecu.ralenti + enFrio(this.tAgua) }
  // prueba de compresión: presión de más (Pa) con las seis bujías fuera y el arranque girando
  get compresion() { return (this.junta ? 1 : .7) * (1 - .3 * this.desgaste) * Math.max(...mapa(false, 1, 5).p) - ATM }
  get lambda() { return lambda(this.rpm, this.colector / ATM) }
  // milisegundos que abre cada inyector y qué parte del ciclo es
  get inyector() { const ms = aireCil(this.rpm, this.colector / ATM) / (MEZCLA * this.lambda) / inyecta() + MUERTO; return { ms, uso: ms * this.rpm / 120e3 } }
  // presión de los seis cilindros en el grado del cigüeñal `a`; cada uno enciende 120° después del anterior y ninguna explosión sale igual que otra
  presiones(a, chispa) { return this.fuerza.map((k, n) => { const g = ((a - 120 * n) % 720 + 720) % 720 | 0; return this.sin.p[g] + (chispa ? k * (this.con.p[g] - this.sin.p[g]) : 0) }) }
  // la mariposa Bosch DV-E5 llega a donde se le pide en unos 100 ms (medido en banco, R. N. K. Loh, Engineering 2013, 5, 587)
  mueve(a, dt) { return this.mando + (a - this.mando) * (1 - Math.exp(-dt / .03)) }
  // cuánto puede abrir sin pasar del corte: la aceleración que falta o sobra se vuelve presión del múltiple, y la presión, apertura
  tope(dt, techo) {
    const n = this.rpm, meta = this.techoVueltas - 100; this.sube += ((n - this.antes) / dt - this.sube) * (1 - Math.exp(-dt / .04)); this.antes = n; if (n < meta - 1200) return 1;
    const p = Math.min(techo, Math.max(15e3, this.colector + (5 * (meta - n) - this.sube) * RAD * I0 / .0032)), pr = Math.max(.528, Math.min(.995, this.colector / techo));
    const pasa = llenado(n, this.colector / ATM) * p * VTOT * n / (120 * AIRE * 330) + (p - this.colector) / .08 * .005 / (AIRE * 330), abre = pasa / (.8 * techo / Math.sqrt(AIRE * TAIRE) * Math.sqrt(7 * (pr ** (2 / 1.4) - pr ** (2.4 / 1.4))));
    return Math.acos(1 - Math.min(1, Math.max(0, abre / (Math.PI / 4 * .06 ** 2))) * (1 - Math.cos(80 * R))) / (80 * R);
  }
  // dt: segundos reales; pedal: 0 a 1; llave: gasolina y chispa; arranque: motor de arranque; prisa: cuántas veces más rápido corre el calor
  paso(dt, { pedal = 0, llave = false, arranque = false, prisa = 1 } = {}) {
    let queda = dt, trabajo = 0, giro = 0, combustible = 0, rozado = 0;
    const visc = visco(this.tAceite), chupa = suave(this.aceite, .8, 2);        // el colador coge aire si el nivel baja (est.)
    const compresion = (this.junta ? 1 : .7) * (1 - .3 * this.desgaste);
    const interfiere = Math.max(0, -this.luz), sinPelicula = 1 - suave(this.presion, 8, 40);
    this.girado = 0; const quiere = this.pideRalenti + 20, falla_ = this.fallos, techo = ATM * (1 - Math.min(.3, .01 * vieja('aire') ** 2 * (this.traga / .19) ** 2)) + this.soplo;      // el filtro tapado frena el aire según el caudal (est.)
    // el turbo tarda en tomar velocidad; al soltar el pedal, la válvula de descarga lo vacía
    // acelerador electrónico: el pedal solo pide y la ECU mueve la mariposa; con la protección la limita o la cierra. En el banco manda el pedal
    const pide = pedal; if (lleva('acelerador') && !this.fijo && llave) pedal = this.mueve(this.guarda.startsWith('apaga') ? 0 : Math.min(pedal, this.guarda ? .5 : 1, this.tope(dt, techo)), dt);
    this.mando = pedal;
    this.soplo += (pedal > .02 || this.fijo ? 1 : 0) * (this.guarda ? 0 : sopla_(this.rpm, this.traga)) * Math.min(1, dt / (this.fijo ? .05 : .45)) - this.soplo * Math.min(1, dt / (this.fijo ? .05 : .45));
    this.vigila(dt, llave);
    if (vieja('correa') > 2 && this.rpm > 400) this.gripado = 'correa';                                   // aguanta el doble de lo que dice el manual (est.)
    if (Math.abs(this.rpm - this.visto[0]) > 25 || Math.abs(this.colector - this.visto[1]) > 800 || this.visto[2] !== version) { this.visto = [this.rpm, this.colector, version]; mezcla(this.con, this.rpm, this.colector, true); mezcla(this.sin, this.rpm, this.colector, false) }
    while (queda > 1e-9) {
      const h = Math.min(queda, 5e-4, 3 * R / Math.max(this.w, 1)), rpm = this.rpm, grado = this.a / R | 0, i = grado % 120; queda -= h;
      // aire que entra por la mariposa y por el paso de ralentí, y el que se llevan los cilindros
      this.ralenti += ((llave ? (quiere - rpm) / 700 : 0) * .1) * h; this.ralenti = Math.min(1, Math.max(.05, this.ralenti));
      const abre = Math.PI / 4 * .06 ** 2 * (1 - Math.cos(pedal * 80 * R)) / (1 - Math.cos(80 * R)) + 9e-5 * (Math.max(.02, this.ralenti + (quiere - rpm) / 700)), pr = Math.min(1, Math.max(.528, Math.min(1, this.colector / techo)));
      const entra = .8 * abre * techo / Math.sqrt(AIRE * TAIRE) * Math.sqrt(2 * 1.4 / .4 * (pr ** (2 / 1.4) - pr ** (2.4 / 1.4)));
      this.traga += (entra - this.traga) * Math.min(1, h / .1);
      const llena = llenado(rpm, this.colector / ATM), sale = llena * this.colector * VTOT * rpm / (120 * AIRE * 330);
      this.colector = Math.min(techo, Math.max(15e3, this.colector + (entra - sale) * AIRE * 330 / .005 * h));
      this.cortado = this.guarda.startsWith('apaga') || rpm > this.techoVueltas - (this.cortado ? 150 : 0);
      const chispa = llave && rpm > 60 && !this.cortado, quemado = chispa ? 1 : 0;    // de fábrica corta la gasolina a 7300: lo da y lo mide Stealth316 (2-fuelinjection, 2-rpmfuelcut) en el DOHC con turbo, cuyo control dice que es el mismo
      const afina = pide ? 1 : 1 + Math.max(-.12, Math.min(.12, (quiere - rpm) * .0024));      // al ralentí la computadora mueve la chispa (15° ± 7, manual 11-9) para sujetar las vueltas
      let gases = 0;
      for (let n = 0; n < 6; n++) {
        const g = (grado - 120 * n + 720) % 720, seco = this.sin.p[g], q = seco + quemado * afina * this.fuerza[n] * (this.con.p[g] - seco);
        gases += AREA * xp(g * R) * ((g < 132 || g > 594 ? compresion : 1) * q - ATM);
        if (g > 590 && g < 600 && !(this.tocado & 1 << n)) { this.tocado |= 1 << n; this.fuerza[n] = 1 + (.02 + (lleva('levas') ? .1 : .06) * (1 - this.colector / ATM)) * (this.suerte() + this.suerte() + this.suerte() - 1.5) * 2; if (falla_) this.fuerza[n] *= this.fijo ? 1 - falla_ : +(this.suerte() > falla_) } else if (g > 600) this.tocado &= ~(1 << n);      // 2 % a fondo y 6 % al ralentí (est.)
      }
      // rozamiento medio (Heywood), más espeso en frío, más 8 N·m de alternador y bombas (est.; 5,5 con la polea chica) y el del metal contra metal
      const n = rpm / 1000, normal = (.97 + .15 * n + .05 * n * n) * 1e5 * VTOT / (4 * Math.PI) * (1 + .015 * vieja('aceite')) * (.45 + .55 * Math.sqrt(Math.min(12, visc / V100))) * .55;
      const falda = 6 * 2 * .15 * 40e6 * interfiere * 1e-3 * 2 * RADIO / Math.PI, cojinete = 34 * sinPelicula * suave(this.presion < 40 ? 1 : 0, 0, 1) * (this.tCojinete > 232 ? 12 : 1);
      const roce = normal + (lleva('polea') ? 5.5 : 8) + falda + cojinete, tira = arranque && !this.gripado ? Math.max(0, 230 * (1 - rpm / 330)) : 0;      // motor de arranque (est.)
      const M = gases + tira - FRENO * this.w ** 2 - .5 * DINER[i] * this.w ** 2;
      let w = this.w + (M - (this.w > 0 ? roce : Math.min(roce, Math.max(0, M)))) * h / INER[i];
      if (w < 0 || this.gripado) w = 0;
      const d = (w + this.w) / 2 * h; this.w = w; this.a = (this.a + d) % (4 * Math.PI); this.girado += d / R; giro += d;
      trabajo += (gases - roce) * d; rozado += (falda + cojinete) * d; this.roce = roce;
      if (chispa) combustible += (sale / MEZCLA * PCI + nitro(rpm, this.colector / ATM)) * h;
      if (falda + cojinete > 60 && w < 12 && !tira) this.gripado = cojinete > falda ? 'cojinetes' : 'pistones';
    }
    if (falla(this)) this.w = 0;
    if (giro) this.par += (trabajo / giro - this.par) * Math.min(1, dt * 6); else this.par *= Math.exp(-dt * 6);
    this.calor(dt * prisa, combustible / dt, rozado / dt, this.roce * this.w, visc, chupa);
  }
  calor(dt, fuego, rozado, roce, visc, chupa) {
    const nivel = suave(this.agua, .5, 4), abre = suave(this.tAgua, 76.5, 90), n = this.rpm / 6000;
    const aPared = (.27 + .2 * (1 - suave(this.rpm, 0, 3000))) * fuego * (1 - 1.2 * Math.max(0, .85 - this.lambda)), aAgua = 6500 * nivel * (.35 + .65 * Math.min(1, n * 3));      // W y W/°C (est.): a pocas vueltas, más parte del calor va a las paredes
    // ventilador de dos velocidades, como lo manda la ECU de 1994 (13A, patas 6 y 53): apagado bajo 90 °C, lento de 95 a 105 y rápido por encima
    const t = this.tAgua; this.ventila = this.w < 1 || t < 90 ? 0 : t > 105 ? 2 : t > 100 ? Math.max(1, this.ventila) : t > 95 ? 1 : Math.min(1, this.ventila);
    // el de aluminio, con el panal de 42 mm en vez de 25, saca un tercio más de calor (est.)
    const radiador = this.tapado ? 40 : (30 + [0, 650, 1100][this.ventila] + 3500 * suave(n, .12, 1)) * (lleva('radiador') ? 1.35 : 1) * (1 - .12 * vieja('agua'));
    const moja = sopla2() ? 500 : 60;                               // el juego de turbo trae chorros de aceite bajo los pistones y enfriador, como el VR-4 (cuánto, est.)
    const partes = Math.ceil(dt / .5), h = dt / partes;
    for (let i = 0; i < partes; i++) {
      const q = aAgua * (this.tMetal - this.tAgua);
      this.tMetal += (aPared + rozado * .6 - q - moja * (this.tMetal - this.tAceite) - 25 * (this.tMetal - 25)) * h / 40e3;
      this.tAgua += (q - radiador * abre * nivel * (this.tAgua - 25) - 15 * (this.tAgua - 25)) * h / (12e3 + 3600 * this.agua);
      const hierve = this.agua > .05 ? TAPON[this.junta ? 'ok' : 'roto'] : 1e9;
      this.hierve = this.tAgua > hierve - 1;
      if (this.tAgua > hierve) { this.agua = Math.max(0, this.agua - (this.tAgua - hierve) * (12e3 + 3600 * this.agua) / 2.26e6); this.tAgua = hierve }
      if (!this.junta) this.agua = Math.max(0, this.agua - .02 * h);
      this.tAceite += ((roce - rozado) * .7 + rozado * .3 + moja * (this.tMetal - this.tAceite) + 80 * (this.tCojinete - this.tAceite) - (15 + 215 * n) * (1 + 2 * sopla2() + lleva('enfriador')) * (this.tAceite - 25)) * h / (6e3 + 1900 * this.aceite);
      const seco = 1 - suave(this.presion, 8, 40);
      this.tCojinete += ((this.w > 1 ? 34 * seco * this.w : 0) - (seco ? 25 + 120 * (1 - seco) : 400) * (this.tCojinete - this.tAceite)) * h / 4e3;
    }
    this.presion = Math.min(480, .062 * this.rpm * Math.sqrt(visc / V100) * 3 / (1 + 2 * this.desgaste)) * chupa;      // kPa; la válvula abre a 480 (est.)
    // la junta metálica con espárragos ARP aguanta algo más antes de soplarse (cuánto, est.)
    this.alabeo = Math.max(0, GUIA * (this.tMetal - Math.max(90, this.tAceite)) * 380 ** 2 / (8 * 132));      // mm: la cara caliente de la culata se comba respecto a la de arriba, bañada en aceite
    if (this.alabeo > (lleva('juntas') ? .3 : .2)) this.junta = false;
    this.luz = (lleva('bajos') ? .127 : .02) - DIAM * 1e3 * (GUIA - HIERRO) * (this.tMetal - 100) * (this.tMetal > 100);      // mm entre pistón y cilindro; los forjados se montan más holgados, 0,005 pulgadas en el ejemplo de la guía de Stealth316
    if (this.w > 1) this.desgaste = Math.min(1, this.desgaste + dt * (1e-7 * this.rpm / 1000 * (1 + 3 * Math.max(0, vieja('aceite') - 1)) + Math.max(0, -this.luz) * .02 + .0008 * (1 - suave(this.presion, 8, 40)) * this.rpm / 1000));
  }
  // par al freno a vueltas fijas y pedal a fondo, para comprobarlo con los datos de fábrica
  banco(rpm) { return this.enBanco(rpm).par }
  enBanco(rpm) { const m = new Motor(); Object.assign(m, { fijo: true, desgaste: this.desgaste, junta: this.junta, tAgua: 85, tMetal: 95, tAceite: 100, tCojinete: 100, presion: 400 }); for (let i = 0; i < 400; i++) { m.w = rpm * RAD; m.paso(.002, { pedal: 1, llave: true }) } return m }
  // par y potencia a pedal a fondo con el ajuste actual, cada 500 vueltas hasta el corte
  curva() { const c = []; for (let n = 1000; n <= Math.min(7000, ecu.corte - 1); n += 500) { const par = this.banco(n); c.push({ rpm: n, par, kw: par * n * RAD / 1e3 }) } return c }
  // como en un dinamómetro: a esas vueltas y a fondo, prueba chispa y mezcla y deja la que más par da sin golpeteo; ante un empate, la más tranquila
  afina(i) {
    const rpm = EJE.rpm[i], filas = sopla2() ? [3, 4, 5] : [3], mira = (k, v) => { for (const j of filas) ecu[k][j][i] = v; ajusta(ecu); const m = this.enBanco(rpm); return m.atraso > 0 ? m.par - 50 - 10 * m.atraso : m.par };
    for (const [k, pasos] of [['mezcla', [-.02, 0, .015, .03, .045]], ['chispa', [-9, -6, -3, 0, 2, 4, 6, 8, 10, 12]], ['chispa', [-1, 1]]]) {
      const base = pasos.length > 2 ? 0 : ecu[k][3][i]; let mejor = ecu[k][3][i], par = mira(k, mejor);
      for (const d of pasos) { const p = mira(k, base + d); if (p > par + .15) { par = p; mejor = base + d } }
      mira(k, mejor);
    }
    return ecu;
  }
  // Protección por niveles de la ECU: primero quita el turbo y deja 3500 vueltas; sin presión de aceite o con el agua hirviendo apaga. Se borra al quitar la llave. Umbrales, est.
  vigila(dt, llave) {
    if (!lleva('proteccion') || this.fijo || !llave) { this.guarda = ''; this.seco = 0; return }
    this.seco = this.rpm > 500 && this.presion < 60 + .015 * Math.max(0, this.rpm - 1000) ? this.seco + dt : 0;
    const carga = this.colector / ATM;
    if (this.guarda.startsWith('apaga')) return;
    if (this.hierve) this.guarda = 'apaga agua'; else if (this.seco > .3) this.guarda = 'apaga aceite'; else if (!this.guarda && (this.tAgua > 112 || this.tMetal > 125 || carga > 1.1 && this.lambda > .95)) this.guarda = 'suave';
  }
  quita(que) { this[que] = 0 }
  // lo peor que está pasando, para el letrero
  get aviso() {
    return this.guarda.startsWith('apaga') ? (this.guarda === 'apaga agua' ? 'La ECU apagó el motor: el agua hervía' : 'La ECU apagó el motor: faltaba presión de aceite') : this.gripado === 'correa' ? 'Se rompió la correa de distribución: las válvulas chocan con los pistones' : this.gripado === 'cojinetes' ? 'Motor bloqueado: los cojinetes se fundieron sin aceite' : this.gripado ? 'Motor bloqueado: los pistones se dilataron y se agarraron' :
      !this.junta ? 'Culata alabeada: se quemó la junta' : this.w > 30 && this.presion < 40 ? 'Sin presión de aceite' : this.luz < 0 ? 'Los pistones ya rozan el cilindro' : this.hierve ? 'El agua está hirviendo' : this.tMetal > 118 ? 'Demasiado caliente' : this.guarda ? 'La ECU protege el motor: sin turbo y hasta 3500 vueltas' : '';
  }
}
const aFondo = rpm => ATM + sopla_(rpm, 3.8e-5 * rpm);
const falla = m => !!m.gripado;
// Cuánto cargan las piezas a fondo frente a lo que aguantan. Es una cuenta quieta, sin fatiga ni golpeteo.
// Biela: cuello más delgado del modelo (mm2) y límite elástico del acero (MPa), est.; 158 y 302 mm2 medidos en la malla.
// Embrague: roce 0,3 (est.) por dos caras por radio medio (93,75 mm del modelo) por la fuerza del plato. Exedy 05800: 2136 libras, un 40 % más que el original, y 264 lb·pie anunciados. South Bend K05048-SS-TZ: 450 lb·pie según una tienda y 460 según otra; se toma el menor como límite.
const CUELLO = [[158, 550], [302, 1080]], PLATO = 2136 * 4.448, patina = f => 2 * .3 * .09375 * f, EMBRAGUE = [{ seguro: .85 * patina(PLATO / 1.4), patina: patina(PLATO / 1.4) }, { seguro: 264 * 1.3558, patina: patina(PLATO) }, { seguro: .85 * 450 * 1.3558, patina: 450 * 1.3558 }];
function resiste(curva) {
  const [area, limite] = CUELLO[+!!lleva('bielas')], sitio_ = EMBRAGUE[lleva('embrague2') ? 2 : +!!lleva('embrague')], c = { p: new Float32Array(720) }; let fuerza = 0, vueltas = 0;
  for (const { rpm } of [...curva, { rpm: Math.min(7300, ecu.corte) }]) { mezcla(c, rpm, aFondo(rpm), true); const w = rpm * RAD;
    for (let a = 0; a < 720; a++) { const s = Math.sin(a * R), cos = Math.cos(a * R), f = Math.abs((c.p[a] - ATM) * AREA - MALT * w * w * RADIO * (cos + RADIO / BIELA * (cos * cos - s * s))) / Math.sqrt(1 - (RADIO / BIELA * s) ** 2); if (f > fuerza) { fuerza = f; vueltas = rpm } } }
  const par = Math.max(...curva.map(q => q.par)), esfuerzo = fuerza / area, juicio = (x, justo, roto) => x > roto ? 2 : x > justo ? 1 : 0;
  return { biela: { fuerza, vueltas, esfuerzo, limite, nivel: juicio(esfuerzo, limite / 1.4, limite) }, embrague: { par, ...sitio_, nivel: juicio(par, sitio_.seguro, sitio_.patina) }, caja: { par, veces: par / 278 } };
}
const API = { resiste, conTurbo: sopla2, PARTES, CHOCAN, aFondo, TOCA, vieja, fallos, enFrio, vicAbierta, EJE, LIMITE, lambda0, FABRICA, ajusta, pide, lambda, get ecu() { return ecu }, Motor, FONDO, PRESION, VUELTAS, CARGAS, VALVULA, ATM, mezcla, ciclo, avance, dura, x, xp, visco, get VCIL() { return VCIL }, get VCAM() { return VCIL / 9 }, get RADIO() { return RADIO }, BIELA };
if (typeof module !== 'undefined') module.exports = API; else raiz.Fisica = API;
})(globalThis);      // también corre dentro del procesador de sonido, que no tiene ventana
