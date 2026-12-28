/** The pages of the Atlas while the game is paused: the team, the journey, the bag, the badges, the map, the journal, the achievements and the options. */
import { LEVEL_MARCOS } from '../battle/rules';
import { ACHIEVEMENTS } from '../core/achievements';
import { huntCount, huntDone, huntsOpen } from '../core/hunts';
import { tr } from '../core/i18n';
import { regionMap, waysOut } from '../core/mapa';
import { partner, selosUsed } from '../core/party';
import { game, type GameState } from '../core/state';
import { canFish, fishNames, gear, points, renown, stock, talents } from '../core/travel';
import { BADGES } from '../data/badges';
import { ENEMIES } from '../data/enemies';
import { type HuntDef } from '../data/hunts';
import { ITEMS, KEY_ITEMS } from '../data/items';
import { PARTNERS } from '../data/partners';
import { QUESTS } from '../data/quests';
import { RIGS } from '../data/rigs';
import { ROOMS, type RoomDef } from '../data/rooms';
import { ATLAS_TECHNIQUES, TECHNIQUES } from '../data/techniques';
import { hasAsset, texUrl } from '../render/paper';
import { rigPortrait } from './gallery';
import { fishHtml, icon } from './icons';
import { portrait } from './retrato';
import { btnHtml, gaugeHtml, markup } from './ui';

type Region = RoomDef['region'];

// ------------------------------------------------------------------ pictures

/** The photo of a place (tools/postais.cjs), or nothing when there is none. */
export const postcard = (room: string): string => (hasAsset(`plates/postal/${room}`) ? texUrl(`plates/postal/${room}`) : '');
/** A small photo of a place, for lists. */
export const photo = (room: string | undefined): string => {
  const u = room ? postcard(room) : '';
  return `<span class="mini-foto${u ? '' : ' vazia'}">${u ? `<img alt="" loading="lazy" decoding="async" src="${u}">` : ''}</span>`;
};
const lazy = (html: string): string => html.replaceAll('<img ', '<img loading="lazy" decoding="async" ');
/** The head of a character in a round frame. */
export const head = (rig: string, cls = ''): string => (RIGS[rig] ? `<span class="rosto ${cls}">${lazy(portrait(rig).outerHTML)}</span>` : '');
/** A character photographed somewhere: a print with a white border, held by tape. */
const snapshot = (figure: string, room: string, tape: string, cls = ''): string =>
  `<figure class="foto ${cls}" style="--fita:var(--ui-${tape})"><div class="foto-dentro"${postcard(room) ? ` style="background-image:url('${postcard(room)}')"` : ''}>${figure}</div></figure>`;

/** Who a resident is and where they live. Most go by the name of their figure; a few of the side stories borrow one. */
const residents = new Map<string, { rig: string; room: string }>();
export function resident(id: string): { rig: string; room: string } | null {
  if (!residents.size) for (const r of Object.values(ROOMS)) for (const n of r.npcs ?? []) for (const k of [n.id, n.rig]) if (!residents.has(k)) residents.set(k, { rig: n.rig, room: r.id });
  return residents.get(id) ?? (RIGS[id] ? { rig: id, room: '' } : null);
}
export const headOf = (id: string): string => head(resident(id)?.rig ?? '');
/** The print of somebody: at home, or in `room`. */
export function printOf(id: string, room = '', tape = 'fita_mar', cls = ''): string {
  const r = resident(id) ?? (ENEMIES[id] ? { rig: ENEMIES[id].rig, room: '' } : null);
  return r ? snapshot(rigPortrait(r.rig, 150), room || r.room, tape, cls) : '';
}
/** Things in a row, each with its picture: what a recipe takes, what a request pays. */
export const chips = (title: string, all: { icon: string; label: string; color?: string; missing?: boolean }[]): string =>
  all.length ? `<div class="fichas"><span>${tr(title)}</span>${all.map((c) => `<b class="${c.missing ? 'falta' : ''}${c.color ? ' bdg' : ''}"${c.color ? ` style="--c:${c.color}"` : ''}>${icon(c.icon)}${c.label}</b>`).join('')}</div>` : '';
