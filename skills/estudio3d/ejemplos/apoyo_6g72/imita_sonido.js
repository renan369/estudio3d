// node imita_sonido.js grabacion.rpm.json salida.wav [libre]: el sonido del modelo con las mismas vueltas que una grabación; la carga sale de cuánto acelera (est.). La llama compara_sonido.py
const E=__dirname+'/../';globalThis.Fisica=require(E+'fisica_6g72.js');const Voz=require(process.env.VOZ||E+'sonido_vivo_6g72.js'),fs=require('fs'),R=44100;
const J=JSON.parse(fs.readFileSync(process.argv[2])),v=new Voz(R),N=Math.floor(J.rpm.length*J.paso*R/128)*128,s=new Float32Array(N);
const at=t=>{const x=Math.min(J.rpm.length-1.001,Math.max(0,t/J.paso)),i=x|0;return J.rpm[i]*(1-x+i)+J.rpm[i+1]*(x-i)};
v.oye({vol:1,ecu:{...Fisica.FABRICA(),partes:process.argv[4]?{escape:true}:{}}});let g=0,c=.28;
for(let i=0;i<N;i+=128){const t=i/R,n=at(t),a=(at(t+.1)-at(t-.1))/.2;c+=(Math.min(.85,Math.max(.18,.28+a/9000))-c)*.03;g=(g+n*6*128/R)%720;if(i%768===0)v.oye({rpm:n,g,colector:c*101.3e3,chispa:true,arranque:false,lento:false});v.bloque_(s.subarray(i,i+128))}
const b=Buffer.alloc(44+N*2);b.write('RIFF',0);b.writeUInt32LE(36+N*2,4);b.write('WAVEfmt ',8);b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(1,22);b.writeUInt32LE(R,24);b.writeUInt32LE(R*2,28);b.writeUInt16LE(2,32);b.writeUInt16LE(16,34);b.write('data',36);b.writeUInt32LE(N*2,40);s.forEach((x,i)=>b.writeInt16LE(Math.max(-1,Math.min(1,x))*32767|0,44+i*2));fs.writeFileSync(process.argv[3],b);
