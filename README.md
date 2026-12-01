# AgroEco Curator

Núcleo de **leitura somente leitura** da Base de Datasets Agroecológicos.
A Fase 1 carrega a Base, relaciona exemplos e avaliações, confere hashes e
integridade, monta um snapshot em memória e apresenta um diagnóstico pelo
terminal. A Fase 2 expõe esse snapshot por uma **API HTTP local somente
leitura**, com recarga manual. A Fase 3A acrescentou a **interface visual
local** com o dashboard da Visão geral; a Fase 3B.1 acrescentou a **lista
pesquisável de exemplos** e a **ficha individual completa**; a Fase 3B.2
completa a experiência com o **catálogo de fontes** e a **área de
integridade**, todas consumindo exclusivamente essa API.

> Não há banco de dados, escrita, edição, aprovação, PDFs ou trechos
> protegidos. A interface e a API servem exclusivamente o snapshot já carregado.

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
├── serve.py                   # API HTTP local + interface (127.0.0.1)
├── config.example.json        # exemplo de configuração
├── curator/
│   ├── api.py                 # servidor HTTP, rotas, segurança e estáticos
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
├── ui/
│   ├── index.html             # estrutura da aplicação e navegação principal
│   ├── styles.css             # sistema visual e responsividade
│   ├── app.js                 # rotas, consumo da API, listas, fichas e recarga
│   └── favicon.svg            # ícone local
├── docs/
│   ├── API.md                 # rotas, parâmetros, segurança e recarga
│   ├── ARCHITECTURE.md        # decisões e fluxo de carga/API/interface
│   ├── READ_CONTRACT.md       # contrato de leitura da Base
│   ├── UI.md                  # navegação, áreas, recarga e capturas
│   └── screenshots/           # capturas das Fases 3A, 3B.1 e 3B.2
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

## Executar a API e a interface local

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos
```

A API escuta **somente** em `127.0.0.1`, na porta padrão `8765`. Para outra
porta:

```bash
python3 serve.py --dataset-root ../base-datasets-agroecologicos --port 9000
```

O endereço de bind não é configurável. Abra `http://127.0.0.1:8765/` para usar a
interface. A recarga manual é feita pelo botão **Recarregar dados**, que obtém
o token em `GET /api/reload-token` e envia `POST /api/reload` com o cabeçalho
CSRF `X-AgroEco-Reload`. Uma falha de recarga mantém o snapshot anterior e os
indicadores já exibidos.

Rotas principais: `/` e `/exemplos` (interface), `/exemplos/{id}` (ficha),
`/ui/<arquivo>` (CSS, JS e ícone locais), `/api/health`, `/api/meta`,
`/api/summary`, `/api/integrity`, `/api/examples`, `/api/examples/{id}`,
`/api/sources`, `/api/sources/{id}`, `/api/reload-token` e `/api/reload`.

Consulte [`docs/API.md`](docs/API.md) para parâmetros, envelopes, filtros,
códigos HTTP e exemplos.

## Interface local (Fases 3A, 3B.1 e 3B.2)

A interface é uma aplicação estática em HTML, CSS e JavaScript, sem frameworks,
sem Node, sem CDN e sem dependências externas.

- **Visão geral** consome `/api/health`, `/api/meta`, `/api/summary` e
  `/api/integrity`.
- **Exemplos** oferece lista com busca, filtros, ordenação e paginação no
  servidor, além da ficha individual com pergunta/resposta, metadados, seis
  dimensões, revisão editorial, elegibilidade, direitos/risco e
  proveniência/integridade.
- **Fontes** apresenta o catálogo completo com busca, filtros, ordenação,
  paginação, indicadores de uso/elegibilidade e ficha individual com exemplos
  relacionados. A elegibilidade da fonte não é a elegibilidade do exemplo.
- **Integridade** apresenta a identificação do snapshot, o resumo dos checks,
  divergências por registro/dimensão, quarentena, avisos e a cobertura do
  manifesto, distinguindo arquivos verificados, fora da cobertura e ausentes.