/** The picture of a thing, large, for the page about it. */
export const bigIcon = (ic: string, color = ''): string => `<span class="disco grande${color ? ' bdg' : ''}"${color ? ` style="--c:${color}"` : ''}>${icon(ic)}</span>`;

export const bar = (kind: string, ic: string, label: string, v: number, max: number): string =>
  `<div class="barra ${kind}">${icon(ic)}<span>${label}</span><i style="--k:${Math.max(0, Math.min(1, v / Math.max(1, max))).toFixed(3)}"></i><b>${v}/${max}</b></div>`;

// ------------------------------------------------------------------ the team

/** Where each partner comes from: the photo is taken there. */
export const HOME: Record<string, string> = { ferrolho: 'trilha', fennec: 'oasis', andorinha: 'praca_ceu', veu: 'palco', pinca: 'praia', turfa: 'tunel', prisma: 'lago' };

const move = (ic: string, name: string, cost: string, text: string): string => `<div class="golpe">${icon(ic)}<div><b>${name}</b>${cost ? `<small>${cost}</small>` : ''}<p>${markup(text)}</p></div></div>`;

function partnerPage(): string {
  const p = partner(), s = game.state;
  if (!p) return `<section><h3>${tr('Parceiro')}</h3><p class="sub">${tr('Ninguém acompanha você ainda.')}</p></section>`;
  const moves = p.def.moves.filter((m) => m.minLevel <= p.level), KIND: Record<string, string> = { ataque: 'alvo', tecnica: 'tecnica', suporte: 'vigor' };
  const team = s.partners.length > 1 ? `<h4>${tr('Equipe')}</h4><div class="rostos">${s.partners.map((id) => `<div class="${id === s.activePartner ? 'on' : ''}" data-parceiro="${id}">${head(PARTNERS[id].rig)}<span>${PARTNERS[id].name.split(' ').pop()}</span></div>`).join('')}</div>` : '';
  return `<section><div class="ficha">${snapshot(rigPortrait(p.def.rig, 150, false, p.level), HOME[p.def.id] ?? s.room, 'fita_mar', 'dir')}
      <div class="ficha-txt"><h3>${p.def.name}</h3><p class="sub">${tr('Parceiro')} · ${tr('Nível')} ${p.level}<span class="estrelas">${[1, 2, 3].map((v) => (v <= p.level ? '★' : '☆')).join('')}</span></p>
      ${bar('vigor', 'vigor', tr('Vigor'), p.hp, p.max)}
      <p class="nota">${tr('Retalhos Raros')}: <b>${s.items.retalho_raro ?? 0}</b> · ${tr('Use na Oficina para subir de nível.')}</p></div></div>
    <div class="golpes">${move('equipe', p.def.verb, btnHtml('{y}'), p.def.verbDesc)}${moves.map((m) => move(KIND[m.kind] ?? 'tecnica', m.name, m.cost ? `${m.cost} ${tr('Tinta')}` : tr('grátis'), m.desc)).join('')}</div>${team}</section>`;
}

