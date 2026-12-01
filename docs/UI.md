# Interface local (Fases 3A, 3B.1 e 3B.2)

A interface do AgroEco Curator é uma aplicação estática em `ui/`, servida pelo
mesmo processo da API em `http://127.0.0.1:8765/`. Ela não acessa a Base de
Datasets: todos os dados vêm dos endpoints `/api/...` na mesma origem.

A Fase 3A entregou a Visão geral e o fluxo de recarga. A Fase 3B.1 acrescentou a
lista pesquisável de exemplos e a ficha individual completa. A Fase 3B.2
completa a experiência com o catálogo de fontes e a área dedicada de
integridade. Toda a interface permanece estritamente somente leitura.

## Navegação

| Item | Estado |
| --- | --- |
| **Visão geral** | Implementado na Fase 3A. |
| **Exemplos** | Implementado na Fase 3B.1 (lista, busca, filtros e ficha). |
| **Fontes** | Implementado na Fase 3B.2 (catálogo, busca, filtros e ficha). |
| **Integridade** | Implementado na Fase 3B.2 (checks, divergências, manifesto e quarentena). |

O layout é desktop primeiro: barra lateral fixa, cabeçalho do dataset fixo no
topo e conteúdo em coluna central. Em telas menores, a navegação vira uma
faixa horizontal e os indicadores se reorganizam sem overflow horizontal
desnecessário.

## Cabeçalho

O cabeçalho exibe:

- nome **AgroEco Curator** e estado da aplicação;
- commit curto da Base (com aviso de alterações locais, quando houver);
- versão das regras;
- identificador do snapshot;
- horário da última carga bem-sucedida;
- horário/status da última recarga;
- botão **Recarregar dados**.

## Áreas da Visão geral

- **Área A — Resumo do piloto:** total de exemplos, blocos dimensionais,
  exemplos com atenção humana, revisões humanas pendentes, distribuição
  automatizada, revisão humana por dimensão, decisão editorial e dimensões com
  `needs_human`.
- **Área B — Elegibilidade dos exemplos:** experimental 1A, validada e
  publicação, com contagens de elegíveis/bloqueados e motivos. A nota da área
  deixa explícito que elegibilidade de fontes não é elegibilidade de exemplos.
- **Área C — Fontes do catálogo:** total, usadas, não utilizadas, elegíveis e
  não elegíveis para 1A, com nota de que uso não implica elegibilidade.
- **Área D — Integridade do snapshot:** correspondência de IDs, hashes de
  conteúdo, hashes dimensionais, estado efetivo, elegibilidade, direitos,
  catálogo, manifesto e prompts. Cada verificação recebe **Verificado**,
  **Atenção**, **Divergência** ou **Não verificado**; arquivos fora do
  manifesto nunca aparecem como verificados.
- **Área E — Pendências importantes:** dimensões `needs_human`, exemplos
  afetados, revisões pendentes, quarentena, direitos, risk tags, validação
  humana, decisão de publicação e problemas de integridade, usando apenas
  campos presentes na API.

Conceitos permanecem separados: `automated_pass` é avaliação automatizada e
aparece como **Passou no automático**; `flag` aparece como **Sinalizado pelo
automático**; `human.status = pending` é revisão humana dimensional;
`human_review` é decisão editorial; elegibilidade é autorização de uso.
`content.status = validated` é rotulado como **Correspondência confirmada**.

## Exemplos (Fase 3B.1)

### Lista pesquisável

A rota `/exemplos` apresenta o panorama do conjunto, a busca e a tabela paginada.
Busca, filtros, ordenação e paginação são resolvidos pelo servidor em
`GET /api/examples`; a interface não recalcula estados nem filtra em memória.

- **Busca:** campo `q`, aplicado pelo servidor a ID, pergunta, resposta,
  categoria e área de competência.
- **Filtros:** categoria, área de competência, dimensão, avaliação automatizada,
  revisão humana dimensional, estado editorial, direitos, split, estado do
  exemplo, decisão de publicação, motivo de inelegibilidade e fonte. As opções
  são derivadas dos valores efetivamente presentes nas prévias retornadas pela
  API; nenhum valor é inventado.
