// El sonido en la página de verdad: solo tras un toque, sigue al motor, calla al apagar y suena en «Combustión». Uso: node prueba_audio_6g72.js carpeta [viejo|mudo]   (viejo: sin AudioWorklet; mudo: el sonido en vivo no contesta; en los dos suenan las grabaciones)
const {chromium,devices}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const D=path.resolve(process.argv[2]),TIPO={'.html':'text/html','.js':'text/javascript','.wav':'audio/wav','.json':'application/json'},viejo=process.argv[3]==='viejo',mudo=process.argv[3]==='mudo';
const s=http.createServer((q,r)=>{const f=path.join(D,q.url==='/'?'index.html':path.basename(q.url));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':TIPO[path.extname(f)]});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch({args:['--autoplay-policy=user-gesture-required']});try{
  const p=await(await b.newContext({...devices['iPhone 13']})).newPage(),fallos=[];p.on('pageerror',e=>fallos.push(e.message));p.on('console',m=>m.type()==='error'&&fallos.push(m.text().slice(0,200)));
  if(mudo)await p.addInitScript(()=>{AudioWorklet.prototype.addModule=()=>new Promise(()=>{})});
  if(viejo)await p.addInitScript(()=>{delete AudioContext.prototype.audioWorklet;Object.defineProperty(BaseAudioContext.prototype,'audioWorklet',{value:undefined})});
  await p.goto('http://localhost:'+s.address().port);await p.waitForFunction(()=>window.motor&&motor.estado().lit===2,null,{timeout:60000});
  const texto=()=>p.evaluate(()=>play.textContent),dice=t=>p.waitForFunction(t=>play.textContent===t,t,{timeout:9000});
  // nivel y tono más fuerte entre 25 y 1200 Hz, en dos segundos y medio de lo que sale de verdad
  const oye=()=>p.evaluate(async()=>{const v=motor.viva(),a=v.c.createAnalyser();a.fftSize=32768;v.nodo.connect(a);const h=v.c.sampleRate/a.fftSize;await new Promise(r=>setTimeout(r,2500));const t=new Float32Array(a.fftSize);a.getFloatTimeDomainData(t);const nivel=Math.hypot(...t)/Math.sqrt(t.length),rpm=motor.estado().rpm;v.nodo.disconnect(a);
   const tono=f=>{let c=0,d=0;for(let i=0;i<t.length;i++){const w=.5-.5*Math.cos(2*Math.PI*i/t.length);c+=w*t[i]*Math.cos(2*Math.PI*f*i/v.c.sampleRate);d+=w*t[i]*Math.sin(2*Math.PI*f*i/v.c.sampleRate)}return Math.hypot(c,d)/t.length};
   let mejor=0,cual=0;for(let r=rpm*.88;r<rpm*1.12;r+=rpm*.004){const x=tono(r/20)+tono(r/10)+tono(r*.15);if(x>mejor){mejor=x;cual=r}}return{nivel,rpm,oido:cual}});
  await p.waitForTimeout(800);const antes=await texto();assert(['Pon el sonido','Apaga el motor'].includes(antes),antes); // este navegador sin pantalla a veces deja sonar sin toque
  await p.tap('#pista');await dice('Apaga el motor');const r={};
  if(viejo){r.graba=await p.evaluate(()=>[motor.viva(),motor.son.marcha.paused]);assert.deepStrictEqual(r.graba,[false,false])}
  else if(mudo){await p.waitForTimeout(5000);r.mudo=await p.evaluate(()=>[motor.viva().sale,motor.son.marcha.paused,pista.textContent.slice(0,9)]);assert.deepStrictEqual(r.mudo,[false,false,'El sonido'])}
  else{
   await p.evaluate(()=>{rpm.value=30;rpm.dispatchEvent(new Event('input'))});await p.waitForTimeout(6000);assert.deepStrictEqual(await p.evaluate(()=>[motor.viva().sale,motor.son.marcha.paused]),[true,true]);r.marcha=await oye();assert(r.marcha.nivel>.05,JSON.stringify(r));assert(Math.abs(r.marcha.oido/r.marcha.rpm-1)<.06,JSON.stringify(r));
   await p.tap('#play');await p.waitForTimeout(6000);r.apagado=(await oye()).nivel;assert(r.apagado<.002,JSON.stringify(r));
   await p.tap('#modos [data-m=ciclo]');await p.evaluate(()=>{ritmo.value=240});await p.waitForTimeout(3000);
   r.ciclo=await p.evaluate(async()=>{const v=motor.viva(),a=v.c.createAnalyser();a.fftSize=32768;v.nodo.connect(a);const t=new Float32Array(32768);let m=0;for(let i=0;i<12;i++){await new Promise(r=>setTimeout(r,500));a.getFloatTimeDomainData(t);for(const x of t)m=Math.max(m,x)}return m});assert(r.ciclo>.05,JSON.stringify(r));
   await p.tap('#modos [data-m=piezas]');await p.waitForTimeout(1200);r.piezas=(await oye()).nivel;assert(r.piezas<.002,JSON.stringify(r));
  }
  assert.deepStrictEqual(fallos,[]);console.log('bien',JSON.stringify(r));
 }catch(e){console.error(e.message);process.exitCode=1}finally{await b.close();s.close()}});
