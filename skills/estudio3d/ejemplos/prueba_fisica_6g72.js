// Comprueba fisica_6g72.js: node prueba_fisica_6g72.js
const F = require('./fisica_6g72.js'), si = (n, v, d) => { console.log(v ? 'bien' : 'MAL ', n, d ?? ''); if (!v) process.exitCode = 1 };
const cerca = (n, v, q, e) => si(n, Math.abs(v - q) <= e, `${v.toFixed(3)} (debe ser ${q})`);
const corre = (m, s, o, hasta) => { let t = 0; for (; t < s && !(hasta && hasta(m)); t += 1 / 60) m.paso(1 / 60, o); return t };
const frio = () => { const m = new F.Motor(); corre(m, 1.5, { arranque: true, llave: true }); return m }, caliente = () => { const m = frio(); corre(m, 90, { llave: true, pedal: .15, prisa: 15 }); return m };

cerca('cilindrada, cm³', 6e6 * F.VCIL, 2972, 2);
cerca('compresión', (F.VCIL + F.VCAM) / F.VCAM, 10, 1e-9);
{ const h = 1e-6; let e = 0; for (let a = 0; a < 7; a += .1) e = Math.max(e, Math.abs((F.x(a + h) - F.x(a - h)) / 2 / h - F.xp(a))); si('velocidad del pistón = derivada de su posición', e < 1e-8, e.toExponential(1)) }
const banco = new F.Motor();
cerca('par a 4500, N·m', banco.banco(4500), 278, 6);
cerca('potencia a 6000, kW', banco.banco(6000) * 6000 * Math.PI / 30 / 1e3, 165.5, 4);
{ const m = new F.Motor(); corre(m, 1.5, { arranque: true }); si('el arranque solo lo mueve', m.rpm > 120 && m.rpm < 400, m.rpm | 0); corre(m, 3, {}); si('sin chispa se para', m.w === 0) }
{ const m = caliente(); corre(m, 8, { llave: true }); let v = 0, alto = 0, bajo = 1e9; for (let i = 0; i < 300; i++) { m.paso(1 / 60, { llave: true }); v += m.rpm / 300; alto = Math.max(alto, m.rpm); bajo = Math.min(bajo, m.rpm) } cerca('ralentí caliente', v, 700, 40); si('el ralentí no caza: ±100 del manual', alto < 800 && bajo > 600, `${bajo | 0} a ${alto | 0}`); si('presión de aceite al ralentí > 80 kPa', m.presion > 80, m.presion | 0); si('termostato regula', m.tAgua > 76 && m.tAgua < 95, m.tAgua.toFixed(1)) }
{ const m = caliente(); corre(m, 40, { llave: true, pedal: 1, prisa: 15 }); cerca('a fondo con carga', m.rpm, 6000, 150); si('a fondo aguanta 10 minutos', !m.aviso, `agua ${m.tAgua | 0}, metal ${m.tMetal | 0}, aceite ${m.tAceite | 0}`) }
{ const m = caliente(); m.quita('agua'); const pasos = []; const t = corre(m, 300, { llave: true, pedal: .4, prisa: 15 }, k => { if (k.aviso && pasos.at(-1) !== k.aviso) pasos.push(k.aviso); return k.gripado }); si('sin agua se alabea y se agarra', m.gripado === 'pistones' && !m.junta, `${(t * 15 / 60).toFixed(1)} min; metal ${m.tMetal | 0}; ${pasos.join(' > ')}`);
  corre(m, 2, { llave: true, arranque: true, pedal: 1 }); si('bloqueado: el arranque no lo mueve', m.w === 0); m.repara(); corre(m, 1.5, { llave: true, arranque: true }); si('reparado: arranca', m.rpm > 500, m.rpm | 0) }
{ const m = caliente(); m.tapado = true; const t = corre(m, 300, { llave: true, pedal: .4, prisa: 15 }, k => k.gripado); si('radiador tapado: hierve y acaba bloqueado', !!m.gripado, `${(t * 15 / 60).toFixed(1)} min; agua ${m.agua.toFixed(1)} l`) }
{ const m = caliente(); m.quita('aceite'); const t = corre(m, 200, { llave: true, pedal: .4, prisa: 15 }, k => k.gripado); si('sin aceite se funden los cojinetes', m.gripado === 'cojinetes', `${(t * 15).toFixed(0)} s; cojinete ${m.tCojinete | 0}`) }
{ const a = caliente(), b = new F.Motor(); Object.assign(b, a, { fuerza: [...a.fuerza], con: { p: a.con.p.slice() }, sin: { p: a.sin.p.slice() } }); for (let i = 0; i < 60; i++) a.paso(1 / 60, { llave: true, pedal: .3 }); for (let i = 0; i < 20; i++) b.paso(1 / 20, { llave: true, pedal: .3 }); si('da igual a 60 que a 20 cuadros', Math.abs(a.rpm - b.rpm) < 25, `${a.rpm | 0} y ${b.rpm | 0}`) }