- **Painel compacto:** os filtros ficam em um painel expansível com contador de
  filtros ativos e botão **Limpar filtros**.
- **Tabela:** ID, categoria, área, prévia da pergunta, resumo automatizado,
  resumo humano, editorial e elegibilidade. Os cabeçalhos ordenáveis usam
  `aria-sort`; a ordem é sempre aplicada pelo servidor.
- **Paginação:** 10, 25 ou 50 por página (padrão 25), com total e página atual.
- **Indicadores:** total informado pela API, exemplos com alguma dimensão
  `needs_human`, exemplos com flags automatizadas e direitos/licença pendentes.
- **Estados distintos:** resultado vazio, consulta recusada pela API (`400`) e
  falha de comunicação exibem mensagens diferentes.
- **Somente prévias:** a lista nunca carrega `prompt`/`completion` completos.

Os indicadores e as opções de filtro usam uma consulta de referência
`GET /api/examples?limit=200`. Quando o conjunto excede 200 exemplos, a própria
nota da tela informa que o panorama e as opções refletem essa amostra, enquanto
o total continua sendo o informado pela API.

### Ficha individual

A rota `/exemplos/<id>` abre a ficha completa, dividida em áreas A–G:

- **Área A — Pergunta e resposta:** `prompt` e `completion` integrais, com
  papéis e ordem preservados em blocos separados **Pergunta** e **Resposta**.
- **Área B — Metadados:** somente campos presentes no registro (categoria, área,
  competência, fontes, split, estado, datas, produção e prompts).
- **Área C — Seis dimensões:** seções compactas expansíveis. O resumo fechado já
  mostra avaliação automatizada, revisão humana e estado efetivo; ao abrir,
  cada camada aparece em uma coluna própria, com ferramenta/modelo/versão/
  evidência automatizada, revisor/data/nota humana e estado efetivo calculado
  pelo motor oficial. `automated_pass` aparece como **Passou no automático** e
  nunca como aprovação humana; `flag` aparece como **Sinalizado pelo
  automático**.
- **Área D — Revisão editorial:** `human_review`, `example_status` e notas
  editoriais, com aviso explícito de que aprovação editorial não é aprovação
  dimensional.
- **Área E — Elegibilidade:** blocos separados **Experimental 1A**, **Validada**
  e **Publicação**, com situação e motivos de bloqueio exatamente como
  retornados pela API.
- **Área F — Direitos e risco:** direitos agregados, licença, fontes
  relacionadas e risk tags/resoluções registradas. `suggested_risk_tags` não é
  tratado como decisão aprovada.
- **Área G — Proveniência e integridade:** origem, passadas 1 e 2, dimensões
  afetadas, hash do conteúdo, hashes dimensionais e correspondência. Os rótulos
  **Correspondência confirmada**, **Não confirmado**, **Divergência** e
  **Não verificado** descrevem apenas correspondência técnica de hashes.

Em caso de divergência de conteúdo, a ficha destaca o problema, não exibe selo
de correspondência confirmada e mantém a inspeção disponível. Divergências de
hash dimensional marcam somente as dimensões afetadas, sem aprovação global e
sem esconder as demais dimensões.

### URLs e navegação

- `/exemplos` e `/exemplos/<id>` são rotas diretas servidas por
  `ui/index.html`; recarregar a página mantém a ficha aberta.
- O identificador do exemplo fica na URL e é validado pelo servidor.
- Os parâmetros de contexto da lista (`q`, filtros, `sort`, `order`, `limit` e
  `offset`) acompanham a ficha.
- **Anterior/Próximo** respeitam busca, filtros e ordenação correntes.
- **Voltar à lista** restaura a página de origem, foca e destaca a linha do
  exemplo recém-inspecionado.

A interface é desktop primeiro: a ficha usa coluna principal larga para conteúdo
e dimensões, e coluna secundária para metadados, elegibilidade e direitos. As
dimensões são compactas e expansíveis, sem gráficos decorativos. Em telas
menores, as colunas se empilham e os controles continuam utilizáveis.

