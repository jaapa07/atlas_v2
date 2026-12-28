import {game} from '../core/state';
import {gear,forge,fishNames,catchFish,canFish,stock,dishes,cook,talents,learn,points,renown,claim,route} from '../core/travel';
import {ui,el,menu,toast,btnHtml,type Layer} from './ui';
import {TALENT_ICONS,broochHtml,photo} from './paginas';
import {fishHtml} from './icons';
import {tr} from '../core/i18n';
import {hud} from './hud';
import {input} from '../core/input';
import {sfx} from '../core/audio';
import {ROOMS} from '../data/rooms';
function fishing():Promise<void>{
 return new Promise(resolve=>{
   const s=game.state,box=el('div','pond'),w=(s.flags.skill5?18:12)+(game.options.precision==='ampla'?6:0),target=24+Math.random()*52;
   box.innerHTML=`<div class="pond-box"><h2>Pesca no papel</h2><p>Fisgue quando o peixe entrar na faixa dourada.</p><div class="stream"><i style="left:${target-w}%;width:${2*w}%"></i>${fishHtml(0)}</div><button>${btnHtml('{a}')} Fisgar</button><button>${btnHtml('{b}')} Voltar</button></div>`;
   const fish=box.querySelector<SVGElement>('.paper-fish')!;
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
/** What can be done on the way; `first` goes straight to one of the lists. */
export async function tripMenu(first?: 'forge' | 'skills'): Promise<void> {
  const s = game.state, { rank, reg } = renown(s);
  const opt = first ?? await menu([
    { label: 'Pescar', value: 'fish', icon: 'ancora', disabled: !canFish(s), desc: 'Pesque no Cais, no oásis ou junto ao mar.' },
    { label: 'Cozinhar', value: 'cook', icon: 'cha', desc: 'Cada prato usa um peixe. Você come o prato ao prepará-lo.' },
    { label: 'Fabricar e equipar', value: 'forge', icon: 'emblemas', desc: 'Cada broche custa dois peixes da mesma espécie e cinco folhas.' },
    { label: 'Aprender talentos', value: 'skills', icon: 'tecnica', right: String(points(s)), desc: 'Aprenda o talento acima antes de liberar o de baixo.' },
    { label: 'Reputação local', value: 'rep', icon: 'selos', disabled: rank <= (s.flags['reward_' + reg] || 0), desc: 'Visite salas e vença batalhas na região. Cada 4 pontos rendem 10 folhas, até o posto de Guardião.' },
    { label: 'Voltar', value: 'back', icon: 'seta' }], { title: 'Caderno de viagem', cls: 'menu-trip' });
  const fish = (i: number): string => `<span class="mini-foto peixe">${fishHtml(i)}</span>`;
  if (opt === 'fish') await fishing();
  if (opt === 'cook') {
    const i = await menu(dishes.map((d, i) => ({ label: d.name, value: i, thumb: fish(i), right: '×' + stock(s, i), disabled: !stock(s, i), desc: fishNames[i] + ' · ' + d.desc })), { title: 'Cozinha', cls: 'menu-trip' });
    if (i != null) toast(cook(s, i) ? 'Prato servido!' : 'Seus atributos já estão cheios.');
  }
  if (opt === 'forge') {
    const i = await menu(gear.map((g, i) => ({ label: g, value: i, thumb: broochHtml(i), desc: ['+1 de tinta após vencer', '+2 de vigor após vencer', '+2 folhas após vencer'][i] + ' · ' + fishNames[i], right: s.flags.wearing === i + 1 ? 'Retirar' : s.flags['brooch' + i] ? 'Equipar' : stock(s, i) + '/2' })), { title: 'Ateliê de broches', cls: 'menu-trip' });
    if (i != null) toast(forge(s, i) ? s.flags.wearing ? 'Broche equipado!' : 'Broche guardado.' : 'Faltam peixes ou folhas.');
  }
  if (opt === 'skills') {
    const i = await menu(talents.map(([label, desc], i) => ({ label, value: i, desc, icon: TALENT_ICONS[i], right: s.flags['skill' + i] ? '✓' : i >= 3 && !s.flags['skill' + (i - 3)] ? 'Bloqueado' : '1 ponto', disabled: !!s.flags['skill' + i] || !points(s) || (i >= 3 && !s.flags['skill' + (i - 3)]) })), { title: 'Talentos · ' + points(s), cls: 'menu-trip' });
    if (i != null && learn(s, i)) { sfx('item_raro'); toast('Talento aprendido!'); }
  }
  if (opt === 'rep') toast('Reputação · +' + claim(s) + ' folhas');
  hud.refresh();
}

/** The way to a place already visited, as a strip of photos. */
export async function directions(to?: string): Promise<void> {
  const s = game.state, known = [...new Set([s.room, ...s.seen])].filter((id) => ROOMS[id]);
  const goal = to ?? await menu(known.map((id) => ({ label: ROOMS[id].name, value: id, thumb: photo(id), right: id === s.room ? 'Aqui' : '' })), { title: 'Traçar rota', cls: 'menu-rotas' });
  if (!goal || goal === s.room) return;
  const path = route(s, goal);
  if (!path.length) { toast('Ainda não há caminho conhecido entre essas salas.', 'atlas'); return; }
  const strip = path.map((id, i) => `<div class="${i ? i === path.length - 1 ? 'fim' : '' : 'aqui'}">${photo(id)}<b>${tr(ROOMS[id].name)}</b></div>`).join('<i></i>');
  await menu([{ label: 'Entendi', value: 1, html: `<div class="rota">${strip}</div>`, desc: 'Verifique os portões no caminho.' }], { title: 'Caminho pelo Atlas', cls: 'menu-rota' });
}
