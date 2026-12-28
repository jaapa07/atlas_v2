/** All scripts by id, merged from each chapter's dialogue file. */
import type { Step } from './script';
import { PROLOGO } from './dialogue/prologo';
import { CAP1 } from './dialogue/cap1';
import { CAP2 } from './dialogue/cap2';
import { CAP3 } from './dialogue/cap3';
import { CAP4 } from './dialogue/cap4';
import { CAP5 } from './dialogue/cap5';
import { CAP6 } from './dialogue/cap6';
import { CAP7 } from './dialogue/cap7';
import { CAP8 } from './dialogue/cap8';
import { DRESS_SCRIPTS } from './dressing';
import { CASTELO } from './dialogue/castelo';
import { CASAS } from './dialogue/casas';
import { SERRA } from './dialogue/serra';
import { withVilaExtras } from './dialogue/vila_extra';
import { EXTRAS } from './extras';

export const SCRIPTS: Record<string, Step[]> = withVilaExtras({ ...PROLOGO, ...CAP1, ...CAP2, ...CAP3, ...CAP4, ...CAP5, ...CAP6, ...CAP7, ...CAP8, ...CASTELO, ...CASAS, ...SERRA, ...DRESS_SCRIPTS });
for (const p of EXTRAS) Object.assign(SCRIPTS, p.scripts ?? {});
for(const n of ['azul','ouro']){
 const blue=n==='azul',name=blue?'Luna':'Solara';
 SCRIPTS['fecho_'+n]=[{card:'Uma fechadura de concha',sub:blue?'Volte depois de concluir o prólogo.':'Volte depois de concluir o segundo capítulo.'}];
 SCRIPTS['enigma_'+n]=[{card:blue?'A maré escreve ao contrário':'O farol perdeu o norte',sub:(blue?'Oeste → Norte → Leste → Sul':'Sul → Leste → Oeste → Norte')+'. Use o Carimbo nas quatro placas e siga à direita.'}];
 SCRIPTS['abre_'+n]=[{sfx:'portao'},{card:'O selo se desfez',sub:'A guardiã espera à direita. Use o Marcador à esquerda para salvar antes da luta.'}];
 SCRIPTS['luta_'+n]=[{card:name,sub:blue?'Minhas asas guardam as cartas que o mar nunca entregou.':'Se a luz apagar, quem vai guiar os barcos de volta?'},
 {battle:[blue?'luna':'solara'],boss:true,music:'chefe_prologo',noFlee:true},{set:'venci_'+n},{gain:blue?'vigorMax':'tintaMax',n:2},
 {card:'O voto de '+name,sub:(blue?'Vigor máximo':'Tinta máxima')+' +2. Procure o baú à direita e volte pela esquerda.'}];
}