## Fontes (Fase 3B.2)

### Catálogo pesquisável

A rota `/fontes` apresenta os indicadores do catálogo, a busca e a tabela
paginada. Busca, filtros, ordenação e paginação são resolvidos pelo servidor em
`GET /api/sources`; a interface não filtra nem reordena em memória.

- **Indicadores:** total no catálogo, usadas no piloto, não utilizadas,
  elegíveis para 1A e não elegíveis para 1A, vindos de `/api/summary`.
- **Busca:** campo `q`, aplicado pelo servidor a ID, título, autoria,
  instituição, ano, tipo, idioma, licença, direitos e tópicos.
- **Filtros:** tipo, direitos, elegibilidade 1A, uso no piloto, instituição,
  idioma e tópico. As opções derivam das fontes efetivamente retornadas pela
  API; nenhum valor é inventado.
- **Painel compacto:** filtros expansíveis, contador de filtros ativos e botão
  **Limpar filtros**.
- **Tabela:** ID, título, tipo, autoridade, ano, direitos, elegibilidade 1A e uso
  no piloto. Cabeçalhos ordenáveis usam `aria-sort`; a ordem é do servidor.
- **Paginação:** 10, 25 ou 50 por página (padrão 25).
- **Estados distintos:** resultado vazio, consulta recusada (`400`) e falha de
  comunicação exibem mensagens diferentes.
- **Nota de conceito:** a elegibilidade da fonte (`eligible_for_1a`) não
  autoriza automaticamente um exemplo.

Os indicadores usam `/api/summary`; as opções de filtro usam uma consulta de
referência `GET /api/sources?limit=200`. Quando o catálogo exceder essa amostra,
a nota da tela informa a limitação, enquanto o total continua sendo o da API.

### Ficha individual da fonte

A rota `/fontes/<id>` consome `GET /api/sources/{id}` e apresenta:

- identificação: ID, título, tipo, autoria, instituição, ano, idioma e tópicos;
- URL pública das referências dos exemplos somente quando ela traz
  `http`/`https`; links externos usam `rel="noopener noreferrer"` e abrem em
  nova aba;
- direitos declarados, licença declarada, base de direitos e restrições, com
  aviso de que se trata de informação do catálogo, não de parecer jurídico;
- elegibilidade 1A da fonte, uso no piloto, quantidade de exemplos relacionados
  e resultado do recálculo de elegibilidade;
- exemplos relacionados clicáveis, com prévia da pergunta, páginas e situação
  de correspondência do conteúdo.

`original_ref` não é exposto, nem caminhos absolutos. PDFs e trechos protegidos
não são abertos, listados ou servidos. A ficha diferencia explicitamente:
existir no catálogo, ser usada por um exemplo, ser elegível para 1A e a
elegibilidade do exemplo relacionado — conceitos que não são equivalentes.

## Integridade (Fase 3B.2)

A rota `/integridade` consome `GET /api/integrity`, `GET /api/meta` e
`GET /api/summary`. A interface não refaz verificações: apenas renderiza os
resultados do backend.

- **Identificação do snapshot:** commit, branch, alterações locais, versão das
  regras, `snapshot_id`, horário da carga, estado geral, snapshot degradado e
  estado da última recarga, coerentes com o cabeçalho global.
- **Resumo:** verificações concluídas, verificações em atenção, divergências,
  itens não verificados (incluindo arquivos fora do manifesto e checks sem
  resultado), avisos do backend e registros em quarentena.
- **Estados:** **Verificado**, **Atenção**, **Divergência** e
  **Não verificado** permanecem distintos. Verificação parcial não é apresentada
  como integralmente concluída.
- **Tabela de checks:** correspondência de IDs, hashes de conteúdo, hashes
  dimensionais, estado efetivo, elegibilidade dos exemplos, direitos agregados,
  catálogo de fontes, manifesto e prompts canônicos. Cada linha mostra situação,
  quantidade verificada, divergentes/não verificados e explicação.
