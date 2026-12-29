const {chromium}=require('/opt/node-tools/node_modules/playwright');const http=require('http'),fs=require('fs');const D=__dirname+'/web2';
const s=http.createServer((q,r)=>{const f=D+(q.url==='/'?'/index.html':q.url);if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':f.endsWith('html')?'text/html':f.endsWith('js')?'text/javascript':'application/json'});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch(),p=await b.newPage();await p.goto('http://localhost:'+s.address().port);await p.waitForFunction(()=>!document.getElementById('play').disabled,null,{timeout:60000});
 const N=JSON.parse(fs.readFileSync(D+'/motor.json')).piezas.length;await p.waitForFunction(n=>motor.todas.length>=n,N,{timeout:90000});
 const r=await p.evaluate(()=>{motor.pon(40);
 // la página mete el paso de compresión en la matriz; el .glb ya lleva los puntos en mm, así que se quita
 const limpia=(m,o,p)=>{if(o.geometry.attributes.position.array instanceof Float32Array)return m;for(let c=0;c<3;c++)for(let f=0;f<3;f++){m[c*4+f]/=p.paso[c];m[12+f]-=m[c*4+f]*p.min[c]}return m};
 return motor.todas.map(([o,p])=>[...Array(o.count)].map((_,i)=>limpia([...o.instanceMatrix.array.slice(i*16,i*16+16)],o,p)))});
 fs.writeFileSync(__dirname+'/poses.json',JSON.stringify(r));console.log(r.length,r.flat().length);await b.close();s.close()});
