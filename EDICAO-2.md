# Atlas das Dobras 2.0

Esta versão mantém a campanha original e amplia a exploração. O arquivo GUIA-2.0.txt resume os controles. As contagens dos documentos anteriores descrevem o projeto de origem.

## Gerar uma cópia

Use Node 22.12 ou superior e npm. Na raiz do projeto execute

```sh
npm ci
npm test
npm run portable
```

A pasta dist contém o site web. Atlas-Jogavel contém JOGAR.html, dados.js e audio.js para execução local em navegador com WebGL 2. Ao distribuir, inclua o guia, CREDITS.md e public/kaykit/LICENSE.txt. O conteúdo de audio.js vai sozinho no segundo ZIP dentro da mesma pasta Atlas-Jogavel. O projeto regenera public/gen e os ícones, por isso a distribuição do fonte dispensa essas cópias e o diretório node_modules.

## Onde editar

| Área | Arquivos |
|---|---|
| Arte da abertura | public/vila.webp, ilustração criada para esta edição |
| Clima, luz dos postes, chuva, neblina e horário | src/render/weather.ts |
| Recortes e animações | assets/art, src/data/rigs.ts, src/render/puppet.ts |
| Pesca, cozinha, reputação, broches, talentos e rotas | src/core/travel.ts e src/ui/travel.ts |
| Cópias e importação | src/core/state.ts e src/ui/backup.ts |
| Cripta da Maré e Farol Submerso | src/data/rooms.ts, src/data/scripts.ts |
| Luna e Solara | src/data/enemies.ts, assets/art/enemies/luna.svg e solara.svg |
| Duplas, resultados, golpes especiais e comando de batalha | src/battle/battle.ts e src/style.css |
| Regras novas | tests/unit/travel.test.ts |

## Exploração

- A aba Viagem fica entre Equipe e Itens. Uma captura precisa permite espécies raras. Cada receita consome um peixe. Cada broche custa cinco folhas e dois peixes de uma mesma espécie. Depois de fabricado, pode ser reequipado sem custo.
- Maré recupera uma tinta, Sol recupera dois de vigor e Lua dá duas folhas ao vencer. Apenas um broche pode ficar ativo.
- O primeiro talento está disponível no nível 1. Cada nível e cada 18 salas visitadas dão pontos, até seis. Os talentos da segunda linha exigem o da mesma coluna na primeira linha.
- Reputação conta salas visitadas, vitórias da região e pedidos concluídos. Recolha as recompensas na aba Viagem. O mapa traça rotas pelas salas visitadas, sem garantir que um portão esteja aberto.
- A Cripta abre após o prólogo, na esquerda da Praça. A sequência de carimbos é oeste, norte, leste, sul. O Farol abre após o capítulo 2 na esquerda do Cais. A sequência é sul, leste, oeste, norte. Os guardiões concedem melhorias permanentes. Em ambas as áreas, volte pela esquerda.
- O modo dinâmico completa um ciclo a cada nove minutos de tempo de jogo. A iluminação e o clima se aplicam aos exteriores. Em Opções há seis alternativas fixas.
- A versão tem 122 salas, 310 roteiros, 111 conjuntos de animação de personagens e objetos, 307 artes SVG processadas e 248 faixas de áudio entre músicas e efeitos. As guardiãs usam a estrutura de animação da Traça-Rainha com paletas, asas e golpes próprios. As novas telas e falas estão em português.

## Testes

Para o teste do caminho inicial, instale o Chromium com npx playwright install chromium e rode npm run e2e. A variável de ambiente ATLAS_HTML pode apontar para a URL file:/// do HTML local. O roteiro usa um perfil descartável, desliga encontros aleatórios e verifica introdução, deslocamento, Pena, ponte, batalha tutorial, salvamento e retomada. Os testes de conteúdo cobrem a estrutura das salas. A campanha completa exige testes de jogo adicionais.