- **Divergências:** quando a API as disponibiliza, podem ser expandidas por
  verificação, com ID, dimensão, tipo, situação e motivo. IDs de exemplo abrem
  `/exemplos/<id>`; IDs de fonte abrem `/fontes/<id>`.
- **Quarentena:** registros separados, com motivos e link para a ficha.
- **Manifesto:** três situações distintas — arquivos cobertos e verificados,
  arquivos existentes fora da cobertura e arquivos ausentes/divergentes. Os
  arquivos fora do manifesto são marcados como **fora da cobertura · não
  verificado**; não são chamados de corrompidos nem de verificados.
- **Avisos e observações:** exibidos como retornados, sem converter aviso em
  erro nem esconder divergência.
- **Limites:** a Base permanece a fonte da verdade; o Curator é somente leitura;
  as verificações não implicam aprovação humana ou jurídica; integridade
  técnica não significa correção agronômica; nenhum arquivo original é alterado.

## Endpoints consumidos

| Endpoint | Uso |
| --- | --- |
| `GET /api/health` | Estado, snapshot, regras, carga, degradação. |
| `GET /api/meta` | Dataset, Git, prompts, estado da recarga. |
| `GET /api/summary` | Contagens, estados separados, elegibilidade e fontes. |
| `GET /api/integrity` | Checks, divergências, avisos, manifesto e quarentena. |
| `GET /api/examples` | Lista, busca, filtros, ordenação e paginação das prévias. |
| `GET /api/examples/{id}` | Ficha completa de um exemplo. |
| `GET /api/sources` | Lista, busca, filtros, ordenação e paginação do catálogo. |
| `GET /api/sources/{id}` | Ficha da fonte e exemplos relacionados. |
| `GET /api/reload-token` | Token CSRF do processo antes da recarga. |
| `POST /api/reload` | Recarga real com `X-AgroEco-Reload`. |

Os quatro endpoints da Visão geral são buscados em paralelo; se retornarem
snapshots diferentes, a interface tenta uma vez novamente e então mostra erro.
Exemplos, Fontes e Integridade usam exclusivamente seus endpoints de leitura;
cada área mantém estado próprio, de modo que uma falha em uma consulta não
apaga as informações já carregadas em outra.

## Recarga

1. O botão é desabilitado e exibe **Recarregando…**.
2. A interface obtém `/api/reload-token`.
3. Envia `POST /api/reload` com `X-AgroEco-Reload`.
4. Em sucesso, recarrega os quatro endpoints, atualiza cabeçalho e indicadores
   e reconsulta a lista ou a ficha ativa; um aviso confirma o snapshot
   publicado.
5. Em falha, os indicadores anteriores permanecem na tela, o horário da última
   carga bem-sucedida é mostrado e a mensagem distingue `409`, `422`, `429` e
   outros erros.
6. Durante o cooldown (`429`), o botão mostra a contagem regressiva e volta a
   habilitar ao final.

## Acessibilidade e segurança

- Link **Pular para o conteúdo principal**, foco visível (`:focus-visible`),
  `aria-live` para avisos, `aria-busy` durante carga e `aria-current` na
  navegação.
- Linhas da lista são focáveis: `Enter` e espaço abrem a ficha; os controles de
  filtro, ordenação e paginação são botões e campos nativos.
- Cabeçalhos ordenáveis expõem `aria-sort`; o painel de filtros usa
  `<details>/<summary>` nativo.
- Conteúdo dinâmico é criado com `createElement` e `textContent`; não há
  `innerHTML`, `eval`, `document.write` ou scripts inline.
- Nenhum recurso externo, CDN, fonte remota ou dependência de frontend.
- CSP `default-src 'self'` sem `unsafe-inline`; a CSP da API continua
  `default-src 'none'`.
- Estáticos entregues somente de `ui/`, com allowlist de extensões, sem
  directory listing, bloqueando traversal codificado e escape por symlink.
- A interface de exemplos é estritamente somente leitura: não há botões de
  aprovar, rejeitar, corrigir, resolver risco, salvar nota ou editar.

