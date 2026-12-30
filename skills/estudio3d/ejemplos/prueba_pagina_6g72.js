// Abre la página en un teléfono simulado y comprueba los tres modos. Uso: node prueba_pagina_6g72.js carpeta_de_la_pagina [pantallas|fuerza]; «pantallas»: tamaños de laptop y tablet y curva de Combustión; «fuerza»: vistas, despiece y búsqueda de potencia
const {chromium,devices}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const D=path.resolve(process.argv[2]),TIPO={'.html':'text/html','.js':'text/javascript','.wav':'audio/wav','.json':'application/json'};
const s=http.createServer((q,r)=>{const f=path.join(D,q.url==='/'?'index.html':path.basename(q.url));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':TIPO[path.extname(f)]});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch();try{
  const p=await(await b.newContext({...devices['iPhone 13'],reducedMotion:'reduce'})).newPage(),fallos=[];p.on('pageerror',e=>fallos.push(e.message));p.on('console',m=>m.type()==='error'&&fallos.push(m.text().slice(0,300)));
  const total=JSON.parse(fs.readFileSync(D+'/motor.json')).piezas.length;await p.goto('http://localhost:'+s.address().port);await p.waitForFunction(n=>window.motor&&motor.todas.length===n,total,{timeout:60000});await p.waitForTimeout(500);
  if(['pantallas','fuerza'].includes(process.argv[3])){let con,sin,q;if(process.argv[3]==='pantallas'){
  // la curva de Combustión sigue a las piezas puestas y vuelve con las de fábrica
  const pico=k=>p.evaluate(async k=>{const $=i=>document.getElementById(i);document.querySelector('[data-m=tune]').click();$('c_potencia').click();$(k).click();await new Promise(s=>setTimeout(s,900));document.querySelector('[data-m=ciclo]').click();motor.ve(270);motor.avanza(.02);const t=$('que').textContent;motor.ve(375);motor.avanza(.02);const b=parseFloat($('bar').textContent.replace(/[^\d.]/g,''));document.querySelector('[data-m=motor]').click();return[b,!!$('linea0').getAttribute('d'),/once/.test(t)]},k);con=await pico('todas_');sin=await pico('ninguna');assert(con[0]>sin[0]*1.03&&con[1]&&con[2]&&!sin[1]&&!sin[2],[con,sin]);
  // en laptop y tablet acostada el panel va al lado, y en tablet de pie, debajo; nada se sale
  for(const[w,h,lado]of[[1366,768,true],[1180,820,true],[820,1180,false]]){await p.setViewportSize({width:w,height:h});for(const m of['motor','ecu','tune','ciclo','piezas']){await p.evaluate(m=>document.querySelector(`[data-m=${m}]`).click(),m);const q=await p.evaluate(()=>{const v=document.getElementById('vista').getBoundingClientRect(),m=document.getElementById('mandos').getBoundingClientRect();return[m.left>=v.right-1,document.documentElement.scrollWidth<=innerWidth,v.width*v.height/innerWidth/innerHeight,m.bottom<=innerHeight+1]});assert(q[0]===lado&&q[1]&&q[2]>.3&&q[3],[w,h,m,q])}}
  }else{
  // vistas, nombres y despiece: separa las piezas, las nombra y todo vuelve a su sitio; y la ECU encuentra más fuerza sola
  q=await p.evaluate(async()=>{const $=i=>document.getElementById(i),esp=ms=>new Promise(s=>setTimeout(s,ms));document.querySelector('[data-m=motor]').click();await esp(200);const M=()=>motor.todas.map(([o])=>o.instanceMatrix.array.slice(12,15).join()).join(';'),antes=M(),r={};$('nombra').click();motor.avanza(.02);await esp(300);r.nombres=$('nombres').children.length;$('nombra').click();$('despiece').click();motor.avanza(.02);const lejos=M();$('despiece').click();motor.avanza(.02);r.despiece=[lejos!==antes,M()===antes];r.caja=motor.todas.filter(([o,p])=>/caja(_cambios)?$/.test(p.n)&&o.quiere).length;
   document.querySelector('[data-m=ecu]').click();$('m_fuerza').click();await esp(900);const hp=()=>+$('caballos').querySelector('b').textContent;r.hp=[hp()];$('busca_').click();while(!$('dicho').textContent.startsWith('Listo'))await esp(200);await esp(900);r.hp.push(hp());$('f_chispa').value=15;$('f_chispa').dispatchEvent(new Event('input'));await esp(900);r.pica=$('caballos').textContent.includes('Golpetea');$('fabrica').click();return r});
  assert(q.nombres>=3&&q.caja>=4&&q.pica&&q.hp[1]>q.hp[0],JSON.stringify(q));assert.deepStrictEqual(q.despiece,[true,true])}
  assert.deepStrictEqual(fallos,[]);console.log('bien',process.argv[3],JSON.stringify([con,sin,q]));return}
  const r=await p.evaluate(async()=>{const $=i=>document.getElementById(i),r={};
   motor.cambia('ciclo');r.tiempos=[90,270,400,630].map(x=>{motor.ve(x);motor.avanza(.02);return $('que').textContent.slice(0,13)});
   r.bar=[90,350,375,630].map(x=>{motor.ve(x);motor.avanza(.02);return parseFloat($('bar').textContent.replace(/[^\d.]/g,''))});
   motor.cambia('piezas');r.lista=$('lista').querySelectorAll('button').length;
   $('busca').value='ciguenal';$('busca').dispatchEvent(new Event('input'));r.busca=$('lista').querySelectorAll('button').length;
   r.vistas=['piston','valvula'].map(n=>{$('busca').value='';$('busca').dispatchEvent(new Event('input'));const t=n==='piston'?'Pistón':'Válvula de admisión';[...$('lista').querySelectorAll('button')].find(b=>b.textContent.startsWith(t)).click();
    const v=motor.todas.filter(([o])=>o.quiere);let copias=0;const m=v[0][0].instanceMatrix;for(let i=0;i<m.count;i++)copias+=Math.hypot(...m.array.slice(i*16,i*16+3))>0;$('listado').click();if($('lista').hidden||$('ficha').offsetHeight)throw new Error('no vuelve a la lista de piezas');return[v.length,copias]});
   // los seis cilindros con su gas, y dos o más tiempos distintos a la vez, solo en las vistas que lo enseñan
   motor.cambia('motor');r.gases=['clara','nada','todo'].map(v=>{$('ver').value=v;$('ver').dispatchEvent(new Event('change'));motor.pon(40);motor.avanza(.02);return motor.gases()});
   r.letreros=[...$('cil').children].map(li=>li.lastChild.textContent[0]).join('');
   // sincronización: PMS cada 120 grados en orden 1-2-3-4-5-6, válvulas en los grados del manual (11E-13) y giro hacia el radiador (horario visto desde las correas)
   r.sinc=motor.datos().cilindros.map(([n,c,l])=>{const G=[...Array(720).keys()],T=(v,x)=>motor.tiempos(n,l,v,x),pms=120*(n-1),a=G.map(x=>T(-1,x+pms)),e=G.map(x=>T(1,x+pms)),lim=q=>{const k=G.filter(i=>q[i].alza>0);return[k[0],k[k.length-1]]};
    const arriba=Math.max(...a.map(q=>q.alto));return[n,l,arriba-a[0].alto<1e-6,arriba-a[360].alto<1e-6,...lim(a),...lim(e),a[91].giro<a[90].giro]});
   // la ECU: subir la chispa cambia el mapa y la curva, el corte manda y «fábrica» lo devuelve
   {document.querySelector('[data-m=ecu]').click();const e=(i,v)=>{$(i).value=v;$(i).dispatchEvent(new Event('change'))},casilla=()=>$('mapa').querySelector('button').textContent;r.ecu=[casilla(),$('ecu').offsetHeight>100];$('menos').click();$('menos').click();r.ecu.push(casilla());e('corte',5000);r.ecu.push(Fisica.ecu.corte);$('fabrica').click();r.ecu.push(casilla(),Fisica.ecu.corte,$('corte').value);$('m_cables').click();
    const B=[...$('cables').querySelectorAll('button[data-c]')];r.sueltas=B.filter(b=>{$('tocada').textContent='';b.click();const mal=$('tocada').textContent===''||!$('hilos');b.click();return mal}).map(b=>b.textContent);r.cables=B.length;
    // la señal del cigüeñal cae a 75 y sube a 5 grados antes de cada PMS, y la chispa sale al final de cada carga
    r.onda=[motor.onda.cig(44),motor.onda.cig(46),motor.onda.cig(114),motor.onda.cig(116)];motor.fis.w=3000*Math.PI/30;const s=720-motor.fis.avance;r.salto=[motor.onda.bobina(0)(s-1),motor.onda.bobina(0)(s+1),motor.onda.bobina(1)(s+119),motor.onda.bobina(1)(s+121)];motor.fis.w=0;
    $('m_chispa').click();document.querySelector('[data-m=motor]').click();r.ecu.push($('ecu').offsetHeight)}
   // el tune-up: rodar gasta las piezas, cambiar una la deja nueva, cada una se ve en el motor y las medidas salen
   {const T=()=>[...$('trabajos').querySelectorAll('button[data-t]')],malas=()=>$('trabajos').querySelectorAll('.mal').length;document.querySelector('[data-m=tune]').click();
    const P=()=>[...$('partes').querySelectorAll('button[data-p]')],puestas=()=>$('partes').querySelectorAll('.puesta').length,hp=()=>+$('total').textContent.match(/(\d+) hp/)[1];await new Promise(s=>setTimeout(s,900));r.hp=[P().length,puestas(),hp()];
    r.sinpieza=P().map(b=>b.dataset.p).filter(k=>{$('tocada').textContent='';P().find(b=>b.dataset.p===k).click();const mal=!$('tocada').textContent||!$('monta')||!$('psola').onclick;P().find(b=>b.dataset.p===k).click();return mal});
    P()[0].click();$('monta').click();await new Promise(s=>setTimeout(s,900));r.hp.push(puestas(),hp());$('todas_').click();await new Promise(s=>setTimeout(s,900));r.hp.push(puestas(),hp());$('ninguna').click();await new Promise(s=>setTimeout(s,900));r.hp.push(puestas(),hp());$('c_uso').click();
    r.tune=[T().length,malas()];for(let i=0;i<5;i++)$('rueda_').click();r.tune.push(malas());$('fabrica').click();r.tune.push(malas());
    r.sinver=T().map(b=>b.dataset.t).filter(k=>{$('tocada').textContent='';T().find(b=>b.dataset.t===k).click();const mal=!$('tocada').textContent||!$('pone')||!$('tsola').onclick;T().find(b=>b.dataset.t===k).click();return mal});
    // cada pieza de potencia entra en 3D y saca la de fábrica, y al cerrarla todo vuelve
    $('c_potencia').click();for(let i=0;i<400&&!motor.nuevas();i++)await new Promise(s=>setTimeout(s,50));const q=motor.nuevas().quita,V=k=>[motor.todas.filter(([,p])=>p.m===k),motor.todas.filter(([,p])=>!p.m&&q[k].includes(p.n||p.tipo))].map(L=>[L.length,L.filter(([o])=>o.quiere).length]);
    r.cambio=P().map(b=>b.dataset.p).filter(k=>{const toca=()=>P().find(b=>b.dataset.p===k).click();toca();const[n,v]=V(k);toca();const[n2,v2]=V(k);return!(n[0]>0&&n[1]===n[0]&&v[1]===0&&v[0]>=q[k].length&&n2[1]===0&&v2[1]===v2[0])});
    r.alza=[0,1].map(i=>{if(i)P().find(b=>b.dataset.p==='levas').click();return Math.max(...[...Array(720).keys()].map(x=>motor.tiempos(1,1,-1,x).alza))});P().find(b=>b.dataset.p==='levas').click();$('c_uso').click();
    T().find(b=>b.dataset.t==='bujias').click();$('pone').click();r.tune.push(malas());$('nuevo').click();r.tune.push(malas());r.medidas=$('medidas_').querySelectorAll('td').length;r.ancho=document.documentElement.scrollWidth<=innerWidth;document.querySelector('[data-m=motor]').click()}
   motor.cambia('motor');r.vuelve=motor.todas.filter(([o])=>o.quiere).length;
   // al volver, ninguna copia se quedó encogida ni escondida
   r.encogidas=motor.todas.filter(([o,p])=>{const m=o.instanceMatrix.array,k=o.geometry.attributes.position.array instanceof Float32Array?1:p.paso[0];for(let i=0;i<o.count;i++)if(Math.abs(Math.hypot(...m.slice(i*16,i*16+3))/k-1)>.02)return true}).map(([,p])=>p.n||p.tipo);return r});
  assert.deepStrictEqual(r.tiempos.map(t=>t[0]),['1','2','3','4']);assert(r.bar[0]<1&&r.bar[1]>10&&r.bar[2]>50&&r.bar[3]<2,r.bar);
  assert(r.lista>200&&r.busca>3&&r.busca<20,[r.lista,r.busca]);assert.deepStrictEqual(r.vistas,[[1,1],[1,1]]);assert.deepStrictEqual(r.gases,[6,6,0]);assert.strictEqual(r.letreros,'ECAAEE');for(const[n,l,p1,p2,ia,ic,ea,ec,horario]of r.sinc){assert.strictEqual(l,n%2?1:-1);assert(p1&&p2&&horario,'PMS o giro '+n);[[ia,344],[ic,595],[ea,132],[ec,375]].forEach(([x,y])=>assert(Math.abs(x-y)<=8,`válvula del ${n}: ${x} y no ${y}`))}
  assert.deepStrictEqual([r.hp.filter((_,i)=>i!==4&&i!==6),r.sinpieza],[[8,0,222,1,8,0,222],[]]);assert(r.hp[4]>228&&r.hp[4]<240&&r.hp[6]>260&&r.hp[6]<285,r.hp);
  assert.deepStrictEqual([r.tune,r.sinver,r.medidas,r.ancho],[[7,0,7,7,6,0],[],14,true]);
  assert.deepStrictEqual(r.cambio,[]);assert(Math.abs(r.alza[0]-8.94)<.1&&r.alza[1]>r.alza[0]+.7,r.alza);
  assert.deepStrictEqual([r.sueltas,r.cables],[[],24]);assert.deepStrictEqual([r.onda,r.salto],[[true,false,false,true],[true,false,true,false]]);
  assert.deepStrictEqual(r.ecu,['15°',true,'13°',5000,'15°',7200,'7200',0]);  assert(r.vuelve>=total-1);assert.deepStrictEqual(r.encogidas,[]);assert.deepStrictEqual(fallos,[]);console.log('bien',JSON.stringify(r));
 }catch(e){console.error(e.message);process.exitCode=1}finally{await b.close();s.close()}});
