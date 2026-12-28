/** Pause binder (fichário), options with key remapping, save slots, touch controls. */
import { tripMenu, directions } from './travel';
import {backups} from './backup';
import { HOME, bar, bigIcon, chips, head, headOf, knownRegions, pageHtml, photo, printOf } from './paginas';
import { input, RUN_PUSH, BUTTONS, keyName, DEFAULT_KEYS, type Btn } from '../core/input';
import { audio, sfx } from '../core/audio';
import { game, saveOptions, readSlot, writeSlot, SLOTS, effectiveQuality, type GameState } from '../core/state';
import { getLang, tr } from '../core/i18n';

/** Display hooks the boot code fills in (the view lives in main). */
export const display = { setQuality: (_q: 'alta' | 'leve'): void => undefined };

const canFullscreen = (): boolean => !!document.documentElement.requestFullscreen;
/** Asks the service worker to store every file; progress shows as toasts. */
function cacheAll(): void {
  const sw = navigator.serviceWorker;
  if (!sw?.controller) return;
  const onMsg = (e: MessageEvent): void => {
    const d = e.data as { type?: string; done?: number; total?: number; failed?: number };
    if (d?.type !== 'cache-progress') return;
    if (d.done === d.total) { toast(d.failed?'Download incompleto. Confira a conexão e tente novamente.':'Atlas disponível offline.'); sw.removeEventListener('message', onMsg); }
    else if ((d.done ?? 0) % 250 === 0) toast(`Baixando… ${Math.round(((d.done ?? 0) / (d.total ?? 1)) * 100)}%`);
  };
  sw.addEventListener('message', onMsg);
  sw.controller.postMessage({ type: 'cache-all' });
  toast('Baixando o Atlas para jogar offline…');
}

/** Full screen, and on phones lock to landscape where the browser allows it. */
export async function toggleFullscreen(): Promise<void> {
  try {
    if (document.fullscreenElement) { await document.exitFullscreen(); return; }
    await document.documentElement.requestFullscreen({ navigationUI: 'hide' });
    const o = screen.orientation as ScreenOrientation & { lock?: (o: string) => Promise<void> };
    await o.lock?.('landscape').catch(() => undefined);
  } catch { /* not allowed here (iOS Safari, iframes) */ }
}
import { ROOMS } from '../data/rooms';
import { ITEMS, KEY_ITEMS } from '../data/items';
import { test } from '../core/cond';
import { ui, el, menu, markup, toast, type Layer, type MenuItem, confirm, btnHtml, NAMES } from './ui';
import { icon } from './icons';
import { hud } from './hud';
import { BADGES } from '../data/badges';
import { SHOPS } from '../data/shops';
import { QUESTS } from '../data/quests';
import { PARTNERS } from '../data/partners';
import { toggleBadge, selosUsed, partner, setPartnerHp } from '../core/party';
import { RECIPES, type Recipe } from '../data/recipes';

const fmtTime = (s: number): string => { const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60); return `${h}h${String(m).padStart(2, '0')}`; };

export function slotLabel(s: GameState | null): string {
  if (!s) return '— página em branco —';
  return `${ROOMS[s.room]?.name ?? s.room} · Nível ${s.stats.nivel} · ${fmtTime(s.playTime)}${s.mode === 'dificil' ? ` · ${tr('Difícil')}` : ''}${s.ngplus ? ` · NG+${s.ngplus > 1 ? s.ngplus : ''}` : ''}`;
}

/** A notebook in a list, with the photo of the place where it was closed. */
export function slotItem(n: number): MenuItem<number> {
  const s = readSlot(n);
  return { label: `Caderno ${n}`, value: n, thumb: photo(s?.room), note: slotLabel(s) };
}

/** Choose a slot to write. Resolves true if saved. */
export async function saveSlots(): Promise<boolean> {
  const items: MenuItem<number>[] = SLOTS.map((n) => slotItem(n));
  const n = await menu(items, { title: 'Salvar em qual caderno?', cls: 'menu-slots', start: game.slot - 1 });
  if (n === null) return false;
  if (readSlot(n) && n !== game.slot && !(await confirm('Escrever por cima deste caderno?'))) return false;
  game.slot = n;
  writeSlot(n, game.state);
  sfx('salvou');
  toast('Progresso salvo no *Marcador*!', 'salvar');
  return true;
}

// ------------------------------------------------------------------ pause binder

