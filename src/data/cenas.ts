/**
 * Scenes of cut paper: the furniture of every house, the castle, the mill, the mushrooms, the mountain.
 * A scene is a short list of painted pieces (assets/moveis, painted by tools/moveis.py and tools/fachadas.py; places and
 * sizes in world units) that stand in front of a painted wall. Rooms name a scene in the `model` of a prop.
 */
export interface Piece {
  id: string; x: number; y: number; z: number;
  s?: number; flip?: boolean;
  /** lies on the floor (rugs), hangs from the ceiling (y: where it ends) or turns around its middle (sails) */
  how?: 'lie' | 'hang' | 'mid';
  /** live pieces, moved by animateParts: fire, flame, pas, pendulo */
  name?: string;
  /** drawn as painted whatever the light of the room is (what stands right beside a flame) */
  glow?: boolean;
}
/** A lamp and, where its glow is seen, a soft halo: x, y, z, radius. */
export interface Light { c: string; x: number; y: number; z: number; i: number; d: number; name?: string; halo?: [number, number, number, number] }
export interface Scene { p: Piece[]; l?: Light[] }

const at = (id: string, x: number, z: number, o: Partial<Piece> = {}): Piece => ({ id, x, z, y: 0, ...o });
const rug = (id: string, x: number, z: number, s = 1): Piece => ({ id, x, z, y: 0.012, s, how: 'lie' });
const lamp = (c: string, x: number, z = -1.7, y = 3.62): Piece => ({ id: `luminaria_${c}`, x, z, y, how: 'hang', name: 'pendulo' });
/** The light of a hanging lamp: it stands well before the wall, so it warms the room without burning the paint. */
const shine = (x: number, i = 2.8): Light => ({ c: '#ffdf9e', x, y: 3.5, z: 0.5, i, d: 9, halo: [x, 3.62, -1.6, 0.85] });

