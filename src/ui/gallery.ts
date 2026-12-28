import {pages,interlude} from './cinema'
/** Galerias: Arte (personagens e criaturas vistos), Som (faixas ouvidas), Bestiário completo e Créditos. Desbloqueios valem para todos os cadernos. */
import { wearing } from '../core/costume';
import { menu, type MenuItem, type MenuOpts } from './ui';
import { head } from './paginas';
import { audio, sfx } from '../core/audio';
import { unlocked } from '../core/gallery';
import { RIGS } from '../data/rigs';
import { ENEMIES } from '../data/enemies';
import { MUSIC } from '../data/music';
import { asset, texUrl } from '../render/paper';
import { painting, wearNow } from './retrato';
import { modelPortrait } from '../render/model3d';

/** Composes a rig's default look in HTML from its rasterized parts (same layout as in game). */
export function rigPortrait(rigId: string, px = 150, silhouette = false, level = 1, pin=0, pose = ''): string {
  const rig = RIGS[rigId];
  if (!rig) return '';
  const painted = painting(rigId, px, { locked: silhouette, wear: rigId === 'tomo' ? wearNow(level, pin) : [], pose });
  if (painted) return painted;
  if (rig.model) {
    const h = Math.round(px * 1.25);
    void modelPortrait(rig.model, rig.height).then((url) => { document.querySelectorAll<HTMLImageElement>(`img[data-mp="${rigId}"]`).forEach((i) => { i.src = url; }); });
    return `<div class="portrait${silhouette ? ' locked' : ''}" style="width:${px}px;height:${h}px"><img data-mp="${rigId}" alt="" style="left:0;top:0;width:${px}px;height:${h}px"></div>`;
  }
  let a;
  try { a = asset(rig.asset); } catch { return ''; }
  const firstFace = rig.parts.find((p) => p.name.startsWith('face_'))?.name;
  const names = rig.parts.filter((p) => (!p.hidden || (pin>0 && p.name==='pin'+pin) || (p.name.startsWith("acc_lv") && level>=Number(p.name.slice(6)))) && (!p.name.startsWith('prop_') || (rigId==='tomo' && wearing(p.name,level))) && p.name !== 'mouth_talk' && (!p.name.startsWith('face_') || p.name === firstFace)).sort((x, y) => x.z - y.z).map((p) => p.name);
  // placed in percentages, so that the whole thing can be drawn at any size
  const k = px / Math.max(a.w, a.h), pc = (v: number, of: number): string => `${((100 * v) / of).toFixed(2)}%`;
  const imgs = names.filter((n) => a.parts[n]).map((n) => { const p = a.parts[n]; return `<img class="part-${n}" src="${texUrl(rig.asset, n)}" alt="" style="left:${pc(p.x, a.w)};top:${pc(p.y, a.h)};width:${pc(p.w, a.w)};height:${pc(p.h, a.h)}">`; }).join('');
  return `<div class="portrait${silhouette ? ' locked' : ''}" style="width:${a.w * k}px;height:${a.h * k}px;--w:${(a.w * k) / px};--h:${(a.h * k) / px}">${imgs}</div>`;
}

