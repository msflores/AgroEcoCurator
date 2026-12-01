# API HTTP local do AgroEco Curator

API **somente leitura** sobre o snapshot em memória construído pelo carregador
da Fase 1. Ela não lê arquivos diretamente por requisição, não escreve na Base
de Datasets e não serve PDFs/trechos. Desde a Fase 3A, o mesmo servidor entrega
a interface estática local a partir de `ui/`.

- Bind fixo: `127.0.0.1` (não configurável).
- Porta padrão: `8765`.
- Apenas biblioteca padrão do Python 3.14.
- Sem CORS, sem autenticação de usuários, sem banco de dados.

## Execução

A partir de `agroeco-curator/`:

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos
```

Com outra porta (o endereço de bind continua sendo `127.0.0.1`):

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos --port 9000
```

A configuração da Base usa a mesma precedência da Fase 1:

1. `--dataset-root`
2. `AGROECO_DATASET_ROOT`
3. `config.local.json`
4. `--config <arquivo>`

O servidor também aceita `--version`. Encerre com `Ctrl+C`.

## Envelope das respostas

Sucesso:

```json
{
  "data": { "...": "..." },
  "error": null,
  "meta": {
    "api_version": "1",
    "snapshot_id": 1,
    "loaded_at": "2026-12-01T00:00:00-03:00",
    "generated_at": "2026-12-01T00:00:01-03:00",
    "dataset": {
      "commit": "fc73d4f...",
      "short_commit": "fc73d4f",
      "branch": "main",
      "dirty": false
    },
    "rules_version": "0.9"
  }
}
```

Erro:

```json
{
  "data": null,
  "error": {
    "code": "invalid_parameter",
    "message": "Parâmetro 'limit' deve estar entre 1 e 200.",
    "details": { "parameter": "limit", "value": 201 }
  },
  "meta": { "...": "..." }
}
```

O `meta.snapshot_id` identifica o snapshot usado naquela requisição. Todas as
respostas são JSON, com `Cache-Control: no-store`; não há
`Access-Control-Allow-Origin`.

## Rotas

| Método | Rota | Descrição |
| --- | --- | --- |
| GET | `/` | Página principal da interface (`ui/index.html`). |
| GET | `/exemplos` | Lista pesquisável de exemplos (mesmo `ui/index.html`). |
| GET | `/exemplos/{example_id}` | Ficha individual de exemplo (mesmo `ui/index.html`). |
| GET | `/fontes` | Catálogo pesquisável de fontes (mesmo `ui/index.html`). |
| GET | `/fontes/{source_id}` | Ficha individual de fonte (mesmo `ui/index.html`). |
| GET | `/integridade` | Área de integridade do snapshot (mesmo `ui/index.html`). |
| GET | `/ui/<arquivo>` | CSS, JS e ícone locais, confinados a `ui/`. |
| GET | `/api/health` | Estado do servidor, snapshot, commit, regras e recarga. |
| GET | `/api/meta` | Metadados do snapshot, Git, prompts e segurança da recarga. |
| GET | `/api/summary` | Contagens agregadas, estados separados e elegibilidade. |
| GET | `/api/integrity` | Verificações, quarentena, divergências e avisos. |
| GET | `/api/examples` | Lista paginada de exemplos (somente prévia da pergunta). |
| GET | `/api/examples/{example_id}` | Detalhe completo do exemplo. |
| GET | `/api/sources` | Lista paginada de fontes do catálogo. |
| GET | `/api/sources/{source_id}` | Ficha da fonte e exemplos relacionados. |
| GET | `/api/reload-token` | Token CSRF do processo para a recarga. |
| POST | `/api/reload` | Recarrega o snapshot manualmente. |

Rotas inexistentes retornam `404`. Métodos não permitidos retornam `405` com
cabeçalho `Allow`.

## Interface estática

- `GET /` entrega `ui/index.html` com `Content-Type: text/html`.
- `GET /exemplos` e `GET /exemplos/<id>` entregam o mesmo `ui/index.html`
  (roteamento no cliente). O identificador é validado no servidor; NUL,
  `..`, barra interna e caracteres fora do padrão retornam `400`.
- `GET /ui/<arquivo>` entrega somente arquivos existentes dentro de `ui/`.
- Extensões permitidas: `.html`, `.css`, `.js`, `.svg`, `.png`, `.ico` e
  `.webmanifest`, com MIME explícito.
- Não há directory listing: `/ui/` e `/ui` retornam `404`.
- São rejeitados NUL, barra invertida, caminho absoluto, segmentos vazios,
  `.` e `..`, traversal codificado (inclusive duplo) e symlink que escape de
  `ui/`.
- Arquivos servidos usam `Cache-Control: no-store` e os mesmos cabeçalhos de
  segurança, com CSP `default-src 'self'` e sem `unsafe-inline`.
- As rotas `/api/...` não são afetadas e mantêm CSP `default-src 'none'`.

