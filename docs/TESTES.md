# Resultados efetivamente executados

Data: **27/09/2026**, máquina Windows, Python 3.12, PostgreSQL 18 real em localhost, frontend Vite, navegador Chrome. Não houve uso de SQLite/mock para os testes de domínio e concorrência.

## Backend — 20 aprovados

Comando: `python -m pytest -q`, em `backend`, com banco dedicado `mesaflow_test`. Última execução: **20 passed, 1 warning in 24.54s**. O aviso é de depreciação da dependência Starlette/AnyIO no TestClient, sem falha funcional. Alembic aplicou a migração no banco de testes; a rotina limpa apenas banco cujo nome termina em `_test`.

Evidências no código: `backend/tests/test_workflow.py` (17 testes) e `backend/tests/test_admin.py` (3 testes).

| Cenário solicitado | Verificação executada | Resultado |
|---|---|---|
| 1. Cliente envia e cozinha visualiza | API e E2E por interfaces | Aprovado |
| 2. Atendimento pede por mesa | API: vínculo funcionário obrigatório + mapa ocupado | Aprovado |
| 3. Cliente altera em espera | API e E2E: quantidade e total novos | Aprovado |
| 4. Edição recusada após preparo | API 409 e interface remove ação | Aprovado |
| 5. Funcionário comum não cancela | API retorna 403 para service e cliente | Aprovado |
| 6. Gerente cancela e libera reservas | API + saldo reservado/movimentação no banco | Aprovado |
| 7. Gerente não cancela em preparo | API 409 | Aprovado |
| 8. Pedido vazio rejeitado | Validação 422 | Aprovado |
| 9. Reenvio sem duplicação | Sequencial e dez requests concorrentes com mesma chave | Aprovado: um UUID |
| 10. Cliente não acessa outro | GET/PUT 404, listagem isolada | Aprovado |
| 11. Preço do produto não altera histórico | Altera nome/preço/receita e desativa; snapshot permanece | Aprovado |
| 12. Pendência não vira receita | Pendência/falha não alteram dashboard; sucesso aumenta uma vez | Aprovado |
| 13. Concorrência não gera negativo | Dez requests com apenas três unidades livres | Aprovado: 3 criados, 7 recusados; saldo ≥ reserva ≥ 0 |
| 14. Dez pedidos simultâneos | 10 workers, dez sessões, estoque conferido | Aprovado: dez UUIDs distintos, reservas corretas |
| 15. Celular/tablet/desktop | Chrome 390×844, 1024×768 e 1440×1000 | Aprovado nas telas/cenários verificados; sem overflow horizontal no dashboard |
| 16. PWA offline sem falsa confirmação | Build servido em preview, SW real e navegador offline | Aprovado: shell/menu/carrinho disponíveis, confirmar bloqueado; cache sem API privada |
| 17. Atualização entre dispositivos | Dois contextos ativos, relógio entre envio de transição e exibição na outra tela | Meta local aprovada; implantação externa ainda não medida |

Verificações adicionais: CRUD de categorias/insumos/fornecedores/funcionários, vínculo fornecedor–insumo, senha não retornada, funcionário desativado perde acesso, unidade imutável, bloqueio de edição/cancelamento de comanda paga, consumo único, versão obsoleta recusada, rollback de revisão sem estoque, CSRF, limite de login, perfil almoxarife, ID externo único, recebimento idempotente e privacidade do cardápio público.

Após a revisão final, o teste de idempotência de pagamento foi reforçado para exigir que o reenvio retorne também o status original (paid), mantendo a interface correta em caso de timeout/repetição. Esse teste específico foi reexecutado: **1 passed in 1.45s**. O total da suíte permanece 20 testes.

## Frontend — 5 aprovados

Comando final na raiz:

```powershell
$env:E2E_PWA_URL='http://localhost:4173'
npm.cmd --prefix frontend run test:e2e
```