const CAST: { rig: string; name: string; who: string }[] = [
  { rig: 'tomo', name: 'Tomo', who: 'Aprendiz de cartógrafo' }, { rig: 'rosinha', name: 'Rosinha', who: 'Bússola de papel' },
  { rig: 'ferrolho', name: 'Besouro Ferrolho', who: 'Parceiro · Bosque' }, { rig: 'fennec', name: 'Areia Fennec', who: 'Parceira · Deserto' },
  { rig: 'andorinha', name: 'Pipa Andorinha', who: 'Parceira · Cidade' }, { rig: 'veu', name: 'Véu Mariposa', who: 'Parceira · Teatro' },
  { rig: 'pinca', name: 'Pinça Maré', who: 'Parceira · Arquipélago' }, { rig: 'turfa', name: 'Turfa Toupeira', who: 'Parceira · Ferrovia' },
  { rig: 'prisma', name: 'Prisma Camaleão', who: 'Parceiro · Montanha' }, { rig: 'odila', name: 'Mestra Odila', who: 'Loba · Cartógrafa' }, { rig: 'capivara', name: 'Duquesa Capivara', who: 'Capivara · Castelo' }, { rig: 'biscoita', name: 'Dona Biscoita', who: 'Cachorra · Vila' }, { rig: 'jabuti', name: 'Mago Jabuti', who: 'Jabuti · Serra' },
  { rig: 'gaspar', name: 'Seu Gaspar', who: 'Morsa · Oficina' }, { rig: 'tecla', name: 'Tecla', who: 'Texugo · Papelaria' }, { rig: 'brochura', name: 'Dona Brochura', who: 'Ovelha · Biblioteca' },
  { rig: 'pipoca', name: 'Pipoca', who: 'Filhote · Vila' }, { rig: 'faisca', name: 'Dona Faísca', who: 'Vaga-lume · Bosque' }, { rig: 'castanho', name: 'Seu Castanho', who: 'Esquilo · Bosque' },
  { rig: 'lume', name: 'Lume', who: 'Vaga-lume · Bosque' }, { rig: 'clepsidra', name: 'Dona Clepsidra', who: 'Tartaruga · Deserto' }, { rig: 'dromo', name: 'Seu Dromo', who: 'Dromedário · Deserto' },
  { rig: 'tique', name: 'Tique', who: 'Suricato · Deserto' }, { rig: 'rabiola', name: 'Dona Rabiola', who: 'Cabra · Cidade' }, { rig: 'fole', name: 'Prefeito Fole', who: 'Sapo · Cidade' },
  { rig: 'bri', name: 'Bri', who: 'Abelha · Cidade' }, { rig: 'cortina', name: 'Dona Cortina', who: 'Raposa · Teatro' }, { rig: 'ponto', name: 'Seu Ponto', who: 'Grilo · Teatro' },
  { rig: 'lantejoula', name: 'Lantejoula', who: 'Pavoa · Teatro' }, { rig: 'coral', name: 'Capitã Coral', who: 'Sereia · Arquipélago' }, { rig: 'saveiro', name: 'Seu Saveiro', who: 'Lontra · Arquipélago' },
  { rig: 'faroleiro', name: 'Vovó Luzia', who: 'Pelicano · Arquipélago' }, { rig: 'apito', name: 'Seu Apito', who: 'Camundongo · Ferrovia' }, { rig: 'prata', name: 'Dona Prata', who: 'Gata · Ferrovia' },
  { rig: 'bitoca', name: 'Bitoca', who: 'Coelha · Ferrovia' }, { rig: 'iglu', name: 'Vovô Iglu', who: 'Urso-polar · Montanha' }, { rig: 'gelinha', name: 'Gelinha', who: 'Pinguim · Montanha' },
  { rig: 'quartzo', name: 'Dona Quartzo', who: 'Ave de cristal · Montanha' }, { rig: 'folio', name: 'Fólio', who: 'Coruja · Arquivo' },
];

const face = (rig: string, known: boolean): string => (known ? head(rig) : '<span class="rosto vazio">?</span>');
/** A list to look through: choosing an entry only keeps it open. */
async function browse(items: MenuItem<string>[], o: MenuOpts): Promise<void> {
  for (let start = 0; ;) {
    const v = await menu(items, { ...o, start });
    if (v === null) return;
    start = items.findIndex((i) => i.value === v);
  }
}