function teamPage(s: GameState): string {
  const st = s.stats, techs = s.techniques.map((t) => TECHNIQUES[t]).filter(Boolean), atlas = Object.values(ATLAS_TECHNIQUES).filter((t) => s.flags[t.flag]);
  return `<div class="dupla"><section><div class="ficha">${snapshot(rigPortrait('tomo', 150, false, st.nivel, s.flags.wearing), s.room, 'fita_rubi')}
      <div class="ficha-txt"><h3>Tomo Ruma</h3><p class="sub">${tr('Cartógrafo aprendiz')} · ${tr('Nível')} ${st.nivel}</p>
      ${bar('vigor', 'vigor', tr('Vigor'), st.vigor, st.vigorMax)}${bar('tinta', 'tinta', tr('Tinta'), st.tinta, st.tintaMax)}${bar('marcos', 'marcos', tr('Marcos'), st.marcos, LEVEL_MARCOS)}
      <ul class="bolsos"><li>${icon('selos')}<b>${st.selos}</b>${tr('Selos')}</li><li>${icon('folhas')}<b>${st.folhas}</b>${tr('Folhas')}</li><li>${icon('nanquim')}<b>${s.nanquim}/${s.nanquimMax}</b>${tr('Nanquim')}</li></ul></div></div>
    <h4>${tr('Técnicas')}</h4><div class="golpes">${techs.map((t) => move(t.icon, t.name, `${t.cost} ${tr('Tinta')}`, t.desc)).join('') || `<p>${tr('Nenhuma ainda.')}</p>`}</div>
    ${atlas.length ? `<h4>${tr('Técnicas de Atlas')}</h4><div class="golpes">${atlas.map((t) => move('atlas', t.name, '', t.desc)).join('')}</div>` : ''}
    ${s.flags.rosinha ? `<div class="companhia">${head('rosinha')}<p><b>Rosinha</b>Bússola do Atlas. Lê fichas de inimigos (<b>Examinar</b>) e dá dicas com o botão de dica.</p></div>` : ''}</section>${partnerPage()}</div>`;
}

// ------------------------------------------------------------------ the journey

export const broochHtml = (i: number): string => `<span class="disco"><img alt="" src="${texUrl(`traje/pin${i + 1}`)}"></span>`;

export const TALENT_ICONS = ['defender', 'tinta', 'equipe', 'vigor', 'tinteiro', 'ancora'];

function journeyPage(s: GameState): string {
  const { reg, rank, score } = renown(s), left = points(s), here = ROOMS[s.room];
  const node = (j: number): string => {
    const on = !!s.flags[`skill${j}`], free = !on && left > 0 && (j < 3 || !!s.flags[`skill${j - 3}`]);
    return `<div class="talento ${on ? 'on' : free ? 'livre' : 'preso'}"><span class="disco">${icon(TALENT_ICONS[j])}</span><b>${tr(talents[j][0])}</b><small>${markup(talents[j][1])}</small></div>`;
  };
  return `<div class="dupla"><section><figure class="foto larga" style="--fita:var(--ui-fita_ouro)"><div class="foto-dentro" style="background-image:url('${postcard(s.room)}')"></div><figcaption>${tr(here.name)}</figcaption></figure>
      <div class="posto"><b>${tr(['Visitante', 'Conhecido', 'Aliado', 'Guardião'][rank])}</b>${bar('marcos', 'selos', tr('Reputação'), Math.min(score, 12), 12)}<p>${tr(`${s.seen.length} de ${Object.keys(ROOMS).length} locais`)}${rank > (s.flags[`reward_${reg}`] || 0) ? ` · <b class="mk-stamp">${tr('Recompensa disponível!')}</b>` : ''}</p></div>
      <h4>${tr('Pescaria')}</h4><div class="fish-list">${fishNames.map((name, i) => `<div class="${s.flags[`caught${i}`] ? '' : 'nunca'}">${fishHtml(i)}<b>${tr(name)}</b><small>${stock(s, i)} ${tr('na cesta')} · ${s.flags[`caught${i}`] || 0} ${tr('capturados')}</small></div>`).join('')}</div>
      <p class="nota">${tr(canFish(s) ? 'Há peixes por aqui!' : 'Procure o Cais, o porto ou um oásis para pescar.')}</p></section>
    <section><h3>${tr('Talentos')} <small class="qty">${left} ${tr(left === 1 ? 'ponto' : 'pontos')}</small></h3>
      <div class="arvore">${[0, 1, 2].map((i) => `<div>${node(i)}<i class="${s.flags[`skill${i}`] ? 'on' : ''}"></i>${node(i + 3)}</div>`).join('')}</div>
      <p class="nota">${tr('Ganhe pontos ao subir de nível ou a cada 18 locais novos.')}</p>
      <h4>${tr('Broches')}</h4><div class="broches">${gear.map((g, i) => `<div class="${s.flags[`brooch${i}`] ? '' : 'nunca'} ${s.flags.wearing === i + 1 ? 'on' : ''}">${broochHtml(i)}<b>${tr(g)}</b><small>${tr(s.flags.wearing === i + 1 ? 'Equipado' : s.flags[`brooch${i}`] ? 'Guardado' : 'Por fabricar')}</small></div>`).join('')}</div></section></div>`;
}