export function pauseMenu(onTitle: () => void): Promise<void> {
  return new Promise((resolve) => {
    const tabs = [
      { id: 'equipe', label: 'Equipe', ic: 'equipe' },
      { id: 'viagem', label: 'Viagem', ic: 'pena' },
      { id: 'itens', label: 'Itens', ic: 'itens' },
      ...(game.state.badges.length ? [{ id: 'emblemas', label: 'Emblemas', ic: 'emblemas' }] : []),
      { id: 'atlas', label: 'Atlas', ic: 'atlas' },
      { id: 'diario', label: 'Diário', ic: 'diario' },
      { id: 'conquistas', label: 'Conquistas', ic: 'selos' },
      { id: 'opcoes', label: 'Opções', ic: 'opcoes' },
    ];
    let tab = 0, shown = -1, region = ROOMS[game.state.room].region;
    const box = el('div', 'binder');
    const tabBar = el('div', 'binder-tabs');
    // the open Atlas: leather and brass around two pages
    const book = el('div', 'binder-livro');
    const page = el('div', 'binder-page');
    const down = el('button', 'binder-mais');
    down.type = 'button'; down.tabIndex = -1; down.setAttribute('aria-label', tr('Rolar'));
    down.addEventListener('click', () => page.scrollBy({ top: page.clientHeight * 0.75, behavior: 'smooth' }));
    book.append(page, el('div', 'binder-cantos'), down);
    const more = (): void => { book.classList.toggle('mais', page.scrollHeight - page.scrollTop - page.clientHeight > 12); };
    page.addEventListener('scroll', more, { passive: true });
    // footer: tappable buttons (the touch A/B pad is covered by the binder), plus the key hint on keyboards
    const foot = el('div', 'binder-foot');
    const keyHint = el('span', 'bf-keys', '<span><kbd class="seta">←</kbd><kbd class="seta">→</kbd> trocar aba</span><span><kbd class="seta">↑</kbd><kbd class="seta">↓</kbd> rolar</span>');
    const actBtn = el('button', 'bf-btn bf-act', ''), nextBtn = el('button', 'bf-btn', ''), closeBtn = el('button', 'bf-btn', '');
    for (const b of [actBtn, nextBtn, closeBtn]) b.type = 'button';
    foot.append(keyHint, actBtn, nextBtn, closeBtn);
    const xBtn = el('button', 'binder-x', '✕');
    xBtn.type = 'button'; xBtn.setAttribute('aria-label', tr('Fechar'));
    const ACTION: Record<string, string> = { viagem: 'Atividades', atlas: 'Traçar rota', itens: 'Usar item', emblemas: 'Equipar emblemas', opcoes: 'Abrir opções' };
    const action = (): string => (tabs[tab].id === 'equipe' && game.state.partners.length > 1 ? 'Trocar parceiro' : ACTION[tabs[tab].id] ?? '');
    tabs.forEach((t, i) => {
      const b = el('button', 'tab', `${icon(t.ic)}<span>${t.label}</span>`);
      b.type = 'button'; b.dataset.aba = t.id;
      b.addEventListener('click', () => { if (busy || tab === i) return; tab = i; sfx('ui_page'); render(); });
      tabBar.appendChild(b);
    });
    box.append(tabBar, book, foot, xBtn);
    const render = (): void => {
      const id = tabs[tab].id, turned = shown !== tab, top = page.scrollTop, act = action();
      [...tabBar.children].forEach((c, i) => c.classList.toggle('on', i === tab));
      tabBar.children[tab].scrollIntoView({ block: 'nearest', inline: 'nearest' });
      if (turned && !game.options.reduceShake) page.animate([{ opacity: 0.55, transform: 'perspective(900px) rotateY(-6deg)' }, { opacity: 1, transform: 'none' }], { duration: 230 });
      page.innerHTML = pageHtml(id, { region, time: fmtTime(game.state.playTime), options: id === 'opcoes' ? optionItems(true) : [] });
      page.dataset.aba = id;
      shown = tab;
      page.scrollTop = turned ? 0 : top;
      if (turned && id === 'atlas') page.querySelector('.postal.aqui')?.scrollIntoView({ block: 'center', inline: 'center' });
      more();
      actBtn.innerHTML = act ? `<span>${btnHtml('{a}')} ${act}</span>` : '';
      actBtn.style.display = act ? '' : 'none';
      nextBtn.innerHTML = `<span>${btnHtml('{x}')} Outra região</span>`;
      nextBtn.style.display = id === 'atlas' && knownRegions(game.state).length > 1 ? '' : 'none';
      closeBtn.innerHTML = `<span>${btnHtml('{b}')} Fechar</span>`;
    };
    let busy = false;
    /** What the page does; `on` is what was tapped on it, if anything. */
    const open = async (on?: HTMLElement): Promise<void> => {
      const id = tabs[tab].id, s = game.state;
      busy = true;
      if (id === 'viagem') await tripMenu(on?.closest('.arvore') ? 'skills' : on?.closest('.broches') ? 'forge' : undefined);
      else if (id === 'atlas') await directions(on?.closest<HTMLElement>('.postal')?.dataset.lugar);
      else if (id === 'itens') await useFieldItem(on?.closest<HTMLElement>('.supply')?.dataset.item);
      else if (id === 'equipe' && s.partners.length > 1) await switchPartner(on?.closest<HTMLElement>('[data-parceiro]')?.dataset.parceiro);
      else if (id === 'emblemas') { const b = on?.closest<HTMLElement>('.badge')?.dataset.emblema; if (b) wearBadge(b); else await badgeMenu(); }
      else if (id === 'opcoes') { const r = await optionsMenu(true, on?.closest<HTMLElement>('[data-opcao]')?.dataset.opcao); if (r === 'titulo') { close(); onTitle(); return; } }
      render();
      busy = false;
    };
    const go = (r: string): void => { region = r as typeof region; sfx('ui_page'); render(); };
    const nextRegion = (): void => { const all = knownRegions(game.state); if (all.length > 1) go(all[(all.indexOf(region) + 1) % all.length]); };
    const close = (): void => { ui.pop(layer); audio.setDuck(1); resolve(); };
    const layer: Layer = {
      blocking: true, el: box,
      update: (dt) => {
        if (busy) return;
        if (input.pressed('left')) { tab = (tab - 1 + tabs.length) % tabs.length; sfx('ui_page'); render(); }
        else if (input.pressed('right')) { tab = (tab + 1) % tabs.length; sfx('ui_page'); render(); }
        else if (input.pressed('a')) { if (action()) void open(); }
        else if (input.pressed('x') && tabs[tab].id === 'atlas') nextRegion();
        else if (input.pressed('b') || input.pressed('start')) { sfx('ui_back'); close(); }
        else if (input.held('down') || input.held('up')) page.scrollTop += (input.held('down') ? 1 : -1) * Math.max(2, 640 * dt);
      },
    };
    page.addEventListener('click', (e) => {
      const on = e.target as HTMLElement, id = tabs[tab].id, r = on.closest<HTMLElement>('[data-regiao]')?.dataset.regiao;
      if (busy) return;
      if (r) { go(r); return; }
      // each page answers only where it has something to do: what is tapped is what opens
      const live: Record<string, string> = { equipe: '.dupla > section:last-child', viagem: '.arvore, .broches, .fish-list', itens: '.bolsa', emblemas: '.badge', atlas: '.postal:not(.vazio)', opcoes: '[data-opcao]' };
      if (live[id] && action() && on.closest(live[id])) { sfx('ui_ok'); void open(on); }
    });
    actBtn.addEventListener('click', (e) => { e.stopPropagation(); if (!busy) { sfx('ui_ok'); void open(); } });
    nextBtn.addEventListener('click', (e) => { e.stopPropagation(); if (!busy) nextRegion(); });
    const tapClose = (e: Event): void => { e.stopPropagation(); if (!busy) { sfx('ui_back'); close(); } };
    closeBtn.addEventListener('click', tapClose); xBtn.addEventListener('click', tapClose);
    audio.setDuck(0.5);
    sfx('fichario');
    ui.push(layer);
    input.consume();
    render();
  });
}

