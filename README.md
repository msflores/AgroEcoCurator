# AgroEco Curator

Núcleo de **leitura somente leitura** da Base de Datasets Agroecológicos.
A Fase 1 carrega a Base, relaciona exemplos e avaliações, confere hashes e
integridade, monta um snapshot em memória e apresenta um diagnóstico pelo
terminal. A Fase 2 expõe esse snapshot por uma **API HTTP local somente
leitura**, com recarga manual.

> Não há frontend, banco de dados, escrita, edição, aprovação, PDFs ou trechos
> protegidos. A API serve exclusivamente o snapshot já carregado.

## Objetivo

Oferecer uma camada independente e auditável para consumir a Base de Datasets
sem duplicar regras de negócio. As regras oficiais continuam em
`scripts/schema_rules.py` da Base e são importadas diretamente pelo Curator.

## Requisitos

- Python **3.14** ou superior.
- Somente biblioteca padrão (sem instalação de dependências).
- Uma cópia local da Base de Datasets Agroecológicos.

## Estrutura do projeto

```
agroeco-curator/
├── run.py                     # diagnóstico CLI
├── serve.py                   # API HTTP local (127.0.0.1)
├── config.example.json        # exemplo de configuração
├── curator/
│   ├── api.py                 # servidor HTTP, rotas e segurança
│   ├── cli.py                 # interface de linha de comando
│   ├── config.py              # resolução do caminho da Base
│   ├── contract.py            # contrato estrutural e versão da API
│   ├── integrity.py           # hashes, Git, manifesto e recálculos
│   ├── issues.py              # erros, avisos e sanitização
│   ├── jsonl.py               # leitura tolerante de JSONL/JSON
│   ├── loader.py              # carregamento, junção e snapshot
│   ├── models.py              # modelos do snapshot
│   ├── provider.py            # snapshot atual e recarga atômica
│   ├── query.py               # filtros, busca, ordenação e paginação
│   ├── report.py              # diagnóstico no terminal
│   ├── rules_bridge.py        # importação controlada de schema_rules.py
│   └── serializers.py         # allowlists e envelopes JSON
├── docs/
│   ├── API.md                 # rotas, parâmetros, segurança e recarga
│   ├── ARCHITECTURE.md        # decisões e fluxo de carga/API
│   └── READ_CONTRACT.md       # contrato de leitura da Base
└── tests/                     # testes com unittest
```

## Configuração

O caminho da Base é resolvido na seguinte ordem de precedência:

1. Argumento `--dataset-root`.
2. Variável de ambiente `AGROECO_DATASET_ROOT`.
3. Arquivo local `config.local.json` (ignorado pelo Git), ou o arquivo
   indicado por `--config`.

O caminho relativo passado por CLI ou variável de ambiente é resolvido a partir
do diretório atual. O caminho relativo dentro do arquivo de configuração é
resolvido a partir do diretório desse arquivo.

Exemplo de `config.local.json` (não versionar):

```json
{
  "dataset_root": "../base-datasets-agroecologicos"
}
```

Há um modelo versionado em `config.example.json`.

## Executar o diagnóstico

A partir de `agroeco-curator/`:

```bash
python3 run.py --dataset-root ../base-datasets-agroecologicos
```

Ou via variável de ambiente:

```bash
AGROECO_DATASET_ROOT=../base-datasets-agroecologicos python3 run.py
```

Ou, se existir `config.local.json`:

```bash
python3 run.py
```

Também é possível executar como módulo:

```bash
python3 -m curator --dataset-root ../base-datasets-agroecologicos
```

Códigos de saída:

- `0`: snapshot construído (pode haver avisos ou quarentena).
- `2`: falha global impeditiva (nenhum snapshot publicado) ou erro de
  configuração.
- `1`: erro inesperado.

## Executar a API local

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos
```

A API escuta **somente** em `127.0.0.1`, na porta padrão `8765`. Para outra
porta:

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos --port 9000
```

O endereço de bind não é configurável. A recarga manual é feita por
`POST /api/reload` e exige o cabeçalho CSRF `X-AgroEco-Reload`, obtido em
`GET /api/reload-token`. Uma falha de recarga mantém o snapshot anterior.

Rotas principais: `/api/health`, `/api/meta`, `/api/summary`,
`/api/integrity`, `/api/examples`, `/api/examples/{id}`, `/api/sources`,
`/api/sources/{id}`, `/api/reload-token` e `/api/reload`.

Consulte [`docs/API.md`](docs/API.md) para parâmetros, envelopes, filtros,
códigos HTTP e exemplos.

## Testes

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Os testes usam fixtures sintéticas em diretórios temporários e também executam
uma integração contra a Base real. A suíte verifica que nenhum arquivo da Base
é criado ou modificado durante a leitura.

## Garantias

- A Base de Datasets é tratada como **somente leitura**.
- `schema_rules.py` é importado sem criar `__pycache__` dentro da Base.
- Hashes e elegibilidade são sempre calculados pelas funções oficiais.
- Registros com hash de conteúdo divergente ou texto ausente/vazio vão para
  quarentena e não recebem validação de conteúdo.
- Divergências são exibidas com IDs e motivos no diagnóstico e na API.
- A API não serve PDFs, trechos protegidos, arquivos estáticos ou caminhos
  absolutos.
- As respostas identificam o snapshot usado; recargas são atômicas e mantêm o
  snapshot anterior em caso de falha.

Consulte `docs/READ_CONTRACT.md`, `docs/ARCHITECTURE.md` e `docs/API.md` para
detalhes.