// ------------------------------------------------------------------ the bag

function bagPage(s: GameState): string {
  const its = Object.entries(s.items).filter(([k, n]) => ITEMS[k] && n > 0), keys = Object.entries(s.items).filter(([k, n]) => KEY_ITEMS[k] && n > 0);
  its.sort(([a], [b]) => Number(ITEMS[b].field) - Number(ITEMS[a].field) || ITEMS[a].name.localeCompare(ITEMS[b].name));
  const card = (cls: string, ic: string, name: string, text: string, n = 0, id = ''): string => `<div class="supply ${cls}"${id ? ` data-item="${id}"` : ''}><span class="disco">${icon(ic)}</span><div><b>${name}</b><small>${markup(text)}</small></div>${n ? `<span class="qty">×${n}</span>` : ''}</div>`;
  return `<div class="dupla bag"><section class="bolsa"><h3>${tr('Bolsa')} <small class="qty">×${its.reduce((sum, [, n]) => sum + n, 0)}</small></h3>${its.map(([k, n]) => card(ITEMS[k].kind, ITEMS[k].icon, ITEMS[k].name, ITEMS[k].desc, n, k)).join('') || `<p>${tr('Vazia.')}</p>`}</section>
    <section><h3>${tr('Objetos importantes')}</h3>${keys.map(([k]) => card('chave', KEY_ITEMS[k].icon, KEY_ITEMS[k].name, KEY_ITEMS[k].desc)).join('') || `<div class="sem-nada">${icon('itens')}<p>${tr('Nenhum.')}</p></div>`}</section></div>`;
}

// ------------------------------------------------------------------ badges and achievements

function badgePage(s: GameState): string {
  const used = selosUsed(), total = s.stats.selos;
  return `<div class="inteira"><h3>${tr('Emblemas')}</h3><p class="selos-linha">${tr('Selos usados')}: <b>${used}/${total}</b> <span>${Array.from({ length: Math.min(total, 24) }, (_, i) => `<i class="${i < used ? 'on' : ''}">${icon('selos')}</i>`).join('')}</span></p>
    <div class="badge-grid">${s.badges.map((b) => { const d = BADGES[b]; return `<div class="badge ${s.equipped.includes(b) ? 'eq' : ''}" data-emblema="${b}"><span class="bdg" style="--c:${d.color}">${icon('emblemas')}</span><b>${d.name}</b><small>${d.cost} ${tr(d.cost > 1 ? 'selos' : 'selo')}</small><span>${markup(d.desc)}</span></div>`; }).join('')}</div></div>`;
}

function achievementPage(s: GameState): string {
  const got = ACHIEVEMENTS.filter((a) => s.flags[`conq_${a.id}`]).length;
  return `<div class="inteira"><h3>${tr('Conquistas')}</h3><div class="sub conta">${bar('marcos', 'emblemas', tr('Carimbos'), got, ACHIEVEMENTS.length)}${s.mode === 'dificil' ? `<b>${tr('Difícil')}</b>` : ''}${s.ngplus ? `<b>${tr('Novo Jogo+')} ${s.ngplus}</b>` : ''}</div>
    <div class="badge-grid stamps">${ACHIEVEMENTS.map((a) => { const on = !!s.flags[`conq_${a.id}`]; return `<div class="badge stamp ${on ? 'eq' : 'off'}"><span class="bdg" style="--c:${on ? a.color : '#cfc3ab'}">${icon('selos')}</span><b>${on ? a.name : '???'}</b><span>${markup(a.desc)}</span></div>`; }).join('')}</div></div>`;
}

