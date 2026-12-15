import {it,expect} from 'vitest';
import {game,autoSave,newGame,checkpoint,readSlot,writeSlot} from '../../src/core/state';
import {claim,catchFish,cook,learn,forge,points,route} from '../../src/core/travel';
import {ROOMS} from '../../src/data/rooms';
import {SCRIPTS} from '../../src/data/scripts';
import {ENEMIES} from '../../src/data/enemies';
it('a pescaria exige água e precisão',()=>{
 const s=newGame();expect(catchFish(s,-.1,.2)).toBe(-1);
 expect(catchFish(s,.85,.1)).toBe(2);expect(catchFish(s,.6,.9)).toBe(1);
 expect(catchFish(s,.21,.7)).toBe(0);
 s.room='praca';expect(catchFish(s,1,.1)).toBe(-1);
});
it('a cozinha não consome em vão nem excede o vigor máximo',()=>{
 const s=newGame();s.flags.fish0=1;expect(cook(s,0)).toBe(false);
 s.stats.vigor=8;expect(cook(s,0)).toBe(true);expect(s.stats.vigor).toBe(10);
 expect(s.flags.fish0).toBe(0);expect(cook(s,0)).toBe(false);
});
it('a oficina cobra uma vez e permite trocar',()=>{
 const s=newGame();s.stats.folhas=5;s.flags.fish1=1;expect(forge(s,1)).toBe(false);
 s.flags.fish1=2;expect(forge(s,1)).toBe(true);expect(s.flags.wearing).toBe(2);
 expect(forge(s,1)).toBe(true);expect(s.flags.wearing).toBe(0);expect(s.stats.folhas).toBe(0);
});
it('o talento depende do anterior e não pode ser comprado em duplicidade',()=>{
 const s=newGame();expect(learn(s,3)).toBe(false);expect(learn(s,0)).toBe(true);
 expect(s.stats.vigorMax).toBe(12);expect(points(s)).toBe(0);s.stats.nivel=2;
 expect(learn(s,0)).toBe(false);expect(learn(s,3)).toBe(true);
});
it('reputação é local e resgates não se repetem',()=>{
 const s=newGame();s.flags.wins_vila=9;expect(claim(s)).toBe(20);
 expect(claim(s)).toBe(0);s.room='trilha';expect(claim(s)).toBe(0);
});
it('o Atlas limita rotas aos locais visitados',()=>{
 const s=newGame();expect(route(s,'rua')).toEqual([]);
 s.seen=['cais','praca','rua'];expect(route(s,'rua')).toEqual(s.seen);
});
it('duas gerações automáticas preservam o caderno manual',()=>{
 game.state=newGame();writeSlot(3,game.state);
 checkpoint(3,2,1);checkpoint(3,3,2);checkpoint(3,4,2);
 expect(autoSave(3)?.spawn.x).toBe(4);expect(autoSave(3,true)?.spawn.x).toBe(3);expect(readSlot(3)?.spawn.x).toBe(-9);
});
for(const n of ['azul','ouro'])it('enigma, acesso, guardiã e volta do cofre '+n,()=>{
 const hall=ROOMS['cofre_'+n],den=ROOMS['sala_'+n],back=ROOMS[hall.exits[0].to];
 expect(back.objects.some(o=>o.kind==='door'&&o.to===hall.id)).toBe(true);
 expect(new Set(hall.puzzle!.order)).toEqual(new Set(hall.objects.filter(o=>o.kind==='plate').map(o=>o.id)));
 expect(hall.exits.find(e=>e.to===den.id)?.cond).toBe(hall.puzzle!.solved);
 expect(den.exits[0].to).toBe(hall.id);
 const battle=SCRIPTS['luta_'+n].find(t=>'battle' in t)!;
 expect(ENEMIES[battle.battle[0]].boss).toBe(true);
});
