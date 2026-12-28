import sharp from 'sharp'
import fs from 'node:fs'
const path='public/gen/manifest.json', m=JSON.parse(fs.readFileSync(path))
for(const [sheet,line] of Object.entries({
cast:'traca_rainha-act guardiao-act colosso-act maestro-act mascara_dupla-act leviata-act locomotiva-act regente-act encadernador-act',
leap:'tomo-act ferrolho-act fennec-act andorinha-act veu-act pinca-act turfa-act prisma-act rosinha-act',
boss:'traca_rainha guardiao colosso maestro mascara_dupla leviata locomotiva regente encadernador',
party:'tomo ferrolho fennec andorinha veu pinca turfa prisma rosinha',
npcA:'odila gaspar tecla brochura capivara biscoita pipoca jabuti faisca castanho lume clepsidra dromo tique rabiola fole',
npcB:'bri cortina ponto lantejoula coral saveiro faroleiro apito prata bitoca iglu gelinha quartzo folio vazia luna',
home:'casa_a casa_b papelaria oficina biblioteca castelo arvore pinheiro barco',
tomo:'idle blink jump land run0 run1 run2 run3 wind hit hurt victory'
})){
const ids=line.split(' '),cols=ids.length===9?3:4,rows=ids.length/cols,src='assets/plates/'+sheet+'.webp'
if(!fs.existsSync(src))continue
const {data,info:{width:w,height:h}}=await sharp(src).ensureAlpha().raw().toBuffer({resolveWithObject:true})
// The action sheet has an ivory matte in the low alpha range.
let input=src
if(sheet==='leap'){
 for(let i=3;i<data.length;i+=4){
   data[i]=Math.max(0,Math.min(255,(data[i]-238)*32))
 }
 input=await sharp(data,{raw:{width:w,height:h,channels:4}}).png().toBuffer()
}
function cuts(n,len,count){
let a=[0]
for(let i=1;i<n;i++){
let center=Math.round(len*i/n),best=Infinity,b=center
for(let j=center-Math.floor(len/n*.19);j<center+len/n*.19;j++){
let score=count(j)+Math.abs(j-center)*.08
if(score<best){best=score;b=j}
}
a.push(b)}
return [...a,len]}
function ink(x,y){return data[(y*w+x)*4+3]>45?1:0}
let ys=cuts(rows,h,y=>{let s=0;for(let x=0;x<w;x++)s+=ink(x,y);return s})
for(let r=0;r<rows;r++){
let xs=cuts(cols,w,x=>{let s=0;for(let y=ys[r];y<ys[r+1];y++)s+=ink(x,y);return s})
for(let c=0;c<cols;c++){
let id=ids[r*cols+c],file='plate-'+id+'.webp'
let img=sharp(input).extract({left:xs[c],top:ys[r],width:xs[c+1]-xs[c],height:ys[r+1]-ys[r]})
img=sharp(await img.png().toBuffer()).trim({threshold:18})
let {width,height}=await img.webp({quality:90}).toFile('public/gen/'+file)
m.assets['plates/'+id]={w:width,h:height,parts:{main:{file,x:0,y:0,w:width,h:height}}}
}}}
// Ready-made pieces: the paintings enlarged by super-resolution (hd), cut-outs taken from them (kit), walls, the open book of the battles (palco) and the platforms (degrau).
for(const dir of ['hd','kit','parede','palco','degrau']){
const from='assets/plates/'+dir
if(!fs.existsSync(from))continue
for(const f of fs.readdirSync(from).sort()){
if(!f.endsWith('.webp'))continue
const id=f.slice(0,-5),file='plate-'+dir+'-'+id+'.webp',{width,height}=await sharp(from+'/'+f).metadata()
fs.copyFileSync(from+'/'+f,'public/gen/'+file)
m.assets['plates/'+dir+'/'+id]={w:width,h:height,parts:{main:{file,x:0,y:0,w:width,h:height}}}
}}
// Furniture and big set pieces (tools/moveis.py): measured in centimetres, 100 to a world unit (160 drawing units).
const list='assets/moveis/moveis.json'
if(fs.existsSync(list))for(const [id,e] of Object.entries(JSON.parse(fs.readFileSync(list)))){
const file='movel-'+id+'.webp',k=1.6
fs.copyFileSync('assets/moveis/'+id+'.webp','public/gen/'+file)
m.assets['movel/'+id]={w:e.w*k,h:e.h*k,parts:{main:{file,x:e.x*k,y:e.y*k,w:e.pw*k,h:e.ph*k}}}
}
fs.writeFileSync(path,JSON.stringify(m))
