import sharp from 'sharp'
import fs from 'node:fs'
const path='public/gen/manifest.json', m=JSON.parse(fs.readFileSync(path))
const read=(f)=>fs.existsSync(f)?JSON.parse(fs.readFileSync(f)):{}
// The figures cut out and enlarged by tools/figuras.py (twice their size in the game; one and a half is plenty on screen), with the faces of tools/rostos.py.
const FIG='assets/plates/figura/',FACE='assets/plates/rosto/',figs=read(FIG+'figuras.json'),faces=read(FACE+'rostos.json')
async function smaller(from,to){
const i=sharp(from),{width}=await i.metadata()
await i.resize({width:Math.round(width*.75),kernel:'lanczos3'}).webp({quality:88,alphaQuality:90,effort:5}).toFile('public/gen/'+to)
return to
}
// Some sheets were painted without a line around the figures, which then fade into light places: these get the ink line that the others have, around the painting (RIM drawing units, outside of its box).
const RIM=5,LINE=2.6,INK=[58,36,40]
/** How much of the outline has dark paint next to it: 1 for figures drawn with a line. */
function lined(d,W,H){
const lum=(i)=>d[i]*.299+d[i+1]*.587+d[i+2]*.114
let edge=0,dark=0
for(let y=4;y<H-4;y+=2)for(let x=4;x<W-4;x+=2){
const i=(y*W+x)*4
if(d[i+3]<128||(d[i-1]>=128&&d[i+7]>=128&&d[i-W*4+3]>=128&&d[i+W*4+3]>=128))continue
edge++
let lo=255
for(let v=-4;v<=4;v++)for(let u=-4;u<=4;u++){const j=i+(v*W+u)*4;if(d[j+3]>=128)lo=Math.min(lo,lum(j))}
if(lo<80)dark++
}
return dark/Math.max(1,edge)
}
async function figure(id,w,h){
const from=FIG+id+'.webp',file='plate-'+id+'.webp',W=Math.round(w*1.5),H=Math.round(h*1.5),k=W/w,R=LINE*k,pad=Math.round(RIM*k)
const big=await sharp(from).ensureAlpha().raw().toBuffer({resolveWithObject:true})
if(lined(big.data,big.info.width,big.info.height)>.9)return{file:await smaller(from,file),x:0,y:0,w,h}
const {data:d,info:{width:X,height:Y}}=await sharp(from).ensureAlpha().resize({width:W,height:H,fit:'fill',kernel:'lanczos3'}).extend({top:pad,bottom:pad,left:pad,right:pad,background:{r:INK[0],g:INK[1],b:INK[2],alpha:0}}).raw().toBuffer({resolveWithObject:true})
// specks left by the cut-out do not get a line: they go
const seen=new Uint8Array(X*Y)
for(let q=0;q<X*Y;q++){
if(seen[q]||d[q*4+3]<100)continue
const bit=[q];seen[q]=1
for(let n=0;n<bit.length;n++)for(const z of [1,-1,X,-X,X+1,X-1,1-X,-1-X]){const t=bit[n]+z;if(t>=0&&t<X*Y&&!seen[t]&&d[t*4+3]>=100){seen[t]=1;bit.push(t)}}
if(bit.length<12)for(const t of bit)d[t*4+3]=0
}
const reach=Math.ceil(R)+1,near=[],out=Buffer.from(d)
for(let v=-reach;v<=reach;v++)for(let u=-reach;u<=reach;u++)near.push([u,v,Math.hypot(u,v)])
near.sort((a,b)=>a[2]-b[2])
for(let y=0;y<Y;y++)for(let x=0;x<X;x++){
const i=(y*X+x)*4,a=d[i+3]/255
if(a>=.995)continue
let far=99
for(const [u,v,l] of near){const q=x+u,r=y+v;if(q>=0&&r>=0&&q<X&&r<Y&&d[(r*X+q)*4+3]>=128){far=l;break}}
const ring=Math.max(0,Math.min(1,R+.5-far))*(1-a),all=a+ring
if(!all)continue
for(let c=0;c<3;c++)out[i+c]=Math.round((d[i+c]*a+INK[c]*ring)/all)
out[i+3]=Math.round(all*255)
}
await sharp(out,{raw:{width:X,height:Y,channels:4}}).webp({quality:88,alphaQuality:90,effort:5}).toFile('public/gen/'+file)
return{file,x:-pad/k,y:-pad/k,w:X/k,h:Y/k}
}
for(const [id,{w,h}] of Object.entries(figs)){
const f=faces[id]??{},parts={main:await figure(id,w,h)}
for(const [k,end] of [['rosto',''],['boca','.boca']])if(f[k]){const [x,y,pw,ph]=f[k];parts[k]={file:await smaller(FACE+id+end+'.webp','plate-'+id+'-'+k+'.webp'),x,y,w:pw,h:ph}}
m.assets['plates/'+id]={w,h,...(f.pe?{pe:f.pe}:{}),...(f.sobe?{sobe:f.sobe}:{}),...(f.cabeca?{cabeca:f.cabeca}:{}),...(f.busto?{busto:f.busto}:{}),parts}
}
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
if(!fs.existsSync(src)||ids.every(i=>figs[i]))continue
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
if(figs[id])continue
let img=sharp(input).extract({left:xs[c],top:ys[r],width:xs[c+1]-xs[c],height:ys[r+1]-ys[r]})
img=sharp(await img.png().toBuffer()).trim({threshold:18})
let {width,height}=await img.webp({quality:90}).toFile('public/gen/'+file)
m.assets['plates/'+id]={w:width,h:height,parts:{main:{file,x:0,y:0,w:width,h:height}}}
}}}
// What Tomo wears (tools/trajes.py): the margin around each piece is outside of its box.
for(const [id,{w,h,m:edge}] of Object.entries(read('assets/plates/traje/trajes.json'))){
fs.copyFileSync('assets/plates/traje/'+id+'.webp','public/gen/plate-traje-'+id+'.webp')
m.assets['traje/'+id]={w,h,parts:{main:{file:'plate-traje-'+id+'.webp',x:-edge,y:-edge,w,h}}}
}
// Ready-made pieces: the paintings enlarged by super-resolution (hd), cut-outs taken from them (kit), walls, the open book of the battles (palco), the platforms (degrau), the frames of the menus (ui) and the photos of the places (postal).
for(const dir of ['hd','kit','parede','palco','degrau','ui','postal']){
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
// The mark of the contents of each picture goes in its address, so a copy kept on the device never gets old (see the service worker in vite.config.ts).
const {createHash}=await import('node:crypto'),marks=new Map()
for(const a of Object.values(m.assets))for(const p of Object.values(a.parts)){
if(!marks.has(p.file))marks.set(p.file,createHash('sha1').update(fs.readFileSync('public/gen/'+p.file)).digest('hex').slice(0,8))
p.v=marks.get(p.file)
}
fs.writeFileSync(path,JSON.stringify(m))