async function switchPartner(tapped?: string): Promise<void> {
  if (game.state.guest) { toast(`*${PARTNERS[game.state.guest].name}* está acompanhando você nesta missão. Termine a missão para trocar.`, 'equipe'); sfx('erro'); return; }
  const id = tapped ?? await menu(game.state.partners.map((p) => ({ label: PARTNERS[p].name, value: p, thumb: head(PARTNERS[p].rig), right: p === game.state.activePartner ? 'Ativo' : '', html: printOf(p, HOME[p]), desc: PARTNERS[p].verbDesc, foot: PARTNERS[p].verb })), { title: 'Parceiro ativo', wide: true, act: 'Chamar', start: Math.max(0, game.state.partners.indexOf(game.state.activePartner ?? '')) });
  if (!id || id === game.state.activePartner) return;
  game.state.activePartner = id;
  sfx('ui_ok');
  toast(`*${PARTNERS[id].name}* agora acompanha você.`, 'equipe');
  partnerChanged?.();
}
export let partnerChanged: (() => void) | null = null;
export function onPartnerChanged(f: () => void): void { partnerChanged = f; }

/** Loads a saved badge set: unequips everything, then equips the set in order while Selos last. */
function loadLoadout(i: number): number {
  for (const b of [...game.state.equipped]) toggleBadge(b);
  let n = 0;
  for (const b of game.state.loadouts[i] ?? []) if (game.state.badges.includes(b) && toggleBadge(b)) n++;
  return n;
}

async function loadoutMenu(i: number): Promise<void> {
  const set = game.state.loadouts[i] ?? [];
  const names = set.map((b) => BADGES[b]?.name).filter(Boolean).join(', ') || tr('vazio');
  const v = await menu([
    { label: 'Usar este conjunto', value: 'load', icon: 'emblemas', desc: names, disabled: !set.length },
    { label: 'Guardar os emblemas atuais aqui', value: 'save', icon: 'salvar', desc: game.state.equipped.map((b) => BADGES[b].name).join(', ') || tr('nenhum equipado') },
  ], { title: `Conjunto ${i + 1}` });
  if (v === 'load') { const n = loadLoadout(i); sfx('carimbo_ui'); hud.refresh(); toast(n < set.length ? `Conjunto ${i + 1}: ${n} de ${set.length} emblemas (Selos insuficientes)` : `Conjunto ${i + 1} equipado!`, 'emblemas'); }
  else if (v === 'save') { game.state.loadouts[i] = [...game.state.equipped]; sfx('carimbo_ui'); toast(`Conjunto ${i + 1} guardado.`, 'emblemas'); }
}