Resultado final: **5 passed (42.6s), 0 skipped, 0 unexpected, 0 flaky**. Dev frontend em 5173, preview do build em 4173, API em 8000. Teste PWA estabelece sessão de visitante real pela origem local configurada; cookies de localhost são compartilhados entre portas conforme escopo de cookies. Preview foi usado para cache/offline, sem chamadas mutantes de outra origem.

1. Cardápio → detalhe → carrinho → checkout → pedido → edição → cozinha → pronto → entrega → caixa → pagamento, por cliques e formulários reais em três contextos independentes.
2. Dashboard em três resoluções, cadastro de produto com ficha técnica, navegação nos cadastros/mesas/auditoria/integrações e login do almoxarife.
3. Medição de atualização entre sessões ativas (cinco amostras).
4. Build PWA com service worker, cardápio público cacheado, reload offline, rascunho do carrinho e bloqueio da revisão/confirmação; inspeção das chaves do Cache Storage.
5. Axe WCAG A/AA/2.1 AA: cardápio, detalhe/modal, login e dashboard, **zero violações encontradas nas telas verificadas**, com teste de Escape/foco do modal. Isso não equivale a certificação completa de acessibilidade ou teste manual com leitor de tela.

Relatório original de navegador: `docs/browser-results.json`. Auditoria: `docs/accessibility.json`. Capturas reais em `docs/screenshots`: cliente, dashboard desktop/tablet/mobile, cozinha tablet e contingência offline. Revisão visual sem mojibake nos textos avaliados; varredura dos fontes não encontrou `Ã§`, `Ã£`, `Ã©`, `Â°` ou caractere substituto.

## Atualização — amostras finais

Fonte: `docs/latency-local.json`, medição final em **2026-09-27T18:17:05.845Z**.

| Amostra | Tempo completo observado |
|---|---|
| 1 | 2.795 ms |
| 2 | 2.470 ms |
| 3 | 1.612 ms |
| 4 | 2.681 ms |
| 5 | 1.952 ms |

Mínimo **1,612 s**, máximo **2,795 s**, média **2,302 s**. O relógio começa antes de enviar a alteração via API em um contexto de cozinha e termina quando o outro contexto mostra Em preparo. Inclui transação, resposta HTTP, polling, render e detecção do teste; não é apenas intervalo configurado. Os contextos representam sessões/dispositivos independentes no mesmo computador.

**Limite:** não houve dois dispositivos físicos, rede móvel, banco Neon suspenso ou backend Vercel frio. A meta não foi certificada nesses ambientes. Retomada/cold start/latência externa podem exceder 3 s; repetir medição real após deploy.

## Build, dependências e migração

- `npm run build`: TypeScript + Vite + PWA aprovados. Service worker e manifest gerados, 23 assets pré-cacheados. Chunks separados; nenhum aviso de chunk acima de 500 kB no build final.
- `npm install`/auditoria: **0 vulnerabilidades reportadas** na árvore npm instalada. Isso não é auditoria de segurança completa.
- `pip check`: **No broken requirements found**.
- `alembic check`: **No new upgrade operations detected**, sem divergência entre modelos e migração.
- `agent-browser`: página carregou, snapshot mostrou controles, consulta `errors` não retornou erro JavaScript. O 401 inicial de GET /session sem cookie é esperado antes de criar a sessão de visitante.
- Migração/seed de desenvolvimento executados; seed explícito e idempotente. Dados de testes de navegador foram removidos apenas do banco local exclusivo do protótipo, seguido de seed demonstrativo limpo.

Durante implementação, os testes de navegador detectaram e ajudaram a corrigir o carregamento inicial de sessão/edição e labels de selects. A auditoria apontou contraste de textos secundários, corrigido antes da suíte final. Um teste de snapshot de receita foi corrigido para comparar por ID do insumo, porque a ordem de uma relação SQL não é garantida.

## Não executado / não certificado

Deploy na Vercel, migrações em Neon, carga/latência em infraestrutura externa, instalação/standalone em dispositivos físicos, iOS/Android reais, leitor de tela manual, homologação de gateway/iFood/99Food e cobranças reais. Documentação oficial de deploy conferida; configuração entregue para os projetos e credenciais externos.
