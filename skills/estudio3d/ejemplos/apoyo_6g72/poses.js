const {chromium}=require('/opt/node-tools/node_modules/playwright');const http=require('http'),fs=require('fs');const D=__dirname+'/web2';
const s=http.createServer((q,r)=>{const f=D+(q.url==='/'?'/index.html':q.url);if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':f.endsWith('html')?'text/html':f.endsWith('js')?'text/javascript':'application/json'});fs.createReadStream(f).pipe(r)}).listen(0,async()=>{
 const b=await chromium.launch(),p=await b.newPage();await p.goto('http://localhost:'+s.address().port);await p.waitForFunction(()=>!document.getElementById('play').disabled,null,{timeout:60000});
 const N=JSON.parse(fs.readFileSync(D+'/motor.json')).piezas.length;await p.waitForFunction(n=>motor.todas.length>=n,N,{timeout:90000});
 const r=await p.evaluate(()=>{motor.pon(40);return motor.todas.map(([o,p])=>[...Array(o.count)].map((_,i)=>[...o.instanceMatrix.array.slice(i*16,i*16+16)]))});
 fs.writeFileSync(__dirname+'/poses.json',JSON.stringify(r));console.log(r.length,r.flat().length);await b.close();s.close()});
