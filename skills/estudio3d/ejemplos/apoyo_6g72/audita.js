// mide carga, memoria y tiempo por cuadro: node audita.js carpeta
const {chromium,devices}=require('/opt/node-tools/node_modules/playwright');const http=require('http'),fs=require('fs');const D=process.argv[2],nuevo=process.argv[3];
const T={html:'text/html',js:'text/javascript',wav:'audio/wav',json:'application/json'};
const s=http.createServer((q,r)=>{const f=D+(q.url==='/'?'/index.html':q.url);if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[f.split('.').pop()]});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch({args:['--enable-precise-memory-info','--js-flags=--expose-gc']}),c=await b.newContext({...devices['iPhone 13']}),p=await c.newPage();p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()==='error'&&console.log('con',m.text().slice(0,200)));
 await p.addInitScript(()=>{window.B=0;const G=WebGL2RenderingContext.prototype,o=G.bufferData;const m=new WeakMap();let act={};const bb=G.bindBuffer;G.bindBuffer=function(t,x){act[t]=x;return bb.call(this,t,x)};G.bufferData=function(t,d,...r){const n=d?.byteLength??d;const x=act[t];B+=n-(m.get(x)||0);m.set(x,n);return o.call(this,t,d,...r)};const db=G.deleteBuffer;G.deleteBuffer=function(x){B-=m.get(x)||0;m.delete(x);return db.call(this,x)};window.max=0;new PerformanceObserver(l=>{for(const e of l.getEntries())max=Math.max(max,e.duration)}).observe({entryTypes:['longtask']})});
 const t0=Date.now();await p.goto('http://localhost:'+s.address().port);
 await p.waitForFunction(()=>window.motor&&motor.todas.length>0,null,{timeout:60000});const t1=Date.now()-t0;
 await p.waitForFunction(()=>window.motor&&!document.getElementById('carga'),null,{timeout:90000});const t2=Date.now()-t0;await p.waitForTimeout(4000);
 console.log(D.split('/').pop(),await p.evaluate(([t1,t2])=>{gc();const A=[];for(let i=0;i<60;i++){const t=performance.now();motor.avanza(1/60);A.push(performance.now()-t)}A.sort((a,b)=>a-b);return JSON.stringify({primera_pieza_ms:t1,completo_ms:t2,tarea_mas_larga_ms:max|0,memoria_js_MB:+(performance.memory.usedJSHeapSize/1e6).toFixed(1),memoria_tarjeta_MB:+(B/1e6).toFixed(1),cuadro_ms:+A[30].toFixed(1),estado:motor.estado()})},[t1,t2]));
 const foto=async o=>{await p.evaluate(()=>new Promise(r=>{window.raf=requestAnimationFrame;requestAnimationFrame=f=>{window.pend=f;r()}}));await p.screenshot(o);await p.evaluate(()=>{requestAnimationFrame=raf;raf(pend)})};
 const elige=v=>p.evaluate(v=>{const f=document.getElementById('ver');f.value=v;f.dispatchEvent(new Event('change'))},v);
 if(nuevo){const est=()=>p.evaluate(()=>JSON.stringify([document.getElementById('letrero').textContent,pista.textContent,r_rpm.textContent,r_agua.textContent,r_ac.textContent,play.textContent,+(B/1e6).toFixed(1)]));
  const sol=(q,n)=>p.evaluate(([q,n])=>{const f=document.getElementById('falla');f.value=q;f.dispatchEvent(new Event('change'));for(let i=0;i<n&&!motor.fis.gripado;i++)motor.fis.paso(1/30,{pedal:rpm.value/100,llave:true,prisa:15});for(let i=0;i<8;i++)motor.avanza(1/30)},[q,n]).then(est);
  if(nuevo==='si'){await foto({path:'a0.png'});console.log('nada',await elige('nada').then(()=>p.waitForTimeout(800)).then(est));
  await p.evaluate(()=>{motor.cam.position.set(-330,60,120);motor.orb.target.set(-100,60,120);motor.orb.update()});await elige('todo');await p.waitForTimeout(3500);console.log('de cerca',await est());
  await p.evaluate(()=>{motor.cam.position.set(-1330,1080,880);motor.orb.target.set(20,0,110);motor.orb.update()});await p.waitForTimeout(1500);console.log('de lejos',await est());}else{
  await elige('agua');await p.waitForTimeout(2500);await foto({path:'a1.png'});
  await p.evaluate(()=>{rpm.value=45;rpm.dispatchEvent(new Event('input'))});console.log('45 %',await sol('',120));
  console.log('radiador tapado 30 s',await sol('tapado',900));await p.waitForTimeout(900);await foto({path:'a2.png'});
  for(let i=0;i<12;i++){const e=await sol('tapado',150);if(/Bloq/.test(e)){console.log('fin',e);break}if(i==11)console.log('no se bloqueó',e)}
  await elige('clara');await p.waitForTimeout(900);await foto({path:'a3.png'});await p.evaluate(()=>document.getElementById('play').click());console.log('repara',await est());await p.evaluate(()=>document.getElementById('play').click());await p.waitForTimeout(6000);console.log('vuelve',await est());
  await p.evaluate(()=>{motor.fis.tAceite=90});console.log('sin aceite',await sol('aceite',300))}}
 await b.close();s.close()});
