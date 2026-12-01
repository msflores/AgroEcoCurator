# Arquitetura

O projeto tem três camadas:

1. **Núcleo de leitura** (Fase 1): config, importação das regras oficiais,
   leitura/validação dos JSONL, snapshot em memória e diagnóstico CLI.
2. **API HTTP local** (Fase 2): serve exclusivamente o snapshot, com consultas
   filtradas e recarga manual atômica.
3. **Interface visual local** (Fases 3A–3B.2): aplicação estática em `ui/` que
   consome a API na mesma origem para apresentar Visão geral, Exemplos, Fontes e
   Integridade.

Não há banco de dados nem escrita na Base. A interface não acessa arquivos da
Base: todo dado exibido vem da API.

## Princípios

1. **Somente leitura.** Nenhum arquivo da Base é criado, modificado ou apagado.
2. **Sem duplicação de regras.** Hashes, estados efetivos e elegibilidade vêm
   sempre de `schema_rules.py`.
3. **Separação de responsabilidades.** Configuração, leitura, integração com
   regras, snapshot, consultas e HTTP ficam em módulos distintos.
4. **Falhas explícitas.** Divergências nunca são escondidas: aparecem com IDs,
   dimensões e motivos.
5. **Consistência por snapshot.** Cada requisição usa um handle imutável do
   snapshot capturado no início; a troca de snapshot é atômica.

## Fluxo de carga (CLI)

```
run.py
  └── curator.cli.main
        ├── curator.config.load_config      # CLI > env > config.local.json
        └── curator.loader.load_snapshot
              ├── curator.rules_bridge.load_rules      # importa schema_rules.py
              ├── curator.jsonl.read_jsonl             # exemplos + auditoria
              ├── validação estrutural e de vocabulário
              ├── junção 1:1 por example_id
              ├── curator.integrity.*                  # hashes, estados, direitos
              ├── proveniência, catálogo, manifesto, prompt, Git
              └── curator.models.Snapshot              # snapshot em memória
        └── curator.report.render_report               # diagnóstico no terminal
```

## Fluxo da API

```
serve.py
  └── curator.api.main
        ├── curator.config.load_config
        ├── curator.loader.load_snapshot        # carga inicial; falha => exit 2
        ├── curator.provider.SnapshotProvider   # handle atual + recarga
        └── curator.api.ApiServer               # bind fixo 127.0.0.1
              └── ApiHandler
                    ├── validação de Host/Origin/Sec-Fetch-Site
                    ├── captura de SnapshotHandle no início da requisição
                    ├── curator.query.*          # filtros, sort, paginação
                    ├── curator.serializers.*    # allowlists + envelope
                    ├── / e /ui/*                # estáticos confinados em ui/
                    └── POST /api/reload
                          ├── CSRF + corpo/caminho/parâmetros
                          ├── exclusividade + cooldown
                          ├── loader em novo snapshot
                          └── troca atômica ou manutenção do anterior
```

## Fluxo da interface

```
ui/index.html + ui/styles.css + ui/app.js
  └── app.js (execução no navegador, mesma origem)
        ├── GET /api/health
        ├── GET /api/meta
        ├── GET /api/summary
        ├── GET /api/integrity
        ├── GET /api/examples e /api/examples/{id}
        ├── GET /api/sources e /api/sources/{id}
        ├── renderização explícita (createElement + textContent)
        └── botão Recarregar dados
              ├── GET /api/reload-token
              ├── POST /api/reload (X-AgroEco-Reload)
              └── recarrega os quatro endpoints em caso de sucesso
```

A interface não recalcula regras. Ela apenas apresenta os campos já
serializados pela API, mantendo separados avaliação automatizada, revisão
humana dimensional, decisão editorial, elegibilidade do exemplo, elegibilidade
da fonte e uso no piloto. `content.status = validated` é rotulado como
**Correspondência confirmada**.

