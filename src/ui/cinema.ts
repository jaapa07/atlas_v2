import {unlockScene} from '../core/gallery'
import {ui,el,type Layer} from './ui'
import {input} from '../core/input'
import {sfx} from '../core/audio'
import {texUrl} from '../render/paper'
export const pages=[
 ['rosinha','A primeira dobra','No cais, uma página seca ao sol.','Rosinha aponta para uma luz entre as árvores.'],
 ['ferrolho','Luzes no caminho','Uma lanterna acende a seguinte.','A última ilumina um grão de areia no mapa.'],
 ['fennec','O minuto perdido','Os ponteiros dão um passo juntos.','No alto da torre, uma corda de balão se solta.'],
 ['andorinha','Correio dos ventos','A brisa devolve as cartas aos varais.','Entre elas, Tomo encontra um ingresso sem nome.'],
 ['veu','Depois dos aplausos','Cada máscara recupera o próprio nome.','Atrás da cortina, ouve-se o mar.'],
 ['pinca','Maré de tinta','O azul volta primeiro às ondas pequenas.','Na praia, a espuma deixa um bilhete de trem.'],
 ['turfa','Última chamada','O maquinista acende a luz do último vagão.','Na janela, a montanha aparece duas vezes.'],
 ['prisma','Do outro lado do gelo','A sombra de Tomo volta a seguir seus passos.','Desta vez, ela chega à porta do Arquivo primeiro.'],
 ['tomo','Linha de ouro','Tomo dá o último ponto e fecha o livro.','Entre duas páginas, ainda cabe um mundo.']
]
export function interlude(n:number):Promise<void>{
 const page=pages[n]
 if(!page)return Promise.resolve()
 unlockScene(n)
 const [actor,title,first,last]=page
 return new Promise(resolve=>{
  const box=el('div','cineAtlas',`<img class="panorama" src="${texUrl('plates/hd/scene'+n)}"><img class="guest" src="${texUrl('plates/'+actor)}"><section><strong>${title}</strong><div>${first}</div></section><button>Pular ›</button>`)
  let time=0,second=false
  const finish=()=>{ui.pop(layer);resolve()}
  const layer:Layer={blocking:true,el:box,update(dt){
   time+=dt
   if(time>3.8&&!second){
    second=true;sfx('ui_page')
    box.querySelector('section div')!.textContent=last
    box.classList.add('second')
   }
   if(time>8.4||(time>.45&&(input.pressed('a')||input.pressed('b'))))finish()
  }}
  box.querySelector('button')!.onclick=finish
  ui.push(layer);sfx('ui_page')
 })
}
