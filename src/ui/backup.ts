import {autoSave,game,readSlot,writeSlot,migrate,SLOTS,SAVE_VERSION,newGame,type GameState} from '../core/state';
import {ROOMS} from '../data/rooms';
import {PARTNERS} from '../data/partners';
import {BADGES} from '../data/badges';
import {menu,toast,confirm} from './ui';
import {getLang} from '../core/i18n';

export function decodeSave(text:string):GameState{
  if(text.length>1500000)throw Error();
  const raw=JSON.parse(text,(key,v)=>{
    if(key==='__proto__'||key==='constructor'||key==='prototype'||/[<>&]/.test(key)||typeof v==='string'&&!/^[a-zA-Z0-9_.:-]+$/.test(v))throw Error();
    if(typeof v==='number'&&(!Number.isFinite(v)||Math.abs(v)>1e14))throw Error();
    return v;
  });
  if(!raw||raw.version!==SAVE_VERSION||!Object.hasOwn(ROOMS,raw.room)||!raw.stats||!Number.isFinite(raw.spawn?.x)||!Number.isFinite(raw.spawn?.z))throw Error();
  const s=migrate(raw);
  const dict=(x:unknown)=>!!x&&typeof x==='object'&&!Array.isArray(x);
  for(const key of Object.keys(newGame().stats))if(!Number.isInteger(raw.stats[key])||raw.stats[key]<0||raw.stats[key]>1e8)throw Error();
  if(!s.stats.nivel||!s.stats.vigorMax||!s.stats.tintaMax||!ROOMS[s.room].walk.some(r=>s.spawn.x>=r.x0-1&&s.spawn.x<=r.x1+1&&s.spawn.z>=r.z0-1&&s.spawn.z<=r.z1+1))throw Error();
  for(const list of [s.partners,s.techniques,s.equipped,s.seen,s.bestiary,s.badges,s.collected])if(!Array.isArray(list)||list.some(v=>typeof v!=='string'))throw Error();
  for(const table of [s.items,s.flags,s.hunts,s.beaten])if(!dict(table)||Object.values(table).some(x=>!Number.isFinite(x)))throw Error();
  if(!dict(s.quests)||!dict(s.partnerData)||!Array.isArray(s.loadouts)||s.loadouts.some(l=>!Array.isArray(l)||l.some(x=>!Object.hasOwn(BADGES,x))))throw Error();
  for(const id of [...s.partners,s.activePartner,s.guest])if(id&&(!Object.hasOwn(PARTNERS,id)||![1,2,3].includes(s.partnerData[id]?.level)||!Number.isFinite(s.partnerData[id]?.hp)))throw Error();
  if([...s.badges,...s.equipped].some(id=>!Object.hasOwn(BADGES,id))||!Number.isFinite(s.playTime)||!Number.isInteger(s.nanquim)||s.nanquim<0||s.nanquim>s.nanquimMax||s.nanquimMax>100)throw Error();
  return s;
}
export async function backups(inGame:boolean){
 const mode=await menu([{label:'Exportar caderno',value:'export',desc:'Guarde uma cópia JSON do último salvamento manual ou automático.'},
 ...(!inGame?[{label:'Importar arquivo JSON',value:'import'},{label:'Recuperar cópia automática',value:'restore'}]:[]),
 {label:'Voltar',value:'back'}],{title:'Cópias de segurança'});
 if(!mode||mode==='back')return;
 let state:GameState;
 if(mode==='import'){
  const file=await new Promise<File|undefined>(resolve=>{
   const input=document.createElement('input');input.type='file';input.accept='.json';input.onchange=()=>resolve(input.files?.[0]);input.oncancel=()=>resolve(undefined);input.click();
  });
  if(!file)return;
  try{if(file.size>1500000)throw Error();state=decodeSave(await file.text())}catch{toast('Arquivo inválido ou incompatível.');return}
 }else{
  const slots=SLOTS.flatMap(n=>[...(mode==='export'?[{n,s:readSlot(n),name:'Manual'}]:[]),{n,s:autoSave(n),name:'Automático'},{n,s:autoSave(n,true),name:'Anterior'}]).filter(a=>a.s);
  if(!slots.length){toast('Nenhum caderno salvo.');return}
  const pick=await menu(slots.map(({s,n,name},i)=>({value:i,label:n+' · '+name,note:ROOMS[s!.room].name+' · '+new Date(s!.savedAt).toLocaleString(getLang()==='en'?'en-US':'pt-BR')})),{title:'Escolha uma cópia'});
  if(pick==null)return;
  state=slots[pick].s!;
  if(mode==='export'){
   const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(state)],{type:'application/json'}));
   a.download='Atlas-'+slots[pick].n+'-'+state.savedAt+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);return;
  }
 }
 const target=await menu(SLOTS.map(n=>({label:'Caderno '+n,value:n,right:readSlot(n)?'Ocupado':'Livre'})),{title:'Copiar para qual caderno?'});
 if(target==null||readSlot(target)&&!await confirm('Substituir o caderno '+target+'?'))return;
 writeSlot(target,structuredClone(state));game.slot=target;toast('Caderno recuperado. Escolha Continuar.');
}
