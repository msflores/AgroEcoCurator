# Arquitetura da primeira etapa

Esta etapa implementa apenas o **núcleo de leitura** do AgroEco Curator.
Não há servidor HTTP, interface web, banco de dados, escrita ou aprovação.

## Princípios

1. **Somente leitura.** Nenhum arquivo da Base é criado, modificado ou apagado.
2. **Sem duplicação de regras.** Hashes, estados efetivos e elegibilidade vêm
   sempre de `schema_rules.py`.
3. **Separação de responsabilidades.** Configuração, leitura, integração com
   regras, snapshot e diagnóstico ficam em módulos distintos.
4. **Falhas explícitas.** Divergências nunca são escondidas: aparecem com IDs,
   dimensões e motivos.

## Fluxo de carga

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

## Módulos

| Módulo | Responsabilidade |
| --- | --- |
| `config.py` | Resolve o caminho da Base na ordem CLI > ambiente > arquivo local. |
| `contract.py` | Declara campos obrigatórios, vocabulários, dimensões e versão homologada. |
| `jsonl.py` | Lê JSONL/JSON com diagnóstico por linha; distingue obrigatório de auxiliar. |
| `rules_bridge.py` | Importa `schema_rules.py` por caminho, sem `sys.path` e sem `__pycache__`. |
| `integrity.py` | Calcula hashes de arquivo, lê Git, confere manifesto e recalcula estados/perfis. |
| `loader.py` | Orquestra validação, junção, verificações e montagem do snapshot. |
| `models.py` | Dataclasses de snapshot, resumo, checks e metadados Git. |
| `issues.py` | Coleta erros/avisos/observações e define a falha global. |
| `report.py` | Renderiza o diagnóstico legível e a tela de falha global. |
| `cli.py` | Argumentos, códigos de saída e tratamento de erros. |

## Snapshot em memória

O `Snapshot` carrega:

- caminho da Base, horário da carga, versão e caminho das regras;
- hashes e caminhos dos prompts canônicos;
- metadados Git (commit, branch, árvore limpa/suja);
- dicionários de exemplos, auditorias, proveniência e catálogo;
- resultados das verificações (`content`, `blocks`, `effective`,
  `eligibility`, `rights`, `catalog`, `manifest`);
- registros em quarentena e dimensões divergentes;
- resumo agregado de estados e elegibilidade;
- lista de erros, avisos e observações.

## Política de falhas

- **Falha global** (`SnapshotBuildError`): erro estrutural, JSONL inválido,
  IDs duplicados/divergentes, dimensões ausentes, regras inimportáveis ou
  versão incompatível. O CLI retorna `2` e não publica snapshot.
- **Degradação**: hash divergente, texto ausente/vazio, manifesto/proveniência
  ou catálogo ausente. O CLI segue com avisos/quarentena e retorna `0`.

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
- `tests/test_real_dataset.py` executa contra a Base real e compara
  tamanho/mtime/hash de todos os arquivos antes e depois.