/** What stands in each scene, from the back to the front. */
export const CENAS: Record<string, Scene> = {
  // --- Vila do Compasso
  casa_biscoita: {
    p: [at('lareira', 0, -3.05), at('fogo', 0, -2.96, { y: 0.1, s: 0.86, name: 'fire' }), at('estante', -7.35, -2.95), at('fogao', 4.25, -2.9), at('armario_pratos', 7.75, -2.8),
      at('mesa_pao', -4.4, -2.05), at('cadeira', -6.0, -1.75), at('cadeira', -2.75, -1.75, { flip: true }), lamp('vermelha', -4.4)],
    l: [{ c: '#ff9a4a', x: 0, y: 1.0, z: -0.9, i: 4.6, d: 8, name: 'fire', halo: [0, 0.62, -2.8, 1.5] }, shine(-4.4)],
  },
  casa_gaspar: {
    p: [at('aquario', -6.4, -2.7), at('mesa_barril', 3.15, -2.35), at('banco', 4.35, -1.9), at('cama_azul', 6.3, -2.35), lamp('azul', 0)],
    l: [shine(0)],
  },
  // --- Cidade Suspensa
  atelie_rabiola: {
    p: [at('armario_potes_azul', -7.2, -2.95), at('bancada_pipa', -1.6, -2.2), at('banco', -3.6, -1.75), at('carretel', 5.2, -2.6), at('carretel', 6.3, -2.3, { s: 0.8 }), at('carretel', 7.2, -2.6, { s: 1.1, flip: true }), rug('tapete_compasso', 3.6, 1.5, 1.15), lamp('amarela', -1.6)],
    l: [shine(-1.6)],
  },
  prefeitura_fole: {
    p: [at('orgao', -3.0, -2.9), at('sino', 0, -2.7), at('escrivaninha', 5.2, -2.2), at('cadeira_azul', 3.7, -1.8), at('estante_baixa', 7.5, -2.9), lamp('azul', 5.2), lamp('azul', -5.2)],
    l: [shine(5.2, 2.2), shine(-5.2, 2.2)],
  },
  casa_bri: {
    p: [at('estante_baixa', 2.6, -2.95), at('cama_vermelha', 5.6, -2.35), at('mesa_vermelha', -1.2, -2.1), at('cadeira', -2.7, -1.8), lamp('vermelha', -1.2)],
    l: [shine(-1.2)],
  },
  // --- o moinho
  x0_moinho_dentro: {
    p: [at('escada_mao', 5.0, -2.85), at('armario_potes_baixo', -7.5, -2.75), at('mo', 0, -2.3), at('alavanca', 3.2, -2.1), at('saco_farinha', -5.75, -2.45, { s: 0.95 }), at('saco_farinha', -6.5, -2.05, { s: 1.1 }), at('saco_farinha', -5.55, -1.7, { s: 0.82, flip: true }), at('saco_farinha', 6.1, -2.45), at('saco_farinha', 6.95, -2.0, { s: 0.88, flip: true }), lamp('amarela', -2.6)],
    l: [shine(-2.6)],
  },
  x0_moinho_fora: { p: [at('moinho', 0, 0), { id: 'moinho_pas', x: 0, y: 3.95, z: 0.28, how: 'mid', name: 'pas' }] },
  x0_feno: { p: [at('feno', 0, 0)] },
  x0_barraca: { p: [at('barraca', 0, 0)] },
  // --- cogumelos
  x1_casa_dentro: {
    p: [at('armario_potes', -6.75, -2.95), at('fogao', -4.45, -2.9), at('mesa_vermelha', -1.6, -2.15), at('banco_cogumelo', -3.05, -1.7), at('banco_cogumelo', -0.15, -1.7, { flip: true }), at('caixa_musica', 1.8, -2.6), at('cama_cogumelo', 5.7, -2.4), lamp('verde', 1.2)],
    l: [shine(1.2), { c: '#6fe8d4', x: -6.7, y: 1.7, z: -1.2, i: 2.4, d: 6 }],
  },
  x1_casa_fora: { p: [at('casa_cogumelo', 0, 0)] },
  x1_cog_vermelho: { p: [at('cog_vermelho', 0, 0)] },
  x1_cog_amarelo: { p: [at('cog_amarelo', 0, 0)] },
  x1_cog_azul: { p: [at('cog_azul', 0, 0)] },
  x1_cog_branco: { p: [at('cog_branco', 0, 0)] },
  x1_cog_moita: { p: [at('cog_moita', 0, 0)] },
  x1_cog_gigante: { p: [at('cog_gigante', 0, 0)] },
  x1_cog_luz: { p: [at('cog_luz', 0, 0)], l: [{ c: '#7ff0dc', x: 0, y: 1.1, z: 1.0, i: 4, d: 7, halo: [0, 0.9, 0.1, 1.6] }] },
  // --- relojoaria
  x2_relojoaria: {
    p: [at('armario_potes_baixo', 4.4, -2.95), at('relogio_pe', 2.55, -2.95), at('bancada_relogio', -1.4, -2.2), at('banco', -3.15, -1.75), at('ampulheta', 7.0, -2.5), rug('tapete_compasso', 4.2, 2.6, 1.25), lamp('amarela', -1.4), lamp('amarela', 4.6)],
    l: [shine(-1.4), shine(4.6, 2.4)],
  },
  // --- teatro
  x4_ensaio: {
    p: [at('piano', -5.0, -2.5), at('estante_musica', -2.7, -1.95), at('podio', 0.6, -1.75), at('estante_musica', 2.0, -2.1, { flip: true }), at('timpano', 5.0, -2.2), at('harpa', 6.75, -2.6), lamp('vermelha', -3.2), lamp('vermelha', 4.0)],
    l: [shine(-3.2), shine(4.0, 2.4)],
  },
  // --- farol e palafita
  x5_farol_interior: {
    p: [at('escada_caracol', -7.35, -2.8), at('lente', 0, -2.6), at('escrivaninha', -4.35, -2.25), at('cadeira_azul', -2.75, -1.85, { flip: true }), at('luneta', 3.4, -2.4), at('estante_barcos', 6.5, -2.9), rug('tapete_vermelho', 3.6, 2.1, 1.05), lamp('azul', -4.35)],
    l: [shine(-4.35), { c: '#fff1b8', x: 0, y: 2.6, z: -0.4, i: 3.4, d: 8, halo: [0, 2.7, -2.5, 1.9] }],
  },
  x5_palafita_interior: {
    p: [at('armario_potes_baixo', 0.95, -2.95), at('rede', -5.6, -2.5), at('mesa_mapas', -1.7, -2.15), at('cadeira', -3.3, -1.8), at('ancora', 3.4, -2.8), at('mesa_barril', 5.6, -2.4), lamp('verde', -1.7)],
    l: [shine(-1.7)],
  },
  // --- correio
  x6_correio_interior: {
    p: [at('escaninho', -5.2, -2.95), at('mesa_triagem', 0, -2.2), at('cadeira', 1.95, -1.8, { flip: true }), at('estante', 7.45, -2.95), at('saco_correio', 4.55, -2.45), at('saco_correio', 5.85, -2.5, { flip: true }), at('saco_correio', 5.2, -1.95, { s: 0.9 }), lamp('vermelha', -3.6), lamp('vermelha', 3.4)],
    l: [shine(-3.6), shine(3.4)],
  },
  // --- aldeia do espelho
  x7_iglu_casa: {
    p: [at('armario_potes_azul', -7.1, -2.95), at('fogao', 2.95, -2.9), at('mesa_peixe', -2.35, -2.15), at('cadeira_azul', -3.85, -1.8), at('treno', 5.7, -2.2), lamp('azul', -2.35)],
    l: [shine(-2.35), { c: '#ff9a4a', x: 2.95, y: 0.8, z: -1.1, i: 2.6, d: 6 }],
  },
  x7_lapidacao: {
    p: [at('armario_potes_azul', -7.1, -2.95), at('bancada_gemas', -4.3, -2.2), at('roda_polir', -1.2, -2.2), rug('tapete_lilas', 6.4, 2, 1.1), lamp('roxa', -4.3), lamp('roxa', 4.4)],
    l: [shine(-4.3), { c: '#d6b0ff', x: 4.4, y: 3.5, z: 0.5, i: 2.6, d: 8, halo: [4.4, 3.62, -1.6, 0.85] }],
  },
  // --- arquivo
  x8_restauro: {
    p: [at('estante_roxa', -7.55, -2.95), at('prensa', -5.0, -2.5), at('bancada_cola', -0.5, -2.2), at('cadeira', 1.35, -1.8, { flip: true }), at('tear', 4.2, -2.5), at('estante_roxa', 7.2, -2.95), rug('tapete_vermelho', 0, 1.6, 1.1), lamp('verde', -2.6), lamp('verde', 2.4)],
    l: [shine(-2.6), shine(2.4)],
  },
  x8_fichario: { p: [at('fichario', 0, 0)] },
  x8_porta: { p: [at('porta_livros', 0, 0)] },
  x8_ninho: { p: [at('ninho', 0, 0)] },
  x8_atelie: { p: [at('capa_vazia', 0, 0)] },
  // --- castelo
  salao_castelo: { p: [{ id: 'lustre', x: 0, y: 4.25, z: -1.2, how: 'hang', name: 'pendulo' }], l: [{ c: '#ffcf7a', x: 0, y: 4.4, z: 0.8, i: 8, d: 14, halo: [0, 5.0, -1.1, 2.2] }] },
  torre_castelo: { p: [], l: [{ c: '#ffb35a', x: -1.5, y: 3.0, z: -1.2, i: 5, d: 10 }] },
  trono: { p: [at('trono', 0, 0)] },
  vela: { p: [at('vela', 0, 0, { glow: true }), at('chama', 0.005, 0.02, { y: 1.27, s: 0.44, name: 'flame' })], l: [{ c: '#ffb24a', x: 0, y: 1.7, z: 1.3, i: 4.2, d: 8, name: 'flame', halo: [0, 1.44, 0.05, 0.95] }] },
  arco_castelo: { p: [at('arco', 0, 0), at('chama', -1.28, 0.05, { y: 2.34, name: 'flame' }), at('chama', 1.28, 0.05, { y: 2.34, name: 'flame' })], l: [{ c: '#ffb35a', x: 0, y: 2.7, z: 1.4, i: 3, d: 6 }] },
  castelo_fachada: {
    p: [at('castelo_fachada', 0, 0), at('chama', -2.22, 0.06, { y: 2.66, name: 'flame' }), at('chama', 2.22, 0.06, { y: 2.66, name: 'flame' })],
    l: [{ c: '#ffb35a', x: -2.22, y: 2.9, z: 1.2, i: 2.6, d: 6, halo: [-2.22, 3.05, 0.1, 0.9] }, { c: '#ffb35a', x: 2.22, y: 2.9, z: 1.2, i: 2.6, d: 6, halo: [2.22, 3.05, 0.1, 0.9] }],
  },
  // --- montanhas
  montanha: { p: [at('montanha', 0, 0)] },
  observatorio: { p: [at('observatorio', 0, 0)] },
  pedregulho: { p: [at('pedregulho', 0, 0)] },
  x7_trono: { p: [at('trono_gelo', 0, 0), rug('tapete_arco_iris', 0, 2.5)] },
  x7_luneta: { p: [at('luneta', 0, 0)] },
};