// ------------------------------------------------------------------ the map

export const REGION_NAMES: Record<Region, string> = {
  vila: 'Vila do Compasso', porao: 'Porão da Biblioteca', bosque: 'Bosque das Lanternas', deserto: 'Deserto dos Relógios', cidade: 'Cidade Suspensa',
  teatro: 'Teatro dos Ecos', arquipelago: 'Arquipélago de Tinta', ferrovia: 'Ferrovia de Cristal', espelhos: 'Montanha dos Espelhos', arquivo: 'Arquivo do Mundo',
};
const REGIONS = Object.keys(REGION_NAMES) as Region[];
// saves from before room tracking: a region whose chapter is over counts as explored
const REGION_DONE: Record<Region, string> = { vila: 'prologo_fim', porao: 'prologo_fim', bosque: 'cap1_fim', deserto: 'cap2_fim', cidade: 'cap3_fim', teatro: 'cap4_fim', arquipelago: 'cap5_fim', ferrovia: 'cap6_fim', espelhos: 'cap7_fim', arquivo: 'cap8_fim' };

const been = (s: GameState, id: string): boolean => s.seen.includes(id) || id === s.room || !!s.flags[REGION_DONE[ROOMS[id].region]];
/** The regions of which some place is already known. */
export const knownRegions = (s: GameState): Region[] => REGIONS.filter((r) => Object.values(ROOMS).some((q) => q.region === r && been(s, q.id)));

/** Dotted trails between the photos: straight along a strip, bent when the places are not in line. */
function trails(m: ReturnType<typeof regionMap>): string {
  const at = new Map(m.spots.map((p) => [p.id, p])), taken = new Set(m.spots.map((p) => `${p.x},${p.y}`));
  return m.paths.map(({ a, b }) => {
    const p = at.get(a)!, q = at.get(b)!, x0 = p.x + 0.5, y0 = p.y + 0.42, x1 = q.x + 0.5, y1 = q.y + 0.42;
    // two places in the same strip with others between them: round the top
    const over = p.y === q.y && Math.abs(p.x - q.x) > 1 && taken.has(`${Math.min(p.x, q.x) + 1},${p.y}`);
    return over ? `M${x0} ${y0}C${x0} ${y0 - 0.95} ${x1} ${y0 - 0.95} ${x1} ${y1}` : p.x === q.x || p.y === q.y ? `M${x0} ${y0}L${x1} ${y1}` : `M${x0} ${y0}C${x0} ${(y0 + y1) / 2 + 0.06} ${x1} ${(y0 + y1) / 2 + 0.06} ${x1} ${y1}`;
  }).map((d) => `<path d="${d}"/>`).join('');
}