function wearBadge(id: string): void {
  if (toggleBadge(id)) { sfx('carimbo_ui'); hud.refresh(); }
  else { sfx('erro'); toast('Selos insuficientes. Tire outro emblema ou suba de nível.'); }
}

async function badgeMenu(): Promise<void> {
  let start = 0;
  game.state.loadouts ??= [[], [], []];
  for (;;) {
    const st = game.state.stats;
    const sets: MenuItem<string>[] = [0, 1, 2].map((i) => ({ label: `Conjunto ${i + 1}`, value: `set:${i}`, icon: 'salvar', right: `${game.state.loadouts[i]?.length ?? 0}`, desc: (game.state.loadouts[i] ?? []).map((b) => BADGES[b]?.name).join(', ') || 'Vazio: guarde aqui os emblemas que estão equipados.' }));
    const items: MenuItem<string>[] = [...sets.map((i) => ({ ...i, html: bigIcon('salvar'), act: 'Abrir' })), ...game.state.badges.map((b) => ({ label: BADGES[b].name, value: b, thumb: `<span class="bdg" style="--c:${BADGES[b].color}">${icon('emblemas')}</span>`, right: `${game.state.equipped.includes(b) ? '✔ ' : ''}${BADGES[b].cost}`, rightIcon: 'selos', html: bigIcon('emblemas', BADGES[b].color), desc: BADGES[b].desc, act: game.state.equipped.includes(b) ? 'Tirar' : 'Equipar' }))];
    const v = await menu(items, { title: `Emblemas · Selos ${selosUsed()}/${st.selos}`, wide: true, start });
    if (!v) return;
    start = items.findIndex((i) => i.value === v);
    if (v.startsWith('set:')) { await loadoutMenu(+v.slice(4)); continue; }
    wearBadge(v);
  }
}

/** Whoever is behind the counter: their print and what they say. */
export const keeper = (id: string, line: string): string => `<div class="balcao">${printOf(id, game.state.room, 'fita_rubi')}<p>${markup(line)}</p></div>`;

/** Shop: buy items and badges with Folhas. */
export async function shopMenu(id: string): Promise<void> {
  const sh = SHOPS[id];
  let start = 0;
  for (;;) {
    const f = game.state.stats.folhas;
    const items: MenuItem<string>[] = [
      ...sh.items.map((i) => ({ label: ITEMS[i].name, value: `i:${i}`, icon: ITEMS[i].icon, right: `${ITEMS[i].price}`, rightIcon: 'folhas', html: bigIcon(ITEMS[i].icon), desc: ITEMS[i].desc, foot: `Você tem ${game.state.items[i] ?? 0}.`, disabled: f < ITEMS[i].price })),
      ...sh.badges.filter((b) => !game.state.badges.includes(b)).map((b) => ({ label: `Emblema: ${BADGES[b].name}`, value: `b:${b}`, thumb: `<span class="bdg" style="--c:${BADGES[b].color}">${icon('emblemas')}</span>`, right: `${BADGES[b].price}`, rightIcon: 'folhas', html: bigIcon('emblemas', BADGES[b].color), desc: BADGES[b].desc, foot: `Usa ${BADGES[b].cost} selo(s).`, disabled: f < BADGES[b].price })),
    ];
    const v = await menu(items, { title: `${sh.name} · [[ic:folhas]] ${f}`, wide: true, act: 'Comprar', side: keeper(sh.owner, sh.greet), start });
    if (!v) return;
    start = items.findIndex((i) => i.value === v);
    const [kind, key] = v.split(':');
    if (kind === 'i') { game.state.stats.folhas -= ITEMS[key].price; game.state.items[key] = (game.state.items[key] ?? 0) + 1; toast(`Comprou *${ITEMS[key].name}*.`, ITEMS[key].icon); }
    else { game.state.stats.folhas -= BADGES[key].price; game.state.badges.push(key); toast(`Comprou o emblema *${BADGES[key].name}*!`, 'emblemas'); }
    sfx('folha');
    hud.refresh();
  }
}

const prize = (r: (typeof QUESTS)[string]['reward']): Parameters<typeof chips>[1] => [
  ...(r.folhas ? [{ icon: 'folhas', label: String(r.folhas) }] : []),
  ...Object.entries(r.items ?? {}).map(([k, n]) => ({ icon: ITEMS[k]?.icon ?? KEY_ITEMS[k]?.icon ?? 'itens', label: `${tr(ITEMS[k]?.name ?? KEY_ITEMS[k]?.name ?? k)}${n > 1 ? ` ×${n}` : ''}` })),
  ...(r.badge && BADGES[r.badge] ? [{ icon: 'emblemas', label: tr(BADGES[r.badge].name), color: BADGES[r.badge].color }] : []),
];

