# AgroEco Curator

Núcleo de **leitura somente leitura** da Base de Datasets Agroecológicos.
Esta primeira etapa carrega a Base, relaciona exemplos e avaliações, confere
hashes e integridade, monta um snapshot em memória e apresenta um diagnóstico
pelo terminal.

> Esta etapa **não** inclui API HTTP, interface web, banco de dados, escrita,
> edição, aprovação, PDFs ou trechos protegidos.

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
├── run.py                     # ponto de entrada do diagnóstico CLI
├── config.example.json        # exemplo de configuração
├── curator/
│   ├── cli.py                 # interface de linha de comando
│   ├── config.py              # resolução do caminho da Base
│   ├── contract.py            # contrato estrutural e vocabulários
│   ├── jsonl.py               # leitura tolerante de JSONL/JSON
│   ├── rules_bridge.py        # importação controlada de schema_rules.py
│   ├── integrity.py           # hashes, Git, manifesto e recálculos
│   ├── loader.py              # carregamento, junção e snapshot
│   ├── models.py              # modelos do snapshot
│   ├── issues.py              # erros, avisos e observações
│   └── report.py              # renderização do diagnóstico
├── docs/
│   ├── ARCHITECTURE.md        # decisões e fluxo de carga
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

## Testes

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Os testes usam fixtures sintéticas em diretórios temporários e também executam
uma integração contra a Base real. A suíte verifica que nenhum arquivo da Base
é criado ou modificado durante a leitura.

## Garantias desta etapa

- A Base de Datasets é tratada como **somente leitura**.
- `schema_rules.py` é importado sem criar `__pycache__` dentro da Base.
- Hashes e elegibilidade são sempre calculados pelas funções oficiais.
- Registros com hash de conteúdo divergente ou texto ausente/vazio vão para
  quarentena e não recebem validação de conteúdo.
- Divergências são exibidas com IDs e motivos no diagnóstico.

Consulte `docs/READ_CONTRACT.md` e `docs/ARCHITECTURE.md` para detalhes.