async function artGallery(): Promise<void> {
  const seen = new Set(unlocked().art);
  const cast = CAST.filter((c) => RIGS[c.rig]);
  const enemies = Object.values(ENEMIES).filter((e) => e.id !== 'regente_reflexo' && !e.id.endsWith('2') && !e.id.endsWith('3'));
  const entries = [
    ...cast.map((c) => ({ rig: c.rig, name: c.name, sub: c.who })),
    ...enemies.map((e) => ({ rig: e.rig, name: e.name, sub: e.boss ? 'Chefe' : e.miniboss ? 'Minichefe' : 'Criatura' })),
  ];
  const n = entries.filter((e) => seen.has(RIGS[e.rig]?.asset ?? '')).length;
  await browse(entries.map((e) => {
    const ok = seen.has(RIGS[e.rig]?.asset ?? '');
    return { label: ok ? e.name : '???', value: e.rig, thumb: face(e.rig, ok), right: ok ? e.sub : '', html: `<figure class="retrato-grande">${rigPortrait(e.rig, 300, !ok)}</figure>`, desc: ok ? e.sub : 'Ainda não visto. Siga explorando!' };
  }), { title: `Galeria de Arte · ${n}/${entries.length}`, wide: true, cls: 'menu-gallery' });
}

async function soundGallery(): Promise<void> {
  const heard = new Set(unlocked().music);
  const prev = audio.current;
  for (;;) {
    const id = await menu(MUSIC.map((m) => ({ label: heard.has(m.id) ? m.title : '???', value: m.id, icon: 'diario', right: m.where, disabled: !heard.has(m.id), desc: heard.has(m.id) ? 'Aperte para ouvir.' : 'Ainda não ouvida.' })), { title: `Galeria de Som · ${MUSIC.filter((m) => heard.has(m.id)).length}/${MUSIC.length}`, cls: 'menu-gallery' });
    if (!id) break;
    audio.play(id, 0.4);
  }
  audio.play(prev, 0.4);
}

async function bestiaryGallery(): Promise<void> {
  const met = new Set(unlocked().beasts);
  const list = Object.values(ENEMIES).filter((e) => e.id !== 'regente_reflexo');
  await browse(list.map((e) => {
    const ok = met.has(e.id);
    return { label: ok ? e.name : '???', value: e.id, thumb: face(e.rig, ok), right: ok ? `Vigor ${e.hp} · Def ${e.def}` : '', html: `<figure class="retrato-grande">${rigPortrait(e.rig, 260, !ok)}</figure>`, desc: ok ? `${e.card} — ${e.examine}` : 'Examine ou derrote esta criatura para registrá-la.' };
  }), { title: `Bestiário · ${list.filter((e) => met.has(e.id)).length}/${list.length}`, wide: true, cls: 'menu-gallery' });
}

/** Entry point from the title screen and the pause binder. */
export async function galleryMenu(credits: () => Promise<void>): Promise<void> {
  for (;;) {
    const c = await menu([
      { label: 'Arte', value: 'arte', icon: 'atlas', desc: 'Personagens e criaturas que você já viu, montados peça por peça.' },
      { label: 'Som', value: 'som', icon: 'diario', desc: 'As músicas que você já ouviu, para escutar de novo.' },
      { label: 'Bestiário', value: 'bestiario', icon: 'examinar', desc: 'Todas as criaturas do Atlas, com ficha e dica.' },
      {label:'Entre capítulos',value:'cinema',icon:'atlas',desc:'Reveja as páginas que já concluiu.'},
      { label: 'Créditos', value: 'creditos', icon: 'pena', desc: 'Quem fez o quê.' },
    ], { title: 'Galerias' });
    if (!c) return;
    sfx('ui_ok');
    if (c === 'arte') await artGallery();
    else if (c === 'som') await soundGallery();
    else if (c === 'bestiario') await bestiaryGallery();
    else if(c==='cinema'){
      const picked=await menu(pages.map((p,i)=>{const ok=unlocked().scenes.includes(String(i));return {label:ok?p[1]:'???',value:String(i),disabled:!ok,icon:'atlas'}}),{title:'Entre capítulos'});
      if(picked!==null)await interlude(Number(picked));
    }
    else await credits();
  }
}
