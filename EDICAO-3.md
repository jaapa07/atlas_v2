# Atlas das Dobras · edição ilustrada 3.0

Extraia as duas partes dos fontes no mesmo local. A segunda contém assets/music/out. Dentro de Atlas-Fontes use Node 22.12+ ou 24 e execute `npm ci`, `npm test` e `npm run portable`. Abra Atlas-Jogavel/JOGAR.html. Para desenvolver use `npm run dev`.

As nove folhas em assets/plates são as matrizes da arte nova. tools/plates.mjs separa as células e inclui os WebPs no manifesto depois da rasterização. Edite a lista de nomes junto com as folhas. Os arquivos gerados em public/gen não precisam ser versionados.

O protagonista usa 13 poses em jogo. Os oito acompanhantes e os nove chefes principais alternam repouso e ação. Os moradores ilustrados usam uma pose e o movimento da raiz do esqueleto. As peças animadas originais continuam disponíveis no projeto. As falas preservam os retratos expressivos antigos. Alguns inimigos, interiores e objetos ainda usam a arte anterior. As cenas são vinhetas ilustradas em português, com dois momentos e opção de pular. A galeria grava cenas vistas neste navegador.

A versão mantém o formato dos cadernos. Exporte uma cópia antes de mudar de pasta. Consulte GUIA-3.txt para comandos.

## Verificação
- npm test e npm run validate
- npm run e2e com Playwright para prólogo, travessia, combate e retorno pelo caderno
- node --import tsx tools/balance-report.ts para estimativa de progressão
- Testes dirigidos no navegador durante a produção carregaram as salas por ID e acionaram os finais de capítulo. O teste dos nove chefes usou dano ampliado temporariamente no navegador. O jogo distribuído mantém os valores normais. Falta percorrer toda a campanha de forma contínua sem assistência.
