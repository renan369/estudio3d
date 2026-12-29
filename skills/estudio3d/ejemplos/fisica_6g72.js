// Física del 6G72 DOHC sin turbo: par de los gases, mecanismo, calor, aceite y avería. La usa pagina_6g72.html; se comprueba con `node prueba_fisica_6g72.js`.
// De fábrica (manual): diámetro, carrera, biela, compresión 10, ralentí 700, termostato 76,5-90, tapón 75-105 kPa, luz del pistón 0,01-0,04, planitud límite 0,2, 8,0 l de agua y 4,3 de aceite.
// Ajustado a 278 N·m a 4500 y 165 kW a 6000. Estimado: reparto del calor, masas térmicas, rigidez de la falda y todo lo que lleve «est.».
(function (raiz) {
'use strict';
const R = Math.PI / 180, RAD = Math.PI / 30;
const DIAM = .0911, RADIO = .038, BIELA = .141, AREA = Math.PI / 4 * DIAM ** 2, VCIL = AREA * 2 * RADIO, VTOT = 6 * VCIL, VCAM = VCIL / 9;
const AIRE = 287, TAIRE = 298, ATM = 101.3e3, GAMMA = 1.3, PCI = 44e6, MEZCLA = 14.7;
const I0 = .17, MALT = .66;                       // kg·m² del cigüeñal, volante y poleas, y kg que suben y bajan por cilindro: medidos en el modelo (la prensa, est. en 0,05)
const FRENO = 263 / 628.3 ** 2;                    // carga de carretera: con el pedal a fondo se queda en 6000
const GUIA = 22e-6, HIERRO = 11e-6;                // dilatación del aluminio y del hierro, por °C
const suave = (x, a, b) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x) };
const entre = (x, p) => { let i = 1; while (i < p.length - 1 && x > p[i][0]) i++; const [a, u] = p[i - 1], [b, v] = p[i]; return u + (v - u) * Math.min(1, Math.max(0, (x - a) / (b - a))) };
const LLENADO = [[0, .6], [700, .68], [2500, .85], [4500, .98], [6000, .985], [7500, .7]];      // llenado de los cilindros según las vueltas, ajustado a los dos datos de fábrica
const RINDE = .84;                                 // parte del calor de la gasolina que llega al gas; el resto pasa a las paredes o no se quema

// x: metros que baja el pistón desde arriba; xp: metros por radián de cigüeñal
const x = a => RADIO + BIELA - RADIO * Math.cos(a) - Math.sqrt(BIELA ** 2 - (RADIO * Math.sin(a)) ** 2);
const xp = a => RADIO * Math.sin(a) + RADIO ** 2 * Math.sin(a) * Math.cos(a) / Math.sqrt(BIELA ** 2 - (RADIO * Math.sin(a)) ** 2);

// Presión de un cilindro cada grado, dividida por la del colector: primer principio con combustión de Wiebe
function ciclo(quema) {
  const p = new Float64Array(720), h = .25, masa = VCIL * 1.1 / (AIRE * 330), Q = quema ? RINDE * masa / MEZCLA * PCI : 0;
  const w = a => a < -20 ? 0 : 1 - Math.exp(-5 * Math.min(1.2, (a + 20) / 55) ** 3);
  let q = 1;
  for (let a = -180; a < 180; a += h) {
    if (a === Math.floor(a)) p[(a + 720) % 720] = q;
    const V = VCAM + AREA * x(a * R), dV = AREA * xp(a * R) * h * R;
    q += (-GAMMA * q * dV + (GAMMA - 1) * Q * (w(a + h) - w(a))) / (V + dV / 2);
  }
  return p;                                        // de 180 a 540 grados están abiertas las válvulas: queda a 0
}
// Par de los seis cilindros cada grado (se repite cada 120): lo que multiplica a la carga y lo que multiplica a la atmósfera
function pares(p) {
  const carga = new Float64Array(120), aire = new Float64Array(120), colector = new Float64Array(120);
  for (let g = 0; g < 720; g++) { const k = AREA * xp(g * R), i = g % 120; aire[i] -= k; if (g >= 180 && g < 360) aire[i] += 1.05 * k; else if (g >= 360 && g < 540) colector[i] += k; else carga[i] += p[g] * k }
  return { carga, aire, colector };
}
const PRESION = ciclo(true), CON = pares(PRESION), SIN = pares(ciclo(false));
// Inercia de las seis piezas que suben y bajan, reducida al cigüeñal, y su derivada
const inercia = a => { let s = I0; for (let n = 0; n < 6; n++) s += MALT * xp(a - n * 120 * R) ** 2; return s };
const INER = Float64Array.from({ length: 120 }, (_, i) => inercia(i * R)), DINER = Float64Array.from({ length: 120 }, (_, i) => (inercia((i + .5) * R) - inercia((i - .5) * R)) / R);