/** Quadro de Pedidos: read and accept side missions. */
export async function questBoard(): Promise<void> {
  // quests that begin in a scene (talk: true) only show up once started there
  const avail = Object.values(QUESTS).filter((q) => q.chapter <= Math.max(1, game.state.chapter) && (!q.talk || game.state.quests[q.id]));
  let start = 0;
  for (;;) {
    const items: MenuItem<string>[] = avail.map((q) => {
      const st = game.state.quests[q.id];
      return { label: q.title, value: q.id, thumb: headOf(q.giver) || icon('diario'), html: printOf(q.giver), right: st === 'feita' ? 'Feito ✔' : st === 'ativa' ? 'Aceito' : 'Novo', desc: q.desc, foot: `Pedido de ${PARTNER_NAMES[q.giver] ?? q.giver}.`, extra: chips('Recompensa', prize(q.reward)), act: st ? '' : 'Aceitar' };
    });
    const v = await menu(items, { title: 'Quadro de Pedidos', wide: true, start });
    if (!v) return;
    start = items.findIndex((i) => i.value === v);
    if (!game.state.quests[v]) { game.state.quests[v] = 'ativa'; sfx('carimbo_ui'); toast(`Pedido aceito: *${QUESTS[v].title}*`, 'diario'); }
  }
}

const PARTNER_NAMES: Record<string, string> = { ...NAMES, tecla: 'Tecla', brochura: 'Dona Brochura', lume: 'Lume', gaspar: 'Seu Gaspar', ...Object.fromEntries(Object.values(PARTNERS).map((p) => [p.id, p.name])) };

/** How Tomo and the partner are, above the bag. */
function gauges(): string {
  const s = game.state.stats, p = partner();
  return `<div class="estado">${head('tomo')}<div>${bar('vigor', 'vigor', tr('Vigor'), s.vigor, s.vigorMax)}${bar('tinta', 'tinta', tr('Tinta'), s.tinta, s.tintaMax)}</div>${p ? `${head(p.def.rig)}<div>${bar('vigor', 'vigor', tr('Vigor'), p.hp, p.max)}</div>` : ''}</div>`;
}

async function useFieldItem(tapped?: string): Promise<void> {
  const its = Object.entries(game.state.items).filter(([k, n]) => ITEMS[k]?.field && n > 0);
  if (tapped && !ITEMS[tapped]?.field) { sfx('erro'); toast(`*${ITEMS[tapped]?.name ?? ''}* só serve em batalha.`, ITEMS[tapped]?.icon); return; }
  if (!its.length) { sfx('erro'); return; }
  const id = await menu(its.map(([k, n]) => ({ label: ITEMS[k].name, value: k, icon: ITEMS[k].icon, right: `×${n}`, html: bigIcon(ITEMS[k].icon), desc: ITEMS[k].desc })), { title: 'Usar item', wide: true, act: 'Usar', side: gauges(), start: Math.max(0, its.findIndex(([k]) => k === tapped)) });
  if (!id) return;
  const it = ITEMS[id], st = game.state.stats;
  const pt = partner();
  if (it.partner === 'only') {
    if (!pt) { toast('Nenhum parceiro na equipe.'); sfx('erro'); return; }
    if (pt.hp >= pt.def.hp[pt.level - 1]) { toast('Já está no máximo.'); sfx('erro'); return; }
  } else if ((it.heal && st.vigor >= st.vigorMax && !it.tinta && !(it.partner === 'also' && pt && pt.hp < pt.def.hp[pt.level - 1])) || (it.tinta && st.tinta >= st.tintaMax && !it.heal)) { toast('Já está no máximo.'); sfx('erro'); return; }
  game.state.items[id]--;
  if (it.heal && it.partner && pt) setPartnerHp(pt.hp + it.heal);
  if (it.heal && it.partner !== 'only') st.vigor = Math.min(st.vigorMax, st.vigor + it.heal);
  if (it.tinta) st.tinta = Math.min(st.tintaMax, st.tinta + it.tinta);
  sfx('cura');
  hud.refresh();
  toast(`Usou *${it.name}*.`, it.icon);
}

// ------------------------------------------------------------------ options


