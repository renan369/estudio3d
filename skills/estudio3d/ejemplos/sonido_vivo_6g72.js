// Sonido en vivo del 6G72: corre en el hilo de audio (AudioWorklet) y sale del mismo ciclo que mueve el modelo, no de una grabación.
// Cada cilindro suelta por el escape los kg/s que calcula fisica_6g72.js, en el orden 1-2-3-4-5-6 cada 120°; esos golpes viajan por los tubos y rebotan en la unión, el silenciador y la boca.
// Graves, agudos, diferencia entre bancadas y cuánto cambia cada explosión: ajustados a la grabación de un Stealth R/T sin turbo de serie (suthnr.com, `apoyo_6g72/compara_sonido.py`).
// Estimado: largos y anchos de los tubos después de los múltiples, el silenciador, y cuánto suena cada parte. Se comprueba con `node prueba_sonido_6g72.js`.
(function () {
'use strict';
const F = globalThis.Fisica, TAU = 2 * Math.PI, ATM = 101.3e3;
// tubo: dos ondas que van y vienen; `pierde` es lo que se apaga en cada viaje
class Tubo {
  constructor(largo, sonido, fs, pierde) { this.n = Math.max(2, Math.round(largo / sonido * fs)); this.va = new Float32Array(this.n); this.ven = new Float32Array(this.n); this.i = 0; this.k = pierde }
  get llega() { return this.va[this.i] * this.k }          // al final
  get vuelve() { return this.ven[this.i] * this.k }        // al principio
  pon(ida, vuelta) { this.va[this.i] = ida; this.ven[this.i] = vuelta; if (++this.i === this.n) this.i = 0 }
}
const paso = (fc, fs) => 1 - Math.exp(-TAU * fc / fs);      // filtro de un polo
class Eco {                                                  // resonador de dos polos
  constructor(f, q, fs) { this.y = this.z = 0; this.pon(f, q, fs) }
  pon(f, q, fs) { const r = Math.exp(-Math.PI * f / q / fs); this.a = 2 * r * Math.cos(TAU * f / fs); this.b = -r * r; this.g = 1 - r }
  da(x) { const y = this.g * x + this.a * this.y + this.b * this.z; this.z = this.y; return this.y = y }
}
class Voz {
  constructor(fs) {
    Object.assign(this, { fs, g: 0, rpm: 0, meta: 0, colector: ATM, chispa: false, arranque: false, lento: false, vol: 0, quiere: 0, soplo: 0, silbido: 0, turbina: 0, suelto: 0, fallo: 0, vic: false, k: new Float32Array(6).fill(1), roba: 0, azar: 1, mudo: 0, cuadro: 0 });
    this.con = { p: new Float32Array(720), sale: new Float32Array(720), entra: new Float32Array(720) }; this.sin = { p: new Float32Array(720), sale: new Float32Array(720), entra: new Float32Array(720) }; this.visto = [-1e9, 0];
    // metros y m/s (el gas se enfría hacia la cola): tubo de cada bancada, tubo común, silenciador y cola
    this.ramal = [new Tubo(.75, 600, fs, .985), new Tubo(1.15, 600, fs, .985)]; this.comun = new Tubo(2.3, 520, fs, .97); this.lata = new Tubo(.55, 470, fs, .9); this.cola = new Tubo(.9, 450, fs, .985);
    this.S = { ramal: 2.0, comun: 2.6, lata: 13, cola: 2.0, brillo: 1.1, chorro: 20 };
    this.b = { fin: 0, tapa: [0, 0], lata: 0, sale: 0, dc: 0, caja: 0, aire: 0, ruido: 0, silba: 0, r1: 0, x1: 0, x2: 0, x3: 0, oido: .01 };
    this.pleno = new Eco(135, 2.2, fs); this.bloque = [new Eco(820, 5, fs), new Eco(1650, 6, fs), new Eco(2700, 7, fs)]; this.tapas = [new Eco(3300, 9, fs), new Eco(4700, 10, fs)];
    this.fino = Array.from({ length: 6 }, () => ({ e: 999, q: 999 })); this.antes = new Float32Array(6).fill(-1); this.pant = new Float32Array(6); this.arr = 0; this.fd = 0;
  }
  // estado que manda la página en cada cuadro: vueltas, grado del cigüeñal, presión del colector…
  oye(m) {
    if ('vol' in m) this.quiere = m.vol;
    if (m.ecu) { F.ajusta(m.ecu); this.visto = [-1e9, 0]; Object.assign(this.S, m.ecu.partes && m.ecu.partes.escape ? { lata: 8, brillo: 3.2, chorro: 100 } : { lata: 13, brillo: 1.1, chorro: 20 }) }      // un silenciador libre frena menos el golpe y deja pasar más agudos
    if (!('rpm' in m)) return;
    this.meta = m.rpm; this.fallo = m.fallo || 0; this.colector = m.colector; const s = (m.soplo || 0) / 7e4; if (s < this.soplo - .04 && this.soplo > .25) this.suelto = Math.min(1, this.soplo); this.soplo = s; this.chispa = m.chispa; this.arranque = m.arranque;
    if (m.lento !== this.lento) { this.lento = m.lento; this.g = this.destino = m.g; this.antes.fill(-1) }
    if (this.lento) { if (Math.abs(m.g - this.destino) > 200) { this.g = m.g; this.antes.fill(-1) } this.destino = m.g }
    else { const d = ((m.g - this.g) % 720 + 1080) % 720 - 360; if (Math.abs(d) > 90 || this.rpm < 60) this.g = m.g; else this.arrima = d / (this.fs * .08) }      // corrige el desfase poco a poco, sin salto
  }
  mezcla() {
    const r = this.lento ? 1000 : this.rpm, c = this.lento ? .8 * ATM : this.colector;
    const vic = !this.lento && F.vicAbierta(this.rpm); if (vic !== this.vic) { this.vic = vic; this.pleno.pon(vic ? 185 : 135, 2.2, this.fs) }      // al abrir la válvula, el tramo que resuena es más corto y suena más agudo (est.)
    if (Math.abs(r - this.visto[0]) < 20 && Math.abs(c - this.visto[1]) < 1500) return;
    this.visto = [r, c]; F.mezcla(this.con, r, c, true); F.mezcla(this.sin, r, c, false);
  }
  ruido() { this.azar = (this.azar * 16807) % 2147483647; return this.azar / 1073741823.5 - 1 }
  bloque_(L, R) {
    this.mezcla();
    const { fs, b, S, con, sin } = this, dg = 6 / fs, a1 = paso(2600, fs), a2 = paso(900, fs), a3 = paso(2600, fs), a4 = paso(9, fs), a5 = paso(30, fs), a6 = paso(2600, fs), a7 = paso(33, fs), a8 = paso(330, fs), a9 = paso(.7, fs), a10 = paso(1000, fs), seg = 1 / (6 * Math.max(this.lento ? 1000 : this.rpm, 60));
    const cj = (S.comun - S.lata) / (S.comun + S.lata), ck = (S.lata - S.cola) / (S.lata + S.cola), abre = Math.min(1, this.colector / ATM), gira = this.lento ? 1 : Math.min(1, this.rpm / 100), fuerte = .17 + .24 * Math.min(1, this.rpm * (.3 + .7 * abre) / 5000);
    for (let i = 0; i < L.length; i++) {
      this.rpm += (this.meta - this.rpm) * .0006; this.vol += (this.quiere - this.vol) * .0008;
      const antes = this.g; if (!this.lento) { this.g += this.rpm * dg + (this.arrima || 0); this.arrima = (this.arrima || 0) * .9997 } else this.g += (this.destino - this.g) * .003;
      let entra = 0, golpe = 0, tic = 0; const suelta = [0, 0];
      for (let n = 0; n < 6; n++) {
        let q = ((this.g - 120 * n) % 720 + 720) % 720;
        if (this.lento) {                                    // en cámara lenta cada suceso suena entero, a su velocidad, cuando el cigüeñal pasa por él; solo el cilindro 1, que es el que se ve
          if (n) continue;
          const o = this.fino[0], v = this.antes[0], pasa = x => v >= 0 && (q - v + 720) % 720 < 180 && (x - v + 720) % 720 < (q - v + 720) % 720;
          if (pasa(690)) o.e = -30; if (pasa(128)) o.e = 128; if (pasa(330)) o.e = 330; this.antes[0] = q;
          if (o.e < 600) { q = (o.e + 720) % 720; o.e += 1000 * dg; if (o.e > 118 && o.e < 121 || o.e > 318 && o.e < 321 || o.e > 599) o.e = 999 } else { this.pant[0] *= .99; continue }
        }
        const j = q | 0, f = q - j, j1 = (j + 1) % 720, da = c => c[j] + (c[j1] - c[j]) * f, k = this.k[n], quema = this.chispa || this.lento;
        const sale = quema ? da(con.sale) * k + da(sin.sale) * (1 - k) : da(sin.sale);
        suelta[n & 1] += sale * gira; entra += da(con.entra) * gira;
        // la subida brusca de presión hace sonar el hierro del bloque
        const p = quema ? da(sin.p) + k * (da(con.p) - da(sin.p)) : da(sin.p); golpe += (p - this.pant[n]) * 1e-5; this.pant[n] = p;
        if (!this.lento) {
          const u = this.antes[n];
          if (u >= 0) for (const c of [375, 595]) if (u < c && q >= c && q - u < 60) tic += (.6 + .4 * this.ruido()) * Math.min(1.6, .25 + this.rpm / 3000);
          if (u > 700 && q < 20) { const d = .02 + .13 * (1 - abre); this.k[n] = 1 + d * (this.ruido() + this.ruido() + this.ruido()); if (this.fallo && (this.ruido() + 1) / 2 < this.fallo) this.k[n] = 0 }      // la explosión que no prende deja un hueco
          this.antes[n] = q;
        }
      }
      // --- escape: kg/s convertidos en onda; las válvulas cerradas devuelven casi todo
      const [r0, r1] = this.ramal, J = 2 * (S.ramal * (r0.llega + r1.llega) + S.comun * this.comun.vuelve) / (2 * S.ramal + S.comun), ruido = this.ruido();
      b.r1 += a6 * (ruido - b.r1); b.ruido += a2 * (b.r1 - b.ruido);
      const v0 = r0.llega, v1 = r1.llega, vc = this.comun.vuelve;
      for (let l = 0; l < 2; l++) { const t = this.ramal[l]; b.tapa[l] += a2 * (t.vuelve * .82 - b.tapa[l]); const s = suelta[l] * (l ? .85 : 1.15); t.pon(s * (1 + .5 * b.ruido) + b.tapa[l], J - (l ? v1 : v0)) }
      const c0 = this.comun.llega, l0 = this.lata.vuelve, x0 = this.lata.llega, y0 = this.cola.vuelve;
      b.lata += a1 * ((1 + cj) * c0 - cj * l0 - b.lata);                                                     // la lana del silenciador se come los agudos
      this.comun.pon(J - vc, cj * c0 + (1 - cj) * l0);
      const z = this.cola.llega; b.fin += a6 * (z - b.fin);
      this.lata.pon(b.lata, ck * x0 + (1 - ck) * y0); this.cola.pon((1 + ck) * x0 - ck * y0, -.86 * b.fin);
      const boca = (z + .86 * b.fin) * (1 + .25 * b.ruido), escape = b.silba += a3 * (boca - b.sale - b.silba); b.sale = boca;             // al aire sale lo que cambia el chorro
      b.dc += a4 * (boca - b.dc);
      // --- admisión: los tirones de aire hacen sonar el pleno y la caja del filtro
      const chupa = this.pleno.da(entra * (1 + .5 * ruido)); b.aire += a5 * (chupa - b.aire);
      // --- hierro: explosión, válvulas y correa
      const hierro = this.bloque[0].da(golpe) + .7 * this.bloque[1].da(golpe) + .4 * this.bloque[2].da(golpe), valv = this.tapas[0].da(tic * 6) + this.tapas[1].da(tic * 5);
      this.fd = (this.fd + this.rpm / 60 * 20 / fs) % 1; const silbo = Math.sin(TAU * this.fd) * Math.min(1, this.rpm / 4000) * .012;
      let motor = 0;
      if (this.arranque) {                                   // piñón contra la corona de 110 dientes, y el motor eléctrico, que se frena en cada compresión
        this.arr = (this.arr + this.rpm / 60 * 110 / fs) % 1; const w = this.arr; motor = ((w < .5 ? 4 * w - 1 : 3 - 4 * w) + .5 * Math.sin(TAU * 3 * w) + .35 * Math.sin(TAU * w * 5 + 1) + .25 * ruido) * .11 * (.75 + .25 * Math.sin((this.g % 120) / 120 * TAU));
      }
            let y = ((boca - b.dc) * 3 + escape * S.chorro * (.3 + .7 * Math.min(1.5, this.rpm / 2000) ** 2)) + (chupa - b.aire) * 1.9 * abre * abre + hierro * (this.lento ? 1.6 : 1) + valv * .3 + silbo + motor;
      // un altavoz de teléfono apenas da por debajo de 250 Hz: se realza un poco lo de encima y se quita el retumbe; al final se redondean los picos
      b.x1 += a7 * (y - b.x1); y -= b.x1; b.x2 += a8 * (y - b.x2); y = y * 1.4 + (y - b.x2) * S.brillo; b.x3 += a10 * (y - b.x3); y = b.x3 + (y - b.x3) * .8; b.oido += (y * y > b.oido ? a9 : a9 * 3) * (y * y - b.oido);
      // de cerca, un motor a fondo suena cientos de veces más fuerte que al ralentí: se comprime como lo haría un micrófono
      y = Math.tanh(this.lento ? y * 1.2 : y * fuerte / Math.sqrt(b.oido + 1e-4)) * .85 * this.vol;
      if (this.soplo > .01 || this.silbido > .01) {          // silbido de los turbos, más agudo cuanto más soplan, y el soplido al descargar (est.)
        this.silbido += (this.soplo - this.silbido) * .0002; this.suelto *= 1 - 5 / fs; this.turbina = (this.turbina + (2200 + 5200 * Math.min(1.4, this.silbido)) / fs) % 1;
        y += (Math.sin(TAU * this.turbina) * .05 * Math.min(1, this.silbido) + (this.suelto > .02 ? (ruido - b.r1) * .16 * this.suelto : 0)) * this.vol;
      }
      L[i] = y; if (R) R[i] = y;
    }
  }
}
globalThis.VozMotor = Voz;
if (typeof registerProcessor === 'function') registerProcessor('motor-6g72', class extends AudioWorkletProcessor {
  constructor() { super(); this.v = new Voz(sampleRate); this.port.onmessage = e => this.v.oye(e.data) }
  process(_, [o]) { if (this.v.vol < 1e-4 && !this.v.quiere) { for (const c of o) c.fill(0); return true } this.v.bloque_(o[0], o[1]); if (Math.abs(o[0][0]) > 1e-3 && currentTime > (this.dicho || 0)) { this.dicho = currentTime + .3; this.port.postMessage('sale') } return true }
});
if (typeof module !== 'undefined') module.exports = Voz;
})();