As páginas diretas `/exemplos`, `/exemplos/<id>`, `/fontes`, `/fontes/<id>` e
`/integridade` são servidas pelo mesmo `ui/index.html`; o roteamento no
navegador lê apenas `window.location` e nunca acessa arquivos da Base. Busca,
filtros, ordenação e paginação de exemplos e fontes são resolvidos pelos
endpoints da API. A tela de Integridade apenas renderiza `GET /api/integrity`,
`GET /api/meta` e `GET /api/summary`, sem refazer verificações.

## Módulos

| Módulo | Responsabilidade |
| --- | --- |
| `config.py` | Resolve o caminho da Base na ordem CLI > ambiente > arquivo local. |
| `contract.py` | Declara campos obrigatórios, vocabulários, dimensões e versões. |
| `jsonl.py` | Lê JSONL/JSON com diagnóstico por linha; distingue obrigatório de auxiliar. |
| `rules_bridge.py` | Importa `schema_rules.py` por caminho, sem `sys.path` e sem `__pycache__`. |
| `integrity.py` | Calcula hashes de arquivo, lê Git, confere manifesto e recalcula estados/perfis. |
| `loader.py` | Orquestra validação, junção, verificações e montagem do snapshot. |
| `models.py` | Dataclasses de snapshot, resumo, checks e metadados Git. |
| `issues.py` | Coleta erros/avisos/observações, define a falha global e sanitiza textos. |
| `report.py` | Renderiza o diagnóstico legível e a tela de falha global. |
| `cli.py` | Argumentos, códigos de saída e tratamento de erros do CLI. |
| `provider.py` | Mantém o snapshot atual, `snapshot_id`, status, cooldown e recarga exclusiva. |
| `query.py` | Parsing de parâmetros, busca, filtros, ordenação e paginação. |
| `serializers.py` | Serializadores com allowlists, integridade por registro e envelopes. |
| `api.py` | Servidor HTTP, rotas, CSRF, validação de origem, respostas de erro e entrega estática confinada a `ui/`. |
| `ui/index.html` | Estrutura semântica da aplicação, navegação e views de Visão geral, Exemplos, Fontes e Integridade. |
| `ui/styles.css` | Sistema visual, estados, tabelas, foco visível e responsividade. |
| `ui/app.js` | Rotas, consumo dos endpoints, listas, fichas, integridade, renderização com `textContent` e recarga real. |

## Snapshot em memória

O `Snapshot` carrega:

- caminho da Base, horário da carga, versão e caminho das regras;
- hashes e caminhos dos prompts canônicos;
- metadados Git (commit, branch, árvore limpa/suja);
- dicionários de exemplos, auditorias, proveniência e catálogo;
- resultados das verificações (`content`, `blocks`, `effective`,
  `eligibility`, `rights`, `catalog`, `manifest`);
- registros em quarentena e dimensões/registros divergentes por tipo de check;
- resumo agregado de estados e elegibilidade;
- lista de erros, avisos e observações.

O snapshot é imutável do ponto de vista da API: a recarga cria um novo objeto e
troca a referência do `SnapshotProvider` em uma seção crítica.

## Recarga e concorrência

- `SnapshotProvider` guarda um `SnapshotHandle(snapshot, snapshot_id)` imutável.
- `get()` devolve a referência atual sem lock; a atribuição do handle é atômica.
- `reload()` usa lock não bloqueante: se já houver recarga, responde `409`.
- Cooldown padrão de 1 segundo; tentativa dentro da janela responde `429`.
- Falha global (`SnapshotBuildError`) responde `422` e **não** troca o handle.
- Erro inesperado responde `500`, também preservando o snapshot anterior.
- `snapshot_id` só incrementa em recarga bem-sucedida.

## Segurança HTTP

