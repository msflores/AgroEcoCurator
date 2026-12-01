# Contrato de leitura da Base de Datasets

Este documento descreve **quais arquivos** o Curator lê, **como** os registros
são relacionados e **quais falhas** bloqueiam ou degradam o snapshot.

## Fontes de dados

| Papel | Caminho relativo à Base | Obrigatório |
| --- | --- | --- |
| Texto dos exemplos | `data/pilot_1c/examples_draft.jsonl` | Sim |
| Avaliações | `data/pilot_1c/audit_reviewed.jsonl` | Sim |
| Proveniência | `data/pilot_1c/audit_reviewed.provenance.jsonl` | Auxiliar |
| Manifesto | `data/pilot_1c/audit_reviewed.manifest.json` | Auxiliar |
| Catálogo de fontes | `data/sources/sources_catalog.jsonl` | Auxiliar |
| Prompt canônico | `prompts/<system_prompt_version>.md` | Auxiliar |
| Regras oficiais | `scripts/schema_rules.py` | Sim |

O Curator **não** lê PDFs, trechos protegidos, `.env`, credenciais ou
diretórios externos.

## Junção

- A chave de junção é `example_id`.
- Cada `example_id` deve aparecer **exatamente uma vez** em
  `examples_draft.jsonl` e **exatamente uma vez** em `audit_reviewed.jsonl`.
- Os conjuntos de IDs dos dois arquivos devem ser **idênticos**.
- O Curator preserva integralmente as listas `prompt` e `completion`, incluindo
  a ordem e os papéis (`role`) de cada mensagem. Não se assume uma mensagem por
  lista.

## Verificação de hashes

- `schema_rules.content_sha256(example)` calcula o hash canônico do texto.
- O valor é comparado com `audit.content_sha256`.
- Cada bloco `audit.review.<dimensão>.content_sha256` deve ser igual ao hash do
  registro.
- `schema_rules.compute_effective(...)` e `compute_eligibility(...)` são usados
  para recalcular estados e perfis; o Curator não reimplementa essas regras.

## Política de falhas

### Bloqueiam o snapshot (falha global)

- JSONL inválido em arquivo obrigatório.
- Campos estruturais obrigatórios ausentes.
- `example_id` duplicado.
- Conjuntos de IDs diferentes entre exemplos e avaliações.
- Dimensões obrigatórias ausentes ou inesperadas.
- Falha ao importar `schema_rules.py`.
- Versão de regras incompatível com o contrato do Curator.

Quando há falha global, nenhum snapshot é publicado e o comando termina com
código `2`.

### Degradam o snapshot (aviso ou quarentena)

- **Hash de conteúdo divergente**: registro em quarentena.
- **Hash de bloco divergente**: dimensão marcada como divergente.
- **Texto ausente ou vazio**: registro em quarentena; conteúdo indisponível.
- **Manifesto ou hash de arquivo divergente**: aviso de integridade.
- **Proveniência ausente**: aviso; funcionalidade parcial.
- **Catálogo ausente ou inválido**: aviso; funcionalidade parcial.
- **Prompt canônico ausente**: elegibilidade não recalculada para a versão.

Registros em quarentena **nunca** recebem o selo de conteúdo vinculado ao hash
canônico. O diagnóstico lista os IDs afetados e o motivo.

## Distinções importantes

- **Elegibilidade de fontes** (`sources_catalog.jsonl`, campo
  `eligible_for_1a`) não é a mesma coisa que **elegibilidade de exemplos**
  (`training_eligibility` / `publication_eligibility`).
- **`human_review`** é a decisão editorial do registro.
- **`review.<dimensão>.human.status`** é a revisão humana dimensional.
- Os dois conceitos são reportados separadamente.

## Uso pela API (Fase 2)

A API HTTP não lê arquivos por requisição. Ela serializa exclusivamente o
`Snapshot` já construído pelo carregador, com allowlists explícitas:

- a listagem de exemplos retorna apenas prévia da pergunta, estados e
  metadados; o detalhe retorna as mensagens completas de `prompt`/`completion`;
- a revisão automatizada, a revisão humana dimensional, a revisão editorial e a
  elegibilidade aparecem em campos distintos;
- registros em quarentena são serializados com `content.confirmed: false` e o
  motivo; nunca são apresentados como conteúdo validado;
- o catálogo expõe metadados das fontes, mas **não** expõe `original_ref` e não
  abre, lê, lista ou serve PDFs/trechos;
- caminhos absolutos são sanitizados nas respostas;
- `POST /api/reload` relê os mesmos arquivos da whitelist em modo somente
  leitura, monta um novo snapshot e só o publica se não houver falha global.

Consulte `docs/API.md` para rotas, parâmetros e códigos HTTP.