function optionItems(inGame: boolean): MenuItem<string>[] {
  const o = game.options;
  return [
    { label: 'Música', value: 'music', icon: 'musica', gauge: o.music, desc: '← → ajusta. Ou toque na barra.' },
    { label: 'Efeitos', value: 'sfx', icon: 'alvo', gauge: o.sfx, desc: '← → ajusta. Ou toque na barra.' },
    { label: 'Vozes de lápis', value: 'voice', icon: 'pena', gauge: o.voice, desc: 'Os "blips" de fala de cada personagem.' },
    {label:'Cópias de segurança',value:'backup', icon: 'salvar', act: 'Abrir', desc:'Exporte cadernos aqui. Importe ou recupere pelo menu inicial em Opções.'},
    {label:'Clima e horário',value:'weather', icon: 'folhas',right:['Dinâmico','Dia','Pôr do sol','Noite','Chuva','Tempestade','Névoa'][o.weather??0]},
    { label: 'Janela de precisão', value: 'precision', icon: 'bussola', right: { normal: 'Normal', ampla: 'Ampla', assistida: 'Assistida' }[o.precision], desc: '*Ampla* alarga as janelas de tempo. *Assistida* acerta todos os comandos automaticamente. Também deixa os holofotes do mapa menos atentos.' },
    { label: 'Tamanho do texto', value: 'text', icon: 'diario', right: { normal: 'Normal', grande: 'Grande', enorme: 'Enorme' }[o.textSize] },
    { label: 'Velocidade do texto', value: 'speed', icon: 'fugir', right: o.textSpeed >= 2 ? 'Rápida' : o.textSpeed <= 0.6 ? 'Lenta' : 'Normal' },
    { label: 'Alto contraste', value: 'contrast', icon: 'tatica', right: o.contrast ? 'Ligado' : 'Desligado' },
    { label: 'Reduzir tremor de câmera', value: 'shake', icon: 'defender', right: o.reduceShake ? 'Ligado' : 'Desligado' },
    { label: 'Qualidade gráfica', value: 'quality', icon: 'oculos', right: { auto: `Automática (${effectiveQuality('auto') === 'leve' ? 'leve' : 'alta'})`, alta: 'Alta', leve: 'Leve' }[o.quality], desc: '*Leve* desenha em resolução menor (até 1,5×) e sem sombras: mais fluido em celulares. As sombras mudam ao recarregar a página.' },
    ...(canFullscreen() ? [{ label: 'Tela cheia', value: 'fullscreen', icon: 'tela', right: document.fullscreenElement ? 'Ligada' : 'Desligada', desc: 'No celular, também trava a tela na horizontal.' }] : []),
    ...(navigator.serviceWorker?.controller ? [{ label: 'Baixar para jogar offline', value: 'offline', icon: 'itens', act: 'Baixar', desc: 'Guarda todas as artes, músicas e sons no aparelho (cerca de 100 MB).' }] : []),
    { label: 'Idioma / Language', value: 'lang', icon: 'idioma', right: getLang() === 'en' ? 'English' : 'Português', desc: 'Português ou English. O jogo recarrega a tela (o progresso salvo no Marcador continua).' },
    { label: 'Remapear teclado', value: 'keys', icon: 'opcoes', act: 'Abrir', desc: 'Escolha a tecla principal de cada ação.' },
    ...(inGame ? [{ label: 'Voltar ao título', value: 'titulo', icon: 'fugir', act: 'Voltar', desc: 'O progresso desde o último Marcador será perdido.' }] : []),
  ];
}

export async function optionsMenu(inGame: boolean, from?: string): Promise<string | null> {
  const o = game.options;
  let start = Math.max(0, optionItems(inGame).findIndex((i) => i.value === from));
  for (;;) {
    const items = optionItems(inGame);
    const lr = (dir: number, key: string): void => {
      const step = (v: number): number => Math.round(Math.min(1, Math.max(0, v + dir * 0.1)) * 10) / 10;
      if (key === 'music') { o.music = step(o.music); audio.refresh(); }
      else if (key === 'sfx') { o.sfx = step(o.sfx); sfx('ui_move'); }
      else if (key === 'voice') { o.voice = step(o.voice); audio.voice('rosinha'); }
      else return;
      saveOptions(o);
    };
    let focus = start;
    const res = await new Promise<string | null>((resolve) => {
      let live = true;
      const hook: Layer = { blocking: false, update: () => { if (!live) return; if (input.pressed('left')) { lr(-1, items[focus].value); refresh(); } if (input.pressed('right')) { lr(1, items[focus].value); refresh(); } } };
      const gauges = (): HTMLElement[] => [...document.querySelectorAll<HTMLElement>('.menu-options .nivel')];
      const refresh = (): void => { [o.music, o.sfx, o.voice].forEach((v, i) => { const g = gauges()[i]; if (g) { g.style.setProperty('--k', String(v)); g.lastChild!.textContent = String(Math.round(v * 100)); } }); };
      ui.push(hook);
      void menu(items.map((i) => ({ ...i, html: bigIcon(i.icon ?? 'opcoes') })), { title: 'Opções', cls: 'menu-options', wide: true, act: 'Mudar', start, onFocus: (i) => { focus = i; } }).then((v) => { live = false; ui.pop(hook); resolve(v); });
      // a finger or the mouse sets the level where it touches the gauge
      gauges().forEach((g, i) => g.addEventListener('click', (e) => {
        e.preventDefault(); e.stopPropagation();
        const r = g.querySelector('i')!.getBoundingClientRect(), key = (['music', 'sfx', 'voice'] as const)[i];
        o[key] = Math.round(Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * 10) / 10;
        lr(0, key); refresh();
      }));
    });
    if (res === null) return null;
    start = items.findIndex((i) => i.value === res);
    if (res === 'music' || res === 'sfx' || res === 'voice') { o[res] = o[res] >= 1 ? 0 : Math.round((o[res] + 0.1) * 10) / 10; audio.refresh(); if (res === 'voice') audio.voice('rosinha'); }
    else if(res==='backup')await backups(inGame);
    else if(res==='weather')o.weather=((o.weather??0)+1)%7;
    else if (res === 'precision') o.precision = o.precision === 'normal' ? 'ampla' : o.precision === 'ampla' ? 'assistida' : 'normal';
    else if (res === 'text') o.textSize = o.textSize === 'normal' ? 'grande' : o.textSize === 'grande' ? 'enorme' : 'normal';
    else if (res === 'speed') o.textSpeed = o.textSpeed >= 2 ? 0.6 : o.textSpeed <= 0.6 ? 1 : 2;
    else if (res === 'contrast') o.contrast = !o.contrast;
    else if (res === 'shake') o.reduceShake = !o.reduceShake;
    else if (res === 'quality') { o.quality = o.quality === 'auto' ? 'alta' : o.quality === 'alta' ? 'leve' : 'auto'; display.setQuality(effectiveQuality(o.quality)); }
    else if (res === 'fullscreen') await toggleFullscreen();
    else if (res === 'offline') cacheAll();
    else if (res === 'lang') { if (await confirm(getLang() === 'en' ? 'Switch to Português? The screen reloads (progress since the last Bookmark is lost).' : 'Mudar para English? A tela recarrega (o progresso desde o último Marcador se perde).')) { o.lang = getLang() === 'en' ? 'pt' : 'en'; saveOptions(o); location.reload(); return null; } }
    else if (res === 'keys') await remapMenu();
    else if (res === 'titulo') { if (await confirm('Voltar à tela de título?')) return 'titulo'; }
    applyOptions();
    saveOptions(o);
  }
}

