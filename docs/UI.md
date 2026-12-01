# Interface local (Fase 3A)

A interface do AgroEco Curator é uma aplicação estática em `ui/`, servida pelo
mesmo processo da API em `http://127.0.0.1:8765/`. Ela não acessa a Base de
Datasets: todos os dados vêm dos endpoints `/api/...` na mesma origem.

## Navegação

| Item | Estado na Fase 3A |
| --- | --- |
| **Visão geral** | Implementado. |
| **Exemplos** | Marcado como Fase 3B; não simula funcionalidade. |
| **Fontes** | Marcado como Fase 3B; não simula funcionalidade. |
| **Integridade** | Marcado como Fase 3B; a situação resumida já aparece na Visão geral. |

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

Conceitos permanecem separados: `automated_pass` é avaliação automatizada;
`human.status = pending` é revisão humana dimensional; `human_review` é decisão
editorial; elegibilidade é autorização de uso. `content.status = validated` é
rotulado como **Correspondência confirmada**.

## Endpoints consumidos

| Endpoint | Uso |
| --- | --- |
| `GET /api/health` | Estado, snapshot, regras, carga, degradação. |
| `GET /api/meta` | Dataset, Git, prompts, estado da recarga. |
| `GET /api/summary` | Contagens, estados separados, elegibilidade e fontes. |
| `GET /api/integrity` | Checks, divergências, avisos, manifesto e quarentena. |
| `GET /api/reload-token` | Token CSRF do processo antes da recarga. |
| `POST /api/reload` | Recarga real com `X-AgroEco-Reload`. |

Os quatro endpoints de leitura são buscados em paralelo; se retornarem
snapshots diferentes, a interface tenta uma vez novamente e então mostra erro.

## Recarga

1. O botão é desabilitado e exibe **Recarregando…**.
2. A interface obtém `/api/reload-token`.
3. Envia `POST /api/reload` com `X-AgroEco-Reload`.
4. Em sucesso, recarrega os quatro endpoints e atualiza cabeçalho e
   indicadores; um aviso confirma o snapshot publicado.
5. Em falha, os indicadores anteriores permanecem na tela, o horário da última
   carga bem-sucedida é mostrado e a mensagem distingue `409`, `422`, `429` e
   outros erros.
6. Durante o cooldown (`429`), o botão mostra a contagem regressiva e volta a
   habilitar ao final.

## Acessibilidade e segurança

- Link **Pular para o conteúdo principal**, foco visível (`:focus-visible`),
  `aria-live` para avisos, `aria-busy` durante carga e `aria-current` na
  navegação.
- Conteúdo dinâmico é criado com `createElement` e `textContent`; não há
  `innerHTML`, `eval`, `document.write` ou scripts inline.
- Nenhum recurso externo, CDN, fonte remota ou dependência de frontend.
- CSP `default-src 'self'` sem `unsafe-inline`; a CSP da API continua
  `default-src 'none'`.
- Estáticos entregues somente de `ui/`, com allowlist de extensões, sem
  directory listing, bloqueando traversal codificado e escape por symlink.

## Capturas de tela

![Visão geral e cabeçalho](screenshots/phase3a/01-visao-geral.png)

![Resumo do piloto](screenshots/phase3a/02-resumo-piloto.png)

![Elegibilidade dos exemplos](screenshots/phase3a/03-elegibilidade-exemplos.png)

![Fontes do catálogo](screenshots/phase3a/04-fontes-catalogo.png)

![Integridade do snapshot](screenshots/phase3a/05-integridade-snapshot.png)

![Pendências importantes](screenshots/phase3a/06-pendencias.png)

![Recarga concluída](screenshots/phase3a/07-recarga-concluida.png)

![Recarga recusada com snapshot anterior preservado](screenshots/phase3a/09-recarga-falha-422.png)

![Layout estreito](screenshots/phase3a/08-responsivo-estreito.png)

## Fora do escopo da Fase 3A

Lista funcional de exemplos, busca avançada, ficha individual, detalhe das seis
dimensões, catálogo funcional de fontes, edição/aprovação, escrita na Base,
exportação, autenticação, banco de dados, LLMs e processamento documental.