// Viscosidad del 10W-30 (Walther, 66 y 10,5 cSt a 40 y 100 °C), en mPa·s
const doble = v => Math.log10(Math.log10(v + .7)), LB = (doble(66) - doble(10.5)) / (Math.log10(373.15) - Math.log10(313.15)), LA = doble(66) + LB * Math.log10(313.15);
const visco = t => .85 * (10 ** 10 ** (LA - LB * Math.log10(Math.max(233, t + 273.15))) - .7), V100 = visco(100);
const TAPON = { ok: 129, roto: 108 };              // hierve al 50 % de anticongelante con 90 kPa de tapón, y sin presión

class Motor {
  constructor() { this.repara() }
  repara() {
    Object.assign(this, { w: 0, a: 0, colector: ATM, agua: 8, aceite: 4.3, tAgua: 25, tMetal: 25, tAceite: 25, tCojinete: 25, desgaste: 0, junta: true, gripado: '', presion: 0, par: 0, roce: 0, hierve: false, alabeo: 0, luz: .02, ralenti: .5, tapado: false, girado: 0 });
  }
  get rpm() { return this.w / RAD }
  // dt: segundos reales; pedal: 0 a 1; llave: gasolina y chispa; arranque: motor de arranque; prisa: cuántas veces más rápido corre el calor
  paso(dt, { pedal = 0, llave = false, arranque = false, prisa = 1 } = {}) {
    let queda = dt, trabajo = 0, giro = 0, combustible = 0, rozado = 0;
    const visc = visco(this.tAceite), chupa = suave(this.aceite, .8, 2);        // el colador coge aire si el nivel baja (est.)
    const compresion = (this.junta ? 1 : .7) * (1 - .3 * this.desgaste);
    const interfiere = Math.max(0, -this.luz), sinPelicula = 1 - suave(this.presion, 8, 40);
    this.girado = 0;
    while (queda > 1e-9) {
      const h = Math.min(queda, 5e-4, 3 * R / Math.max(this.w, 1)), rpm = this.rpm, i = (this.a / R | 0) % 120; queda -= h;
      // aire que entra por la mariposa y por el paso de ralentí, y el que se llevan los cilindros
      this.ralenti += ((llave ? (720 - rpm) / 700 : 0) * .8) * h; this.ralenti = Math.min(1, Math.max(.05, this.ralenti));
      const abre = Math.PI / 4 * .06 ** 2 * (1 - Math.cos(pedal * 80 * R)) / (1 - Math.cos(80 * R)) + 9e-5 * (this.ralenti + Math.max(0, (720 - rpm) / 2500)), pr = Math.min(1, Math.max(.528, this.colector / ATM));
      const entra = .8 * abre * ATM / Math.sqrt(AIRE * TAIRE) * Math.sqrt(2 * 1.4 / .4 * (pr ** (2 / 1.4) - pr ** (2.4 / 1.4)));
      const llena = entre(rpm, LLENADO), sale = llena * this.colector * VTOT * rpm / (120 * AIRE * 330);
      this.colector = Math.min(ATM, Math.max(15e3, this.colector + (entra - sale) * AIRE * 330 / .005 * h));
      const chispa = llave && rpm > 60 && rpm < 7200, T = chispa ? CON : SIN;    // corta la gasolina a 7200 (est.)
      const gases = this.colector * (llena * compresion * T.carga[i] + T.colector[i]) + ATM * T.aire[i];
      // rozamiento medio (Heywood), más espeso en frío, más 8 N·m de alternador y bombas (est.) y el del metal contra metal
      const n = rpm / 1000, normal = (.97 + .15 * n + .05 * n * n) * 1e5 * VTOT / (4 * Math.PI) * (.45 + .55 * Math.sqrt(Math.min(12, visc / V100))) * .55;
      const falda = 6 * 2 * .15 * 40e6 * interfiere * 1e-3 * 2 * RADIO / Math.PI, cojinete = 34 * sinPelicula * suave(this.presion < 40 ? 1 : 0, 0, 1) * (this.tCojinete > 232 ? 12 : 1);
      const roce = normal + 8 + falda + cojinete, tira = arranque && !this.gripado ? Math.max(0, 230 * (1 - rpm / 330)) : 0;      // motor de arranque (est.)
      const M = gases + tira - FRENO * this.w ** 2 - .5 * DINER[i] * this.w ** 2;
      let w = this.w + (M - (this.w > 0 ? roce : Math.min(roce, Math.max(0, M)))) * h / INER[i];
      if (w < 0 || this.gripado) w = 0;
      const d = (w + this.w) / 2 * h; this.w = w; this.a = (this.a + d) % (4 * Math.PI); this.girado += d / R; giro += d;
      trabajo += (gases - roce) * d; rozado += (falda + cojinete) * d; this.roce = roce;
      if (chispa) combustible += sale * h / MEZCLA * PCI;
      if (falda + cojinete > 60 && w < 12 && !tira) this.gripado = cojinete > falda ? 'cojinetes' : 'pistones';
    }
    if (falla(this)) this.w = 0;
    if (giro) this.par += (trabajo / giro - this.par) * Math.min(1, dt * 6); else this.par *= Math.exp(-dt * 6);
    this.calor(dt * prisa, combustible / dt, rozado / dt, this.roce * this.w, visc, chupa);
  }
  calor(dt, fuego, rozado, roce, visc, chupa) {
    const nivel = suave(this.agua, .5, 4), abre = suave(this.tAgua, 76.5, 90), n = this.rpm / 6000;
    const aPared = .27 * fuego, aAgua = 6500 * nivel * (.35 + .65 * Math.min(1, n * 3));      // W y W/°C (est.)
    const radiador = this.tapado ? 40 : 900 + 2600 * n;
    const partes = Math.ceil(dt / .5), h = dt / partes;
    for (let i = 0; i < partes; i++) {
      const q = aAgua * (this.tMetal - this.tAgua);
      this.tMetal += (aPared + rozado * .6 - q - 60 * (this.tMetal - this.tAceite) - 25 * (this.tMetal - 25)) * h / 40e3;
      this.tAgua += (q - radiador * abre * nivel * (this.tAgua - 25) - 15 * (this.tAgua - 25)) * h / (12e3 + 3600 * this.agua);
      const hierve = this.agua > .05 ? TAPON[this.junta ? 'ok' : 'roto'] : 1e9;
      this.hierve = this.tAgua > hierve - 1;
      if (this.tAgua > hierve) { this.agua = Math.max(0, this.agua - (this.tAgua - hierve) * (12e3 + 3600 * this.agua) / 2.26e6); this.tAgua = hierve }
      if (!this.junta) this.agua = Math.max(0, this.agua - .02 * h);
      this.tAceite += ((roce - rozado) * .7 + rozado * .3 + 60 * (this.tMetal - this.tAceite) + 80 * (this.tCojinete - this.tAceite) - (60 + 170 * n) * (this.tAceite - 25)) * h / (6e3 + 1900 * this.aceite);
      const seco = 1 - suave(this.presion, 8, 40);
      this.tCojinete += ((this.w > 1 ? 34 * seco * this.w : 0) - (seco ? 25 + 120 * (1 - seco) : 400) * (this.tCojinete - this.tAceite)) * h / 4e3;
    }
    this.presion = Math.min(480, .062 * this.rpm * Math.sqrt(visc / V100) * 3 / (1 + 2 * this.desgaste)) * chupa;      // kPa; la válvula abre a 480 (est.)
    this.alabeo = Math.max(0, GUIA * (this.tMetal - Math.max(90, this.tAceite)) * 380 ** 2 / (8 * 132));      // mm: la cara caliente de la culata se comba respecto a la de arriba, bañada en aceite
    if (this.alabeo > .2) this.junta = false;
    this.luz = .02 - DIAM * 1e3 * (GUIA - HIERRO) * (this.tMetal - 100) * (this.tMetal > 100);      // mm entre pistón y cilindro
    if (this.w > 1) this.desgaste = Math.min(1, this.desgaste + dt * (1e-7 * this.rpm / 1000 + Math.max(0, -this.luz) * .02 + .0008 * (1 - suave(this.presion, 8, 40)) * this.rpm / 1000));
  }
  // par al freno a vueltas fijas y pedal a fondo, para comprobarlo con los datos de fábrica
  banco(rpm) { const m = new Motor(); Object.assign(m, { tAgua: 85, tMetal: 95, tAceite: 100, tCojinete: 100, presion: 400 }); for (let i = 0; i < 400; i++) { m.w = rpm * RAD; m.paso(.002, { pedal: 1, llave: true }) } return m.par }
  quita(que) { this[que] = 0 }
  // lo peor que está pasando, para el letrero
  get aviso() {
    return this.gripado === 'cojinetes' ? 'Motor bloqueado: los cojinetes se fundieron sin aceite' : this.gripado ? 'Motor bloqueado: los pistones se dilataron y se agarraron' :
      !this.junta ? 'Culata alabeada: se quemó la junta' : this.w > 30 && this.presion < 40 ? 'Sin presión de aceite' : this.luz < 0 ? 'Los pistones ya rozan el cilindro' : this.hierve ? 'El agua está hirviendo' : this.tMetal > 118 ? 'Demasiado caliente' : '';
  }
}
const falla = m => !!m.gripado;
const API = { Motor, PRESION, x, xp, visco, VCIL, VCAM, RADIO, BIELA };
if (typeof module !== 'undefined') module.exports = API; else raiz.Fisica = API;
})(this);