const BTN_NAMES: Record<Btn, string> = { up: 'Cima', down: 'Baixo', left: 'Esquerda', right: 'Direita', a: 'Pular / Confirmar', b: 'Pena / Voltar', x: 'Interagir / Carimbo', y: 'Dica da Rosinha', start: 'Fichário (pausa)', run: 'Correr' };

async function remapMenu(): Promise<void> {
  let start = 0;
  for (;;) {
    const items: MenuItem<string>[] = [
      ...BUTTONS.map((b) => ({ label: BTN_NAMES[b], value: b as string, right: keyName(input.keys[b][0] ?? '?') })),
      { label: 'Restaurar padrão', value: 'reset' },
    ];
    const v = await menu(items, { title: 'Remapear teclado', cls: 'menu-options', start });
    if (v === null) return;
    start = items.findIndex((i) => i.value === v);
    if (v === 'reset') { input.keys = structuredClone(DEFAULT_KEYS); game.options.keys = input.keys; saveOptions(game.options); continue; }
    const b = v as Btn;
    const code = await new Promise<string>((res) => {
      const box = el('div', 'menu remap-wait', `<div class="menu-title">Pressione a nova tecla para<br><b>${BTN_NAMES[b]}</b></div>`);
      const l: Layer = { blocking: true, el: box, update: () => {} };
      ui.push(l);
      input.capture = (c) => { ui.pop(l); res(c); };
    });
    // move the key away from any other action that used it
    for (const other of BUTTONS) input.keys[other] = input.keys[other].filter((k) => k !== code || other === b);
    input.keys[b] = [code, ...input.keys[b].filter((k) => k !== code)];
    game.options.keys = input.keys;
    saveOptions(game.options);
    sfx('ui_ok');
  }
}

export function applyOptions(): void {
  const o = game.options;
  document.documentElement.dataset.text = o.textSize;
  document.documentElement.classList.toggle('contrast', o.contrast);
  input.keys = structuredClone(o.keys);
  audio.refresh();
}

// ------------------------------------------------------------------ touch controls