## Capturas de tela — Fase 3B.2

![Catálogo de fontes](screenshots/phase3b2/01-catalogo-fontes.png)

![Catálogo completo com tabela e paginação](screenshots/phase3b2/02-catalogo-fontes-completo.png)

![Filtros ativos no catálogo](screenshots/phase3b2/03-catalogo-filtros-ativos.png)

![Ficha da fonte PDF-092 com exemplos relacionados](screenshots/phase3b2/04-ficha-fonte-pdf092.png)

![Ficha de fonte com direitos pendentes](screenshots/phase3b2/05-ficha-fonte-direitos-pendentes.png)

![Navegação da fonte para o exemplo](screenshots/phase3b2/06-fonte-para-exemplo.png)

![Navegação do exemplo para a fonte](screenshots/phase3b2/07-exemplo-para-fonte.png)

![Integridade do snapshot](screenshots/phase3b2/08-integridade-topo.png)

![Integridade completa: checks, divergências, manifesto e segurança](screenshots/phase3b2/09-integridade-completa.png)

![Arquivos existentes fora da cobertura do manifesto](screenshots/phase3b2/10-integridade-arquivos-fora-manifesto.png)

![Catálogo sem resultados](screenshots/phase3b2/11-catalogo-vazio.png)

![Catálogo em layout estreito](screenshots/phase3b2/12-catalogo-estreito.png)

![Integridade em layout estreito](screenshots/phase3b2/13-integridade-estreita.png)

## Capturas de tela — Fase 3B.1

![Lista de exemplos](screenshots/phase3b1/01-lista-exemplos.png)

![Lista completa com tabela e paginação](screenshots/phase3b1/02-lista-exemplos-completa.png)

![Filtros ativos na lista](screenshots/phase3b1/03-lista-filtros-ativos.png)

![Ficha completa do EX011 com needs_human](screenshots/phase3b1/04-ficha-ex011-completa.png)

![Ficha do EX043 com passada 2 aplicada](screenshots/phase3b1/05-ficha-ex043-passada2.png)

![Ficha do EX002 com direitos pendentes e risco](screenshots/phase3b1/06-ficha-ex002-direitos-risco.png)

![Contexto de busca e ordenação preservado na ficha](screenshots/phase3b1/07-ficha-contexto-navegacao.png)

![Volta à lista com a linha destacada](screenshots/phase3b1/08-volta-lista-destaque.png)

![Lista sem resultados](screenshots/phase3b1/09-lista-vazia.png)

![Lista em layout estreito](screenshots/phase3b1/10-lista-estreita.png)

![Ficha em layout estreito](screenshots/phase3b1/11-ficha-estreita.png)

## Capturas de tela — Fase 3A

![Visão geral e cabeçalho](screenshots/phase3a/01-visao-geral.png)

![Resumo do piloto](screenshots/phase3a/02-resumo-piloto.png)

![Elegibilidade dos exemplos](screenshots/phase3a/03-elegibilidade-exemplos.png)

![Fontes do catálogo](screenshots/phase3a/04-fontes-catalogo.png)

![Integridade do snapshot](screenshots/phase3a/05-integridade-snapshot.png)

![Pendências importantes](screenshots/phase3a/06-pendencias.png)

![Recarga concluída](screenshots/phase3a/07-recarga-concluida.png)

![Recarga recusada com snapshot anterior preservado](screenshots/phase3a/09-recarga-falha-422.png)

![Layout estreito](screenshots/phase3a/08-responsivo-estreito.png)

## Fora do escopo desta entrega

Edição, aprovação, correção, resolução de risco ou divergência, alteração de
direitos ou elegibilidade, escrita na Base, exportação, autenticação, banco de
dados, LLMs e processamento documental.

Nenhuma tela recalcula elegibilidade, hashes ou estados efetivos: esses valores
vêm sempre da API. O botão de recarga continua sendo a única escrita da
aplicação e opera apenas sobre o snapshot em memória, sem alterar a Base.