- Bind fixo em `127.0.0.1`; a porta é configurável, o endereço não.
- `Host` aceito apenas para `127.0.0.1`/`localhost` na porta efetiva.
- `Origin`, quando presente, deve ser a própria origem HTTP local.
- `Sec-Fetch-Site`, quando presente, deve ser `same-origin` ou `none`.
- Sem CORS e sem `Access-Control-Allow-*`.
- `POST /api/reload` exige token por processo no cabeçalho `X-AgroEco-Reload`,
  obtido em `GET /api/reload-token`.
- Corpo da recarga limitado a 1024 bytes; corpo, query e caminho extra são
  rejeitados.
- Estáticos: `/` e as páginas diretas do Curator entregam `ui/index.html`;
  `/ui/*` aceita apenas extensões e MIME conhecidos; não há directory listing;
  NUL, barra invertida, caminho absoluto, segmentos vazios/`.`/`..`, traversal
  codificado e escape por symlink são rejeitados. IDs de exemplo e fonte são
  validados pelo mesmo allowlist.
- Nenhum PDF, arquivo de `data/review/excerpts/` ou caminho absoluto da Base é
  aberto, listado, servido ou exposto pela interface.
- Respostas com `no-store`, `nosniff`, CSP restritiva, `DENY` de frame e
  políticas de origem cruzada.
- A CSP da interface usa `default-src 'self'` (sem `unsafe-inline`); as
  respostas da API mantêm `default-src 'none'`.
- Erros sem stack trace e com caminhos absolutos sanitizados.
- O frontend não usa `innerHTML` para dados dinâmicos, `eval`,
  `document.write` ou scripts inline, e não referencia recursos externos.

## Política de falhas

- **Falha global** (`SnapshotBuildError`): erro estrutural, JSONL inválido,
  IDs duplicados/divergentes, dimensões ausentes, regras inimportáveis ou
  versão incompatível. O CLI retorna `2`; a recarga HTTP retorna `422` e mantém
  o snapshot anterior.
- **Degradação**: hash divergente, texto ausente/vazio, manifesto/proveniência
  ou catálogo ausente. CLI e API seguem com avisos/quarentena; a API marca o
  conteúdo como não confirmado.

## Importação de `schema_rules.py`

- Feita com `importlib.util.spec_from_file_location` a partir do caminho real.
- `sys.dont_write_bytecode = True` é definido antes da execução.
- O diretório `scripts/` não é adicionado a `sys.path`.
- Atributos e versão são homologados contra `contract.py`; divergência bloqueia.

## Testes

- `tests/helpers.py` cria fixtures sintéticas usando o `schema_rules.py` real.
- `tests/test_loader.py` cobre carga, junção, duplicidade, JSONL inválido,
  hashes, quarentena, campos obrigatórios, regras incompatíveis e ausência de
  `__pycache__`.
- `tests/test_config.py` cobre precedência de configuração.
- `tests/test_cli.py` cobre sucesso e falha global com código de saída.
- `tests/test_api.py` cobre rotas, filtros, paginação, serialização, estados
  separados, fontes, erros, CSRF, origem, Host, cabeçalhos, recarga, cooldown,
  concorrência, consistência de snapshot e ausência de escrita.
- `tests/test_ui.py` cobre entrega de `/`, CSS/JS/SVG, CSP, traversal,
  symlinks, ausência de recursos externos/scripts inline/`innerHTML`, contrato
  do dashboard, acessibilidade e fluxo real de recarga (sucesso, 422 e 429),
  inclusive contra a Base real.
- `tests/test_ui_examples.py` cobre as rotas de exemplos, lista, ficha,
  contexto de navegação, quarentena e divergência de hash.
- `tests/test_ui_sources_integrity.py` cobre as rotas de fontes e integridade,
  busca/filtros/ordenação/paginação, ficha da fonte, exemplos relacionados,
  URLs públicas, checks, divergências, quarentena, manifesto, arquivos fora da
  cobertura, snapshot degradado e ausência de escrita/acesso a documentos.
- `tests/test_real_dataset.py` e `RealBaseApiTest`/`RealBaseUiTest` executam
  contra a Base real e comparam tamanho/mtime/hash antes e depois.