export function initTouch(root: HTMLElement): void {
  const pad = el('div', 'touch', `
    <div class="stick"><div class="knob"></div></div>
    <div class="tbtns">
      <button class="tb tb-y" data-b="y"><b>Y</b>${icon('equipe')}</button><button class="tb tb-x" data-b="x"><b>X</b>${icon('carimbo')}</button>
      <button class="tb tb-b" data-b="b"><b>B</b>${icon('pena')}</button><button class="tb tb-a" data-b="a"><b>A</b>${icon('pulo')}</button>
    </div>
    <button class="tb tb-start" data-b="start" aria-label="${tr('Fichário')}">${icon('atlas')}</button>
    <button class="tb tb-run" data-b="run" aria-label="${tr('Correr')}">${icon('fugir')}</button>
    <button class="tb tb-full" aria-label="${tr('Tela cheia')}">${icon('tela')}</button>`);
  root.appendChild(pad);
  const show = (): void => { pad.classList.add('on'); };
  const full = pad.querySelector('.tb-full') as HTMLButtonElement;
  if (!canFullscreen()) full.remove();
  else full.addEventListener('pointerdown', (e) => { e.preventDefault(); void toggleFullscreen(); });
  window.addEventListener('touchstart', show, { passive: true, once: true });
  if (matchMedia('(pointer: coarse)').matches) show();
  input.onDevice((d) => pad.classList.toggle('dim', d !== 'touch'));
  pad.querySelectorAll<HTMLButtonElement>('.tb[data-b]').forEach((b) => {
    const btn = b.dataset.b as Btn;
    if (btn === 'run') {
      // a tap locks running on (no need to hold it with the stick thumb busy); another tap turns it off
      let lock = false;
      b.addEventListener('pointerdown', (e) => { e.preventDefault(); lock = !lock; input.setVirtual('run', lock); b.classList.toggle('lock', lock); });
      return;
    }
    const on = (e: Event): void => { e.preventDefault(); input.setVirtual(btn, true); b.classList.add('down'); };
    const off = (e: Event): void => { e.preventDefault(); input.setVirtual(btn, false); b.classList.remove('down'); };
    b.addEventListener('pointerdown', on); b.addEventListener('pointerup', off); b.addEventListener('pointercancel', off); b.addEventListener('pointerleave', off);
  });
  const stick = pad.querySelector('.stick') as HTMLElement, knob = pad.querySelector('.knob') as HTMLElement;
  let id = -1, cx = 0, cy = 0;
  stick.addEventListener('pointerdown', (e) => { id = e.pointerId; stick.setPointerCapture(id); const r = stick.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2; move(e); });
  const move = (e: PointerEvent): void => {
    if (e.pointerId !== id) return;
    let dx = (e.clientX - cx) / 50, dy = (e.clientY - cy) / 50;
    const l = Math.hypot(dx, dy); if (l > 1) { dx /= l; dy /= l; }
    knob.style.transform = `translate(${dx * 34}px, ${dy * 34}px)`;
    stick.classList.toggle('run', Math.min(1, l) >= RUN_PUSH);
    input.setTouchStick(dx, dy);
  };
  stick.addEventListener('pointermove', move);
  const end = (e: PointerEvent): void => { if (e.pointerId !== id) return; id = -1; knob.style.transform = ''; stick.classList.remove('run'); input.setTouchStick(0, 0); };
  stick.addEventListener('pointerup', end); stick.addEventListener('pointercancel', end);
}

void test;

// ------------------------------------------------------------------ ateliê

/** Ateliê de Encadernação: turn ingredients (and Folhas) into better items and badges. */
export async function atelieMenu(): Promise<void> {
  const st = game.state;
  const name = (id: string): string => ITEMS[id]?.name ?? KEY_ITEMS[id]?.name ?? id;
  let start = 0;
  for (;;) {
    const list = RECIPES.filter((r) => r.chapter <= Math.max(1, st.chapter));
    const can = (r: Recipe): boolean => st.stats.folhas >= r.folhas && Object.entries(r.needs).every(([id, n]) => (st.items[id] ?? 0) >= n) && !(r.gives.badge && st.badges.includes(r.gives.badge));
    const pick = await menu(list.map((r) => ({
      label: r.name, value: r.id, icon: r.gives.badge ? 'emblemas' : ITEMS[r.gives.item ?? '']?.icon ?? 'itens', disabled: !can(r),
      ...(r.gives.badge && st.badges.includes(r.gives.badge) ? { right: 'Feito ✔' } : r.folhas ? { right: String(r.folhas), rightIcon: 'folhas' } : {}),
      html: bigIcon(r.gives.badge ? 'emblemas' : ITEMS[r.gives.item ?? '']?.icon ?? 'itens', r.gives.badge ? BADGES[r.gives.badge]?.color : ''), desc: r.desc,
      extra: chips('Precisa', [...Object.entries(r.needs).map(([id, n]) => ({ icon: ITEMS[id]?.icon ?? KEY_ITEMS[id]?.icon ?? 'itens', label: `${tr(name(id))} ${st.items[id] ?? 0}/${n}`, missing: (st.items[id] ?? 0) < n })), ...(r.folhas ? [{ icon: 'folhas', label: `${st.stats.folhas}/${r.folhas}`, missing: st.stats.folhas < r.folhas }] : [])]),
    })), { title: `Ateliê de Encadernação · ${RECIPES.filter((r) => r.gives.badge && st.badges.includes(r.gives.badge)).length + list.filter((r) => !r.gives.badge).length}/${RECIPES.length} receitas`, wide: true, act: 'Encadernar', start });
    if (!pick) return;
    const r = RECIPES.find((x) => x.id === pick)!;
    start = list.indexOf(r);
    if (!can(r)) { sfx('erro'); continue; }
    for (const [id, n] of Object.entries(r.needs)) { st.items[id] -= n; if (st.items[id] <= 0) delete st.items[id]; }
    st.stats.folhas -= r.folhas;
    if (r.gives.item) { st.items[r.gives.item] = (st.items[r.gives.item] ?? 0) + (r.gives.n ?? 1); toast(`Encadernou: *${name(r.gives.item)}*${(r.gives.n ?? 1) > 1 ? ` ×${r.gives.n}` : ''}`, ITEMS[r.gives.item]?.icon ?? 'itens'); }
    if (r.gives.badge) { st.badges.push(r.gives.badge); toast(`Emblema encadernado: *${BADGES[r.gives.badge]?.name}*`, 'emblemas'); }
    if (!st.flags[`receita_${r.id}`]) st.flags[`receita_${r.id}`] = 1;
    sfx('carimbo'); hud.refresh();
  }
}