function mapPage(s: GameState, shown: Region): string {
  const m = regionMap(shown), R = shown, inR = m.spots.map((p) => p.id), seen = (id: string): boolean => been(s, id);
  // a place next to one you've been to shows its name (you can see the way there); farther ones stay unexplored
  const near = new Set(Object.keys(ROOMS).filter(seen).flatMap((id) => waysOut(id).map((w) => w.to)));
  const name = (id: string): string => (seen(id) || near.has(id) ? tr(ROOMS[id].name) : '???');
  const card = (p: { id: string; x: number; y: number }, i: number): string => {
    const on = seen(p.id), u = on ? postcard(p.id) : '', here = p.id === s.room;
    return `<div class="postal${here ? ' aqui' : ''}${on ? '' : ' vazio'}" data-lugar="${p.id}" style="--x:${p.x};--y:${p.y};--t:${((i * 37) % 5) - 2}"><div class="vista">${u ? `<img alt="" loading="lazy" decoding="async" src="${u}">` : '<span>?</span>'}</div><b>${name(p.id)}</b>${here ? `<span class="voce">${head('tomo')}</span>` : ''}</div>`;
  };
  // the compass goes where there is no place: at the right end first
  const taken = new Set(m.spots.map((p) => `${p.x},${p.y}`)), free = Array.from({ length: m.w * m.h }, (_, i) => ({ x: i % m.w, y: Math.floor(i / m.w) })).filter((c) => !taken.has(`${c.x},${c.y}`)).sort((a, b) => b.x - a.x || Math.abs(b.y - m.h / 2) - Math.abs(a.y - m.h / 2))[0];
  // the ways to other regions, both the ones that start here and the ones that lead back here; a real entrance before a side cellar
  const links = Object.keys(ROOMS).filter(seen).flatMap((id) => waysOut(id).map((w) => ({ from: id, to: w.to }))).flatMap((l) => (ROOMS[l.from].region === R ? [{ id: l.from, far: l.to }] : ROOMS[l.to].region === R ? [{ id: l.to, far: l.from }] : [])).filter((l) => ROOMS[l.far].region !== R);
  const out = REGIONS.flatMap((reg) => links.filter((l) => ROOMS[l.far].region === reg).sort((a, b) => waysOut(b.far).length - waysOut(a.far).length).slice(0, 1).map((l) => ({ id: l.id, reg })));
  const pages = ['prologo_fim', 'cap1_fim', 'cap2_fim', 'cap3_fim', 'cap4_fim', 'cap5_fim', 'cap6_fim', 'cap7_fim', 'cap8_fim'].map((f) => !!s.flags[f]);
  const known = knownRegions(s);
  return `<div class="inteira atlas"><div class="mapa-faixa"><div class="mapa-topo"><h3>${tr(REGION_NAMES[R])}</h3><p class="sub">${tr('lugares explorados')}: <b>${inR.filter(seen).length}/${inR.length}</b></p>
      <div class="folhas-atlas" title="${tr('Páginas do Atlas restauradas')}"><span>${tr('Páginas')}</span>${pages.map((on) => `<i class="${on ? 'on' : ''}">${icon('pagina')}</i>`).join('')}<b>${pages.filter(Boolean).length}/9</b></div></div>
    ${known.length > 1 ? `<div class="regioes">${known.map((r) => `<button type="button" data-regiao="${r}" class="${r === R ? 'on' : ''}">${r === ROOMS[s.room].region ? icon('tatica') : ''}${tr(REGION_NAMES[r])}</button>`).join('')}</div>` : ''}</div>
    <div class="mapa" style="--w:${m.w};--h:${m.h}"><svg viewBox="0 0 ${m.w} ${m.h}" preserveAspectRatio="none" aria-hidden="true"><g class="sombra">${trails(m)}</g><g>${trails(m)}</g></svg>
      ${free ? `<div class="rosa" style="--x:${free.x};--y:${free.y}"></div>` : ''}${m.spots.map(card).join('')}</div>
    ${out.length ? `<p class="saidas">${out.map((e) => `<span>${icon('marcos')}<b>${tr(REGION_NAMES[e.reg])}</b> · ${tr(ROOMS[e.id].name)}</span>`).join('')}</p>` : ''}</div>`;
}

// ------------------------------------------------------------------ the journal

export function objective(): string {
  const f = game.state.flags;
  if (!f.intro) return 'Conhecer a Vila do Compasso.';
  if (!f.pena) return 'Buscar a *Pena de Cartógrafo* na Oficina da Mestra Odila, na Rua da Oficina.';
  if (!f.ponte_rua) return 'Redesenhar o *rasgo* da Rua da Oficina com a Pena.';
  if (!f.porao_liberado) return 'Falar com *Dona Brochura* no Largo da Biblioteca.';
  if (!f.portao_aberto) return 'Atravessar o Porão da Biblioteca e abrir o *portão* dos arquivos.';
  if (!f.chefe_prologo) return 'Enfrentar quem se esconde na *Câmara do Casulo*.';
  if (!f.prologo_fim) return 'Devolver a *Página da Vila* ao monumento da Praça.';
  return 'Prólogo concluído! O caminho para o *Bosque das Lanternas* abre no Capítulo 1.';
}

