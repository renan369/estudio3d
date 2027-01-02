// Uso: node prueba_tamanos_6g72.js carpeta_de_la_pagina 'iPhone SE' 1366x768 ... Tamaños reales: nada se sale, cada mando se puede tocar (nadie lo tapa) y mide al menos 32 px
const {chromium,devices}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const T={'.html':'text/html','.js':'text/javascript','.json':'application/json','.wav':'audio/wav'},[,,dir,...K]=process.argv;
const s=http.createServer((q,r)=>{const f=path.join(path.resolve(dir),q.url==='/'?'index.html':q.url.split('?')[0]);fs.readFile(f,(e,d)=>{r.writeHead(e?404:200,{'content-type':T[path.extname(f)]||'application/octet-stream'});r.end(d)})}).listen(0,async()=>{
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist']});
for(const k of K){const c=devices[k]?{...devices[k]}:{viewport:{width:+k.split('x')[0],height:+k.split('x')[1]}};
const p=await(await b.newContext({...c,reducedMotion:'reduce'})).newPage();const F=[];p.on('pageerror',e=>F.push('ERR '+e.message));p.on('console',m=>m.type()==='error'&&F.push(m.text().slice(0,200)));
await p.goto('http://localhost:'+s.address().port);await p.waitForFunction(()=>!document.getElementById('carga'),null,{timeout:60000});
const M=await p.evaluate(()=>!!motor.datos().solo)?['']:['motor','ecu','nuevas','tune','ciclo','piezas'];
for(const m of M){if(m){await p.evaluate(m=>document.querySelector(`[data-m=${m}]`).click(),m);await p.waitForTimeout(m==='nuevas'?2500:400)}
const r=await p.evaluate(()=>{const R=[];if(document.documentElement.scrollWidth>innerWidth)R.push('ancho '+document.documentElement.scrollWidth);
for(const e of document.querySelectorAll('button,select,input,a')){if(!e.offsetParent||e.disabled)continue;e.scrollIntoView({block:'center'});const q=e.getBoundingClientRect();if(!q.width)continue;const n=(e.id||e.textContent.trim().slice(0,20)||e.type);
if(e.tagName==='BUTTON'&&e.scrollWidth>e.clientWidth+1)R.push('cortado '+n);if(q.left<-1||q.right>innerWidth+1)R.push('fuera '+n);if(q.height<32&&e.tagName!=='A')R.push('bajo '+n+' '+Math.round(q.height));const t=document.elementFromPoint(q.left+q.width/2,q.top+q.height/2);if(!t||!(e.contains(t)||t.contains(e)||t.closest('label')?.contains(e)))R.push('tapado '+n+' por '+(t&&(t.id||t.className||t.tagName)))}
document.getElementById('mandos').scrollTop=0;document.getElementById('ecu').scrollTop=0;return R});
if(r.length)console.log(k,m,[...new Set(r)].join(' | '));}
console.log(k,'listo',F.join(';'));await p.close()}
await b.close();s.close()});
