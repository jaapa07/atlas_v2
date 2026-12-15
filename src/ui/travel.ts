import {game} from '../core/state';
import {gear,forge,fishNames,catchFish,canFish,stock,dishes,cook,talents,learn,points,renown,claim,route} from '../core/travel';
import {ui,el,menu,toast,card,btnLabels,type Layer} from './ui';
import {hud} from './hud';
import {input} from '../core/input';
import {sfx} from '../core/audio';
import {ROOMS} from '../data/rooms';
export function journal(){
 const s=game.state,{reg,rank,score}=renown(s);
 return `<div class="trip"><h3>${ROOMS[s.room].name}</h3><p>${['Visitante','Conhecido','Aliado','Guardião'][rank]} · ${score} de reputação · ${s.seen.length} de ${Object.keys(ROOMS).length} locais</p>
 <div class="fish-list">${fishNames.map((name,i)=>`<div><span class="paper-fish fish${i}"></span><b>${name}</b><br>${stock(s,i)} na cesta · ${s.flags['caught'+i]||0} capturados</div>`).join('')}</div>
 <p>${canFish(s)?'Há peixes por aqui!':'Procure o Cais, o porto ou um oásis para pescar.'} ${rank>(s.flags['reward_'+reg]||0)?'Recompensa disponível!':''}</p>
 <h3>Talentos · ${points(s)} ${points(s)===1?'ponto':'pontos'}</h3><div class="branches">${talents.slice(0,3).map((_,i)=>[i,i+3].map(j=>`<div class="${s.flags['skill'+j]?'learned':''}">${talents[j][0]}</div>`).join('<center>↓</center>')).map(b=>'<section>'+b+'</section>').join('')}</div>
 <p>Ganhe pontos ao subir de nível ou a cada 18 locais novos. ${s.flags.wearing?gear[s.flags.wearing-1]+' equipado.':''}</p></div>`;
}
function fishing():Promise<void>{
 return new Promise(resolve=>{
   const s=game.state,box=el('div','pond'),w=(s.flags.skill5?18:12)+(game.options.precision==='ampla'?6:0),target=24+Math.random()*52;
   box.innerHTML=`<div class="pond-box"><h2>Pesca no papel</h2><p>Fisgue quando o peixe entrar na faixa dourada.</p><div class="stream"><i style="left:${target-w}%;width:${2*w}%"></i><span class="paper-fish"></span></div><button>${btnLabels('{a}')} Fisgar</button><button>${btnLabels('{b}')} Voltar</button></div>`;
   const fish=box.querySelector<HTMLElement>('.paper-fish')!;
   let pos=4,t=0,done=false;
   function end(cast:boolean){
     if(done)return; done=true;ui.pop(layer);
     if(cast){
       const id=catchFish(s,game.options.precision==='assistida'?1:1-Math.abs(target-pos)/w,Math.random());
       sfx(id<0?'ui_move':'item_raro');toast(id<0?'Escapou! Tente outra vez.':'Na cesta! '+fishNames[id]);
     }
     resolve();
   }
   const layer:Layer={el:box,blocking:true,update(dt){
     t+=dt;pos=50-45*Math.cos(t*2.4);fish.style.left=pos+'%';fish.style.scale=Math.sin(t*2.4)>0?'1 1':'-1 1';
     if(input.pressed('b'))end(false);else if(t>.14&&input.pressed('a'))end(true);
   }};
   box.querySelectorAll('button').forEach((b,i)=>b.onclick=()=>end(!i));ui.push(layer);
 });
}
export async function tripMenu(){
 const s=game.state,{rank,reg}=renown(s);
 const opt=await menu([
  {label:'Pescar',value:'fish',disabled:!canFish(s),desc:'Pesque no Cais, no oásis ou junto ao mar.'},
  {label:'Cozinhar',value:'cook',desc:'Cada prato usa um peixe. Você come o prato ao prepará-lo.'},
  {label:'Fabricar e equipar',value:'forge',desc:'Cada broche custa dois peixes da mesma espécie e cinco folhas.'},
  {label:'Aprender talentos',value:'skills',right:String(points(s)),desc:'Aprenda o talento acima antes de liberar o de baixo.'},
  {label:'Reputação local',value:'rep',disabled:rank<=(s.flags['reward_'+reg]||0),desc:'Visite salas e vença batalhas na região. Cada 4 pontos rendem 10 folhas, até o posto de Guardião.'},
  {label:'Voltar',value:'back'}],{title:'Caderno de viagem',cls:'menu-trip'});
 if(opt==='fish')await fishing();
 if(opt==='cook'){
   const i=await menu(dishes.map((d,i)=>({label:d.name,value:i,right:'×'+stock(s,i),disabled:!stock(s,i),desc:fishNames[i]+' · '+d.desc})),{title:'Cozinha',cls:'menu-trip'});
   if(i!=null)toast(cook(s,i)?'Prato servido!':'Seus atributos já estão cheios.');
 }
 if(opt==='forge'){
   const i=await menu(gear.map((g,i)=>({label:g,value:i,desc:['+1 de tinta após vencer','+2 de vigor após vencer','+2 folhas após vencer'][i]+' · '+fishNames[i],right:s.flags.wearing===i+1?'Retirar':s.flags['brooch'+i]?'Equipar':stock(s,i)+'/2'})),{title:'Ateliê de broches',cls:'menu-trip'});
   if(i!=null)toast(forge(s,i)?s.flags.wearing?'Broche equipado!':'Broche guardado.':'Faltam peixes ou folhas.');
 }
 if(opt==='skills'){
   const i=await menu(talents.map(([label,desc],i)=>({label,value:i,desc,right:s.flags['skill'+i]?'✓':i>=3&&!s.flags['skill'+(i-3)]?'Bloqueado':'1 ponto',disabled:!!s.flags['skill'+i]||!points(s)||(i>=3&&!s.flags['skill'+(i-3)])})),{title:'Talentos · '+points(s),cls:'menu-trip'});
   if(i!=null&&learn(s,i)){sfx('item_raro');toast('Talento aprendido!')}
 }
 if(opt==='rep')toast('Reputação · +'+claim(s)+' folhas');
 hud.refresh();
}
export async function directions(){
 const s=game.state;
 const goal=await menu([...new Set([s.room,...s.seen])].filter(id=>ROOMS[id]).map(id=>({label:ROOMS[id].name,value:id,right:id===s.room?'Aqui':''})),{title:'Traçar rota',cls:'menu-trip'});
 if(goal){
   const path=route(s,goal);
   await card('Caminho pelo Atlas',path.length?path.map(id=>ROOMS[id].name).join(' → ')+' · Verifique os portões no caminho.':'Ainda não há caminho conhecido entre essas salas.');
 }
}