- A lista de exemplos nunca carrega textos integrais; a ficha preserva papéis e
  ordem de `prompt`/`completion`.
- `automated_pass`, revisão humana dimensional, decisão editorial, elegibilidade
  e correspondência de hashes permanecem visualmente separados.
- URLs diretas `/exemplos`, `/exemplos/<id>`, `/fontes`, `/fontes/<id>` e
  `/integridade`; os contextos de lista preservam busca, filtros, ordenação e
  página, e o retorno destaca a linha inspecionada.
- O cabeçalho exibe commit curto da Base, versão das regras, snapshot, última
  carga, última recarga, estado da aplicação e o botão de recarga real.
- As áreas da Visão geral separam avaliação automatizada, revisão humana
  dimensional, decisão editorial e elegibilidade.
- A interface distingue **Verificado**, **Atenção**, **Divergência** e
  **Não verificado**, sem promover dados não verificados.
- A interface é responsiva (desktop primeiro) e mantém navegação por teclado,
  foco visível, `aria-live` para avisos e estado de carregamento/erro.
- Não há botões de aprovar, rejeitar, corrigir, resolver risco, editar fonte ou
  salvar metadados.

O servidor entrega somente `/`, as páginas diretas do Curator e arquivos sob
`ui/`, com allowlist de extensões
e MIME, sem directory listing, bloqueando traversal codificado e escape por
symlink. A CSP da interface permite apenas recursos da própria origem; as
respostas da API continuam com `default-src 'none'`.

Consulte [`docs/UI.md`](docs/UI.md) para navegação, áreas, fluxo de recarga,
acessibilidade e capturas de tela.

## Testes

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Os testes usam fixtures sintéticas em diretórios temporários e também executam
uma integração contra a Base real. A suíte verifica que nenhum arquivo da Base
é criado ou modificado durante a leitura. `tests/test_ui.py` cobre entrega
estática, traversal, symlinks, CSP, ausência de recursos externos/scripts
inline/`innerHTML`, contrato do dashboard, acessibilidade e o fluxo real de
recarga (sucesso, 422 e 429). `tests/test_ui_examples.py` cobre as rotas
`/exemplos`, a lista com busca/filtros/ordenação/paginação, a ficha completa,
navegação com contexto, quarentena e divergência de hash, ausência de escrita,
XSS e o contrato responsivo. `tests/test_ui_sources_integrity.py` cobre as rotas
`/fontes` e `/integridade`, busca/filtros/ordenação/paginação de fontes, ficha
da fonte, exemplos relacionados, separação entre direitos/uso/elegibilidade,
URLs públicas restritas, checks, divergências, quarentena, manifesto e arquivos
fora da cobertura, além de segurança e ausência de escrita.

## Garantias

- A Base de Datasets é tratada como **somente leitura**.
- `schema_rules.py` é importado sem criar `__pycache__` dentro da Base.
- Hashes e elegibilidade são sempre calculados pelas funções oficiais.
- Registros com hash de conteúdo divergente ou texto ausente/vazio vão para
  quarentena e não recebem validação de conteúdo.
- Divergências são exibidas com IDs e motivos no diagnóstico e na API.
- A API não serve PDFs, trechos protegidos nem caminhos absolutos da Base.
- A interface consome apenas a API local; não acessa arquivos da Base.
- Arquivos estáticos são servidos exclusivamente de `ui/`, com validação de
  caminho e conteúdo, e sem recursos externos.
- As respostas identificam o snapshot usado; recargas são atômicas e mantêm o
  snapshot anterior em caso de falha.
- O frontend cria elementos explicitamente e usa `textContent` para dados da
  API, sem `innerHTML`, `eval`, `document.write` ou scripts inline.

Consulte `docs/READ_CONTRACT.md`, `docs/ARCHITECTURE.md` e `docs/API.md` para
detalhes.