A interface consome `/api/health`, `/api/meta`, `/api/summary` e
`/api/integrity` na mesma origem. A lista e a ficha usam exclusivamente
`/api/examples`; busca, filtros, ordenação e paginação são resolvidos no
servidor. O botão de recarga usa `/api/reload-token` e `POST /api/reload`,
preservando o snapshot e os indicadores anteriores em caso de falha e
reconsultando a lista ou ficha ativa após sucesso.

## Lista de exemplos

`GET /api/examples`

Parâmetros aceitos:

| Parâmetro | Descrição |
| --- | --- |
| `q` | Busca textual (pergunta, resposta e metadados), sem acentos e sem diferenciar caixa. |
| `category` | Categoria exata. |
| `competency_area` | Área de competência exata. |
| `dimension` | Dimensão: `factual`, `provenance`, `legal`, `technical`, `professional`, `language`. |
| `automated_status` | Estado automatizado. Com `dimension`, aplica-se à dimensão; sem ela, a qualquer dimensão. |
| `human_status` | Estado da revisão humana dimensional, com a mesma regra. |
| `effective_status` | Estado efetivo, com a mesma regra. |
| `editorial` / `human_review` | Estado editorial do exemplo (`human_review`). |
| `rights_status` | Situação de direitos agregada. |
| `license_status` | Situação de licença. |
| `split` | Split do exemplo. |
| `example_status` | Estado do exemplo. |
| `publication_decision` | Decisão de publicação. |
| `eligibility_profile` | `experimental_1a`, `validated` ou `publication`. |
| `eligibility_status` | `eligible` ou `blocked`. |
| `eligibility_reason` | Motivo exato de elegibilidade. |
| `source` | `source_id` usado pelo exemplo. |
| `risk_tag` | Risk tag exata. |
| `content_status` | `validated`, `divergent` ou `unavailable`. |
| `sort` | Campo de ordenação. |
| `order` | `asc` (padrão) ou `desc`. |
| `limit` | 1..200 (padrão 50). |
| `offset` | >= 0 (padrão 0). |

Ordenação permitida: `example_id`, `category`, `competency_area`, `competency`,
`split`, `example_status`, `publication_decision`, `rights_status`,
`license_status`, `editorial`, `source_count`, `risk_tag_count`.

A lista retorna `question_preview`, nunca `prompt`/`completion` completos. Itens
em quarentena aparecem com `content.confirmed: false`.

## Detalhe do exemplo

`GET /api/examples/EX001`

Retorna:

- `prompt` e `completion` completos, com papéis preservados;
- `content` (status confirmado/divergente/indisponível);
- `metadata` do registro;
- `review.dimensions` com **automatizado**, **humano dimensional** e **efetivo**
  separados por dimensão;
- `editorial_review` (`human_review` e notas editoriais);
- `rights` (direitos, licença, risk tags e resoluções);
- `classification` (`split`, `example_status`, `publication_decision`);
- `eligibility` de treinamento (`experimental_1a`, `validated`) e publicação;
- `provenance`;
- `sources` relacionadas, com referência bibliográfica do exemplo;
- `integrity` por registro e por dimensão.

Não há um campo genérico `status` misturando esses conceitos.

## Fontes

`GET /api/sources`

Parâmetros: `q`, `source_type`, `language`, `year`, `institution`,
`rights_status`, `eligible_for_1a` (`true`/`false`), `used_by_pilot`
(`true`/`false`), `topic`, `sort`, `order`, `limit`, `offset`.

Ordenação permitida: `source_id`, `title`, `year`, `rights_status`,
`eligible_for_1a`, `used_by_pilot`, `source_type`, `language`, `institution`.

Cada fonte distingue:

- existir no catálogo (a lista contém apenas fontes do catálogo);
- `used_by_pilot`: usada por pelo menos um exemplo;
- `eligible_for_1a`: elegibilidade da fonte, não do exemplo.

`GET /api/sources/{source_id}` acrescenta `notes` e `related_examples`, com
prévia da pergunta, páginas e referência. O campo `original_ref` do catálogo
**não** é exposto, e nenhum PDF ou trecho é aberto, listado ou servido.

## Resumo e integridade

`GET /api/summary` separa:

- `reviews.automated`, `reviews.human`, `reviews.effective` e `by_dimension`;
- `editorial`, `example_status`, `split`, `publication_decision`;
- `eligibility.training` e `eligibility.publication`, com contagens e motivos;
- `quarantine`;
- `sources` (catálogo, usadas, não usadas, elegíveis, não elegíveis e usadas
  ausentes do catálogo).

`GET /api/integrity` expõe os checks (`content`, `blocks`, `effective`,
`eligibility`, `rights`, `catalog`, `manifest`), quarentena, dimensões
divergentes, divergências de efetivo/elegibilidade/direitos/catálogo, prompts,
Git, avisos e observações. Caminhos absolutos são removidos.

## Recarga manual

`POST /api/reload` segue o contrato:

1. valida método, caminho, parâmetros, corpo, CSRF e origem;
2. adquire exclusividade (uma recarga por vez);
3. lê os arquivos em modo somente leitura;
4. monta um novo snapshot em memória;
5. executa as verificações bloqueantes do carregador;
6. em sucesso, publica atomicamente e incrementa `snapshot_id`;
7. em falha, mantém o snapshot anterior e informa o erro.

Cada requisição de leitura captura um `SnapshotHandle` imutável no início e o
usa até o fim, evitando mistura de snapshots.

| Situação | HTTP |
| --- | --- |
| Recarga concluída | 200 |
| Recarga já em andamento | 409 |
| Falha de validação global | 422 |
| Cooldown ativo | 429 |
| Método incorreto | 405 |
| Erro inesperado | 500 |

Também são usados `400` para parâmetros/caminho/corpo inválidos na recarga,
`403` para falha de CSRF/origem e `413` para corpo acima de 1024 bytes.

### Token CSRF

O token é único por processo e pode ser obtido em:

```bash
curl http://127.0.0.1:8765/api/reload-token
```

```json
{
  "data": {
    "header": "X-AgroEco-Reload",
    "token": "…",
    "scope": "process"
  },
  "error": null,
  "meta": { "...": "..." }
}
```

A futura interface, servida na mesma origem, deve obter o token e enviá-lo no
cabeçalho `X-AgroEco-Reload`. O token não deve ser colocado em URLs, logs ou
armazenamento compartilhado. Não há CORS; leituras cross-origin não conseguem
obter o token.

Exemplo:

```bash
TOKEN=$(curl -s http://127.0.0.1:8765/api/reload-token | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["token"])')
curl -s -X POST \
  -H "Origin: http://127.0.0.1:8765" \
  -H "X-AgroEco-Reload: $TOKEN" \
  http://127.0.0.1:8765/api/reload
```

## Segurança

- Bind exclusivo em `127.0.0.1`.
- Validação de `Host` (`127.0.0.1`/`localhost`, com a porta correta).
- Validação de `Origin` quando presente (apenas a própria origem HTTP local).
- Validação de `Sec-Fetch-Site` quando presente (`same-origin` ou `none`).
- Sem CORS e sem cabeçalhos `Access-Control-Allow-*`.
- CSRF obrigatório para recarga via `X-AgroEco-Reload`.
- Limite de corpo da recarga: 1024 bytes; corpo e parâmetros são rejeitados.
- Recarga exclusiva com cooldown de 1 segundo.
- Cabeçalhos `nosniff`, `X-Frame-Options: DENY`, CSP restritiva,
  `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy` e
  `Cross-Origin-Opener-Policy`.
- Estáticos confinados a `ui/`, com allowlist de extensões e proteção contra
  traversal codificado e symlink.
- Erros sem stack traces e com caminhos absolutos sanitizados.

## Códigos de erro comuns

| Código | HTTP | Significado |
| --- | --- | --- |
| `not_found` | 404 | Rota inexistente. |
| `example_not_found` | 404 | `example_id` inexistente. |
| `source_not_found` | 404 | `source_id` inexistente. |
| `unknown_parameter` | 400 | Parâmetro não aceito. |
| `duplicate_parameter` | 400 | Parâmetro repetido. |
| `invalid_parameter` | 400 | Valor/limite/ordenação inválidos. |
| `unexpected_query` | 400 | Parâmetros em rota que não os aceita. |
| `method_not_allowed` | 405 | Método não permitido. |
| `missing_reload_token` | 403 | Cabeçalho CSRF ausente. |
| `invalid_reload_token` | 403 | Token CSRF inválido. |
| `invalid_origin` | 403 | Origem não permitida. |
| `invalid_fetch_site` | 403 | `Sec-Fetch-Site` não permitido. |
| `reload_busy` | 409 | Recarga já em andamento. |
| `reload_validation_failed` | 422 | Snapshot novo bloqueado; anterior mantido. |
| `reload_cooldown` | 429 | Cooldown de 1 segundo ativo. |
| `internal_error` | 500 | Erro inesperado, sem detalhes sensíveis. |

## Exemplo de resposta de lista

```json
{
  "data": {
    "items": [
      {
        "example_id": "EX001",
        "category": "A_conhecimento_conceitual",
        "competency_area": "Solo e água",
        "question_preview": "Como a adubação verde ajuda a disponibilizar nutrientes para a horta?",
        "content": { "status": "validated", "confirmed": true, "reasons": [] },
        "dimensions": {
          "factual": {
            "automated": "pass",
            "human": "pending",
            "effective": "automated_pass"
          }
        },
        "editorial_review": { "human_review": "approved" },
        "eligibility": { "...": "..." }
      }
    ],
    "total": 60,
    "limit": 5,
    "offset": 0
  },
  "error": null,
  "meta": { "snapshot_id": 1, "rules_version": "0.9", "...": "..." }
}
```
