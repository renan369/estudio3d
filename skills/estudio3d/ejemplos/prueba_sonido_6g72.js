// Comprueba sonido_vivo_6g72.js con la física de verdad y guarda una muestra: node prueba_sonido_6g72.js [muestra.wav]
globalThis.Fisica = require('./fisica_6g72.js'); const Voz = require('./sonido_vivo_6g72.js'), fs = 44100;
const si = (n, v, d) => { console.log(v ? 'bien' : 'MAL ', n, d ?? ''); if (!v) process.exitCode = 1 };
function graba(seg, manda, v = new Voz(fs)) {
  const s = new Float32Array(Math.floor(seg * fs / 128) * 128); v.oye({ vol: 1 });
  for (let i = 0; i < s.length; i += 128) { if (i % 768 === 0) v.oye(manda(i / fs, v)); v.bloque_(s.subarray(i, i + 128)) }
  return s;
}
const nivel = (s, a = 0, b = s.length) => { let q = 0; for (let i = a; i < b; i++) q += s[i] ** 2; return Math.sqrt(q / (b - a)) };
const tono = (s, f) => { let c = 0, d = 0; const n = s.length; for (let i = 0; i < n; i++) { const h = .5 - .5 * Math.cos(2 * Math.PI * i / n); c += h * s[i] * Math.cos(2 * Math.PI * f * i / fs); d += h * s[i] * Math.sin(2 * Math.PI * f * i / fs) } return Math.hypot(c, d) / n };
const fijo = (rpm, carga) => t => ({ rpm, g: t * rpm * 6 % 720, colector: carga * 101.3e3, chispa: true, arranque: false, lento: false });
for (const [rpm, c] of [[700, .28], [3000, .6], [6000, 1]]) {
  const t0 = Date.now(), s = graba(4, fijo(rpm, c)), ms = Date.now() - t0, q = s.subarray(fs * 2 | 0), f = rpm / 20;      // tres explosiones por vuelta
  si(`${rpm} rpm: finito y sin cortar`, q.every(Number.isFinite) && Math.max(...q) < .95 && nivel(q) > .02, `nivel ${nivel(q).toFixed(3)}, pico ${Math.max(...q).toFixed(2)}, ${(4000 / ms).toFixed(0)} veces más rápido que en vivo`);
  const orden = [1, 2, 3].reduce((a, k) => a + tono(q, k * f), 0), otro = [1.13, 2.13, 3.13].reduce((a, k) => a + tono(q, k * f), 0);
  si(`${rpm} rpm: suena a ${f} explosiones por segundo`, orden > 5 * otro, `${orden.toExponential(1)} frente a ${otro.toExponential(1)} fuera de tono`);
}
{ const v = new Voz(fs); graba(3, t => ({ ...fijo(1500, .4)(t), g: (t * 9000 + 40) % 720 }), v); const t = Math.floor(3 * fs / 128) * 128 / fs, d = ((v.g - (t * 9000 + 40)) % 720 + 1080) % 720 - 360; si('va a la par del cigüeñal', Math.abs(d) < 15, `${d.toFixed(1)}° de diferencia`) }
{ const s = graba(6, t => ({ rpm: 0, g: 600 + t * 120, colector: 101e3, chispa: false, arranque: false, lento: true })), n = (a, b) => nivel(s, a * fs | 0, b * fs | 0);      // a 120°/s la chispa del 1 pasa en 0,75 s y el escape abre en 2,07
  si('en cámara lenta suena al saltar la chispa y al abrir el escape', n(.75, .95) > 8 * n(.3, .7) && n(2.07, 2.3) > 8 * n(1.6, 2), [n(.3, .7), n(.75, .95), n(1.6, 2), n(2.07, 2.3)].map(x => x.toFixed(4)).join(' ')) }
{ const s = graba(3, t => ({ rpm: 0, g: 0, colector: 101e3, chispa: false, arranque: false, lento: false })); si('parado calla', nivel(s, 2 * fs) < 1e-3, nivel(s, 2 * fs).toExponential(1)) }
if (process.argv[2]) {                                        // arranque, ralentí, acelerón y vuelta al ralentí, con el motor simulado
  const m = new Fisica.Motor(); let marcha = false; const s = graba(16, t => { m.paso(768 / fs, { pedal: t > 7 && t < 11 ? .35 : t > 5 && t < 5.6 ? .25 : marcha ? 0 : .08, llave: t > .9, arranque: !marcha && t > .2 }); if (m.rpm > 500) marcha = true; return { rpm: m.rpm, g: m.a * 180 / Math.PI, colector: m.colector, chispa: t > .9, arranque: !marcha && t > .2, lento: false } });
  const b = Buffer.alloc(44 + s.length * 2); b.write('RIFF', 0); b.writeUInt32LE(36 + s.length * 2, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(1, 22); b.writeUInt32LE(fs, 24); b.writeUInt32LE(fs * 2, 28); b.writeUInt16LE(2, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(s.length * 2, 40);
  s.forEach((x, i) => b.writeInt16LE(Math.max(-1, Math.min(1, x)) * 32767 | 0, 44 + i * 2)); require('fs').writeFileSync(process.argv[2], b);
  const n = []; for (let t = 0; t < 16; t++) n.push(nivel(s, t * fs, Math.min(s.length, (t + 1) * fs)).toFixed(2)); console.log('muestra, nivel por segundo:', n.join(' '));
}
