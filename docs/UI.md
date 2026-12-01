# Interface local (Fases 3A e 3B.1)

A interface do AgroEco Curator é uma aplicação estática em `ui/`, servida pelo
mesmo processo da API em `http://127.0.0.1:8765/`. Ela não acessa a Base de
Datasets: todos os dados vêm dos endpoints `/api/...` na mesma origem.

A Fase 3A entregou a Visão geral e o fluxo de recarga. A Fase 3B.1 acrescenta a
lista pesquisável de exemplos e a ficha individual completa, ambas estritamente
somente leitura. O catálogo funcional de fontes e a área dedicada de
integridade continuam fora desta subfase.

## Navegação

| Item | Estado |
| --- | --- |
| **Visão geral** | Implementado na Fase 3A. |
| **Exemplos** | Implementado na Fase 3B.1 (lista, busca, filtros e ficha). |
| **Fontes** | Marcado como Fase 3B.2; não simula funcionalidade. |
| **Integridade** | Marcado como Fase 3B.2; o resumo continua na Visão geral. |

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

## Endpoints consumidos

| Endpoint | Uso |
| --- | --- |
| `GET /api/health` | Estado, snapshot, regras, carga, degradação. |
| `GET /api/meta` | Dataset, Git, prompts, estado da recarga. |
| `GET /api/summary` | Contagens, estados separados, elegibilidade e fontes. |
| `GET /api/integrity` | Checks, divergências, avisos, manifesto e quarentena. |
| `GET /api/examples` | Lista, busca, filtros, ordenação e paginação das prévias. |
| `GET /api/examples/{id}` | Ficha completa de um exemplo. |
| `GET /api/reload-token` | Token CSRF do processo antes da recarga. |
| `POST /api/reload` | Recarga real com `X-AgroEco-Reload`. |

Os quatro endpoints da Visão geral são buscados em paralelo; se retornarem
snapshots diferentes, a interface tenta uma vez novamente e então mostra erro.
A lista e a ficha usam exclusivamente `/api/examples`.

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

Catálogo funcional de fontes, área dedicada de integridade, edição, aprovação,
correção, resolução de risco, escrita na Base, exportação, autenticação, banco
de dados, LLMs e processamento documental.

A lista e a ficha não recalculam elegibilidade, hashes ou estados efetivos:
esses valores vêm sempre da API. As action buttons de recarga continuam sendo a
única escrita da aplicação e operam apenas sobre o snapshot em memória.
