import type { GameState } from './state';
import { ROOMS } from '../data/rooms';

export const fishNames=['Lambari de papel','Carpa dourada','Peixe-lua'];
export const gear=['Broche da maré','Broche do sol','Broche da lua'];
export const places=['cais','lagoa','porto','praia','oasis','ancoradouro'];
export const canFish=(s:GameState)=>places.includes(s.room)||!!ROOMS[s.room]?.sea;
export const stock=(s:GameState,id:number)=>s.flags['fish'+id]||0;
export function catchFish(s:GameState,accuracy:number,roll:number){
  if(!canFish(s)||accuracy<0)return -1;
  const id=accuracy>.68 && roll<.36?2:accuracy>.4||roll<.28?1:0;
  s.flags['fish'+id]=stock(s,id)+1;
  s.flags['caught'+id]=(s.flags['caught'+id]||0)+1;
  return id;
}
export const dishes=[
 {name:'Caldo do cais',desc:'Restaura 6 de vigor',hp:6,ink:0},
 {name:'Carpa com gengibre',desc:'Restaura 8 de vigor e 4 de tinta',hp:8,ink:4},
 {name:'Banquete lunar',desc:'Recupera todo o vigor e a tinta',hp:999,ink:999}
];
export function cook(s:GameState,id:number){
  const d=dishes[id],st=s.stats;
  if(!d||stock(s,id)<1||(st.vigor>=st.vigorMax&&(!d.ink||st.tinta>=st.tintaMax)))return false;
  s.flags['fish'+id]--;
  st.vigor=Math.min(st.vigorMax,st.vigor+d.hp);
  st.tinta=Math.min(st.tintaMax,st.tinta+d.ink);
  s.flags.meals=(s.flags.meals||0)+1;
  return true;
}
export const talents=[
 ['Papel firme','+2 de vigor máximo'],['Poço de tinta','+2 de tinta máxima'],['Laço de equipe','+1 de dano na primeira combinação da luta'],
 ['Fôlego novo','Recupere 2 de vigor ao vencer'],['Tinteiro vivo','Recupere 1 de tinta ao vencer'],['Pescador','Faixa de captura mais larga']
];
export const points=(s:GameState)=>Math.max(0,Math.min(6,s.stats.nivel+Math.floor(s.seen.length/18))-talents.filter((_,i)=>s.flags['skill'+i]).length);
export function learn(s:GameState,id:number){
  if(!talents[id]||s.flags['skill'+id]||points(s)<1||(id>=3&&!s.flags['skill'+(id-3)]))return false;
  s.flags['skill'+id]=1;
  if(id===0){s.stats.vigorMax+=2;s.stats.vigor+=2}
  if(id===1){s.stats.tintaMax+=2;s.stats.tinta+=2}
  return true;
}
export function forge(s:GameState,id:number){
  if(!gear[id])return false;
  if(!s.flags['brooch'+id]){
    if(stock(s,id)<2||s.stats.folhas<5)return false;
    s.flags['fish'+id]-=2;s.stats.folhas-=5;s.flags['brooch'+id]=1;
  }
  s.flags.wearing=s.flags.wearing===id+1?0:id+1;
  return true;
}
export function renown(s:GameState){
  const reg=ROOMS[s.room].region;
  const visits=new Set(s.seen.filter(id=>ROOMS[id]?.region===reg)).size;
  const score=visits+(s.flags['wins_'+reg]||0)+Math.floor(Object.values(s.quests).filter(v=>v==='feita').length/3);
  return {reg,score,rank:Math.min(3,Math.floor(score/4))};
}
export function claim(s:GameState){
  const {reg,rank}=renown(s),key='reward_'+reg;
  if((s.flags[key]||0)>=rank)return 0;
  const reward=10*(rank-(s.flags[key]||0));s.flags[key]=rank;s.stats.folhas+=reward;return reward;
}
export function route(s:GameState,to:string):string[] {
  const seen=new Set([...s.seen,s.room]),paths=[[s.room]],visited=new Set([s.room]);
  for(const path of paths){
    const id=path[path.length-1],r=ROOMS[id];if(!r)continue;
    if(id===to)return path;
    const links=[...r.exits.map(e=>e.to),...r.objects.flatMap(o=>(o.kind==='door'||o.kind==='gate')&&o.to?[o.to]:[])];
    for(const next of links)if(seen.has(next)&&!visited.has(next)){visited.add(next);paths.push([...path,next])}
  }
  return [];
}
