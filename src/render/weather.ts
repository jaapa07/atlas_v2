import * as THREE from 'three';
import {game,effectiveQuality} from '../core/state';
import {ambientFor} from './ambient';
import type {RoomDef} from '../data/rooms';

export class Weather {
 private canvas=document.createElement('canvas');
 private ctx=this.canvas.getContext('2d')!;
 private target=new THREE.Color();
 private drops=Array.from({length:165},()=>[Math.random(),Math.random(),.35+Math.random()*.65]);
 private last=-1;
 constructor(){
   this.canvas.className='weather';
   this.canvas.width=960;this.canvas.height=540;
   document.querySelector('#scene')!.after(this.canvas);
 }
 draw(room:RoomDef|undefined,scene:THREE.Scene,camera:THREE.Camera,t:number){
   const outside=room&&!room.dark&&['petalas','folhas','areia','confete','espuma','neve'].includes(ambientFor(room.ground)??'');
   this.canvas.hidden=!outside;
   if(!outside||t-this.last<33)return;
   this.last=t;
   const ctx=this.ctx;
   const elapsed=game.state.playTime,phase=elapsed%540;
   const mode=game.options.weather||0;
   const rain=mode===4||mode===5||(!mode&&phase>200&&phase<250&&room.region!=='deserto');
   const dusk=mode===2?1:mode?0:Math.max(0,1-Math.abs(phase-298)/74);
   const night=mode===3?1:mode?0:Math.min(1,Math.max(0,(phase-300)/75),Math.max(0,(540-phase)/74));
   const fog=mode===6||(!mode&&phase>485&&phase<525);
   const sun=scene.children.find(m=>m instanceof THREE.DirectionalLight) as THREE.DirectionalLight|undefined;
   if(sun){
     sun.color.set('#fff1d7').lerp(this.target.set('#ffad65'),dusk).lerp(this.target.set('#b1cdff'),night);
     sun.intensity=2.32-night*.82-(rain?.4:0);
     sun.position.x=-6+9*dusk;
   }
   ctx.clearRect(0,0,960,540);
   const wash=ctx.createLinearGradient(0,0,0,540);
   wash.addColorStop(0,'rgba(255,119,31,'+dusk*.42+')');wash.addColorStop(1,'rgba(242,88,89,'+dusk*.19+')');
   ctx.fillStyle=wash;ctx.fillRect(0,0,960,540);
   ctx.fillStyle='rgba(10,27,88,'+(night*.39+(rain?.16:0))+')';ctx.fillRect(0,0,960,540);
   const lite=effectiveQuality(game.options.quality)==='leve';
   if(night||dusk||rain)for(const p of room.props){
     if(!p.sprite.endsWith('/poste'))continue;
     const at=new THREE.Vector3(p.x,(p.y??0)+1.82*(p.s??1),p.z).project(camera);
     if(Math.abs(at.x)>1.25||at.z>1)continue;
     const x=480*(1+at.x),y=270*(1-at.y),r=72+Math.sin(t*.005+p.x)*3;
     const lamp=ctx.createRadialGradient(x,y,0,x,y,r);
     lamp.addColorStop(0,'#fff7bc');lamp.addColorStop(.17,'#ffc43d9a');lamp.addColorStop(1,'#ff812000');
     ctx.globalAlpha=Math.max(night,dusk,rain?.6:0);ctx.fillStyle=lamp;ctx.fillRect(x-r,y-r,2*r,2*r);ctx.globalAlpha=1;
   }
   if(fog)for(let i=0;i<6;i++){
     const x=(t*.026+i*307)%1680-360,y=130+i*70;
     const mist=ctx.createRadialGradient(x,y,1,x,y,355);
     mist.addColorStop(0,'#fffdeb6e');mist.addColorStop(1,'#ffffff00');ctx.fillStyle=mist;ctx.fillRect(x-355,0,710,540);
   }
   if(rain||night>.2)for(let i=0;i<(lite?42:mode===5?165:87);i++){
     const [a,b,d]=this.drops[i],y=(b*590+t*d*(rain?.69:.013))%590-25,x=(a*1200+1200-y*.22+Math.sin(t*.001+a*20)*12)%1200;
     if(rain){
       ctx.strokeStyle='rgba(232,249,255,'+d*.63+')';ctx.lineWidth=d*1.9;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(x-4*d,y+18*d);ctx.stroke();
     }else{
       ctx.fillStyle='rgba(255,226,114,'+night*(.5+.46*Math.sin(t*.003+b*54))+')';ctx.beginPath();ctx.arc(x,y,2*d,0,Math.PI*2);ctx.fill();
     }
   }
   if(mode===5&&!game.options.reduceShake&&t%13400<760){ctx.fillStyle='rgba(214,235,255,'+.18*Math.sin(Math.PI*(t%13400)/760)+')';ctx.fillRect(0,0,960,540)}
 }
}