/** The Caçadas, open ones first, with progress and reward. */
function hunts(): string {
  const list = huntsOpen().sort((a, b) => Number(huntDone(a)) - Number(huntDone(b)) || b.chapter - a.chapter);
  if (!list.length) return '';
  const faces = (h: HuntDef): string => h.targets.slice(0, 4).map((id) => (game.state.bestiary.includes(id) ? head(ENEMIES[id]?.rig ?? '') : `<span class="rosto vazio">?</span>`)).join('');
  const card = (h: HuntDef): string => (huntDone(h) ? `<div class="tarefa feita"><b>✔ ${h.title}</b></div>`
    : `<div class="tarefa caca"><div class="alvos">${faces(h)}</div><div><b>${h.title}</b><small>${markup(`Derrote: ${h.targets.map((id) => tr(ENEMIES[id]?.name ?? id)).join(', ')}`)}<br>${markup(`Onde: ${h.where}`)}</small>${bar('caca', 'alvo', '', huntCount(h), h.count)}<small>${markup(`Recompensa: ${h.marcos} Marcos e ${h.folhas} Folhas`)}</small></div></div>`);
  return `<h4>${tr('Caçadas')}</h4>${list.map(card).join('')}`;
}

function journalPage(s: GameState, time: string): string {
  const best = s.bestiary.map((b) => ENEMIES[b]).filter(Boolean), quests = Object.entries(s.quests).sort((a, b) => Number(a[1] === 'feita') - Number(b[1] === 'feita'));
  const quest = ([q, st]: [string, string]): string => { const d = QUESTS[q]; return st === 'feita' ? `<div class="tarefa feita"><b>✔ ${d?.title ?? q}</b></div>` : `<div class="tarefa">${d ? headOf(d.giver) : ''}<div><b>${d?.title ?? q}</b><small>${markup(d?.desc ?? '')}</small></div></div>`; };
  return `<div class="dupla"><section><div class="bilhete"><h3>${tr('Objetivo')}</h3><p>${markup(objective())}</p></div>
      <h4>${tr('Pedidos')}</h4>${quests.map(quest).join('') || `<p class="nota">${tr('Nenhum pedido aceito. Veja o Quadro de Pedidos na Praça.')}</p>`}${hunts()}
      <h4>${tr('Tempo de jogo')}</h4><p>${time}</p></section>
    <section><h3>${tr('Bestiário')} <small class="qty">${best.length}</small></h3>${best.map((e) => `<div class="besta">${head(e.rig, 'quadro')}<div><b>${e.name}</b><span class="dados">${icon('vigor')}${e.hp}${icon('alvo')}${e.atk}${icon('defender')}${e.def}</span><small>${markup(e.card)}</small></div></div>`).join('') || `<p class="nota">${tr('Examine inimigos com a Rosinha para preencher.')}</p>`}</section></div>`;
}

// ------------------------------------------------------------------ all of them

export interface PageExtras { region: Region; time: string; options: { label: string; value: string; right?: string; icon?: string; gauge?: number }[] }

export function pageHtml(id: string, x: PageExtras): string {
  const s = game.state;
  if (id === 'equipe') return teamPage(s);
  if (id === 'viagem') return journeyPage(s);
  if (id === 'itens') return bagPage(s);
  if (id === 'emblemas') return badgePage(s);
  if (id === 'atlas') return mapPage(s, x.region);
  if (id === 'diario') return journalPage(s, x.time);
  if (id === 'conquistas') return achievementPage(s);
  return `<div class="inteira"><h3>${tr('Opções')}</h3><div class="ajustes">${x.options.map((o) => `<div data-opcao="${o.value}">${icon(o.icon ?? 'opcoes')}<b>${tr(o.label)}</b>${o.gauge !== undefined ? gaugeHtml(o.gauge) : o.right ? `<span>${markup(o.right)}</span>` : ''}</div>`).join('')}</div></div>`;
}
