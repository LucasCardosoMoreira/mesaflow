# Matriz de rastreabilidade

RF/RN foram transcritos literalmente na solicitação. A identificação **RNF01–RNF07 original não pôde ser confirmada**, pois o texto do WhatsApp não foi anexado. A seção RNF abaixo é uma **correspondência provisória proposta**, derivada dos requisitos detalhados do usuário, para não inventar o conteúdo do grupo. Ajustar IDs/textos quando a fonte consolidada for fornecida, sem atribuir estes nomes à conversa original.

## Requisitos funcionais

| ID | Requisito | Tela | Endpoints | Verificação |
|---|---|---|---|---|
| RF01 | Cliente escolhe pagamento | Checkout/revisão | POST/PUT `/api/orders` | Fluxo E2E; `payment_status` inicia pending |
| RF02 | Finaliza carrinho e solicita pedido | Cardápio → carrinho → checkout | GET `/api/menu`, POST `/api/orders` | `test_customer_kitchen_delivery_payment`; E2E interfaces |
| RF03 | Altera pedido em espera | Meus pedidos → alterar itens | PUT `/api/orders/{id}` | `test_edit_waiting_and_reject_after_preparation`; E2E |
| RF04 | Visualiza status próprio | Meus pedidos/linha do tempo | GET `/api/orders`, GET `/api/orders/{id}` | Teste propriedade; medição entre contextos |
| RF05 | Funcionário autorizado cadastra produto | Produtos/ficha técnica | POST `/api/admin/products` | E2E criação de produto com ficha técnica; RBAC gerente |
| RF06 | Altera produto | Produtos → editar | PUT `/api/admin/products/{id}` | `test_price_and_recipe_history_preserved` |
| RF07 | Remove do cardápio | Produtos → desativar | DELETE `/api/admin/products/{id}` | Mesmo teste: histórico intacto, desativação lógica |
| RF08 | Funcionário autorizado muda status | Cozinha/pedidos | POST `/api/orders/{id}/status` | Fluxo E2E; permissões/versão/transições |
| RF09 | CRUD fornecedores | Fornecedores | GET/POST/PUT/DELETE `/api/admin/suppliers` | Rotas OpenAPI e navegação E2E; vínculo N:N implementado; CRUD completo adicional testado em API |
| RF10 | CRUD matérias-primas | Estoque e insumos | GET/POST/PUT/DELETE `/api/admin/ingredients` | Permissão almoxarife; ajuste e restrição de saldo; CRUD adicional API |
| RF11 | Cadastro funcionário/dados/acesso | Funcionários | GET/POST/PUT/DELETE `/api/admin/employees` | Teste restrição ao gerente; CRUD adicional API; senha Argon2 |
| RF12 | Login usuário/senha | Acesso da equipe | POST `/api/auth/login`, GET `/api/session`, POST `/api/auth/logout` | Login dos quatro perfis; CSRF e limite de tentativas |
| RF13 | Funcionário pede em nome do cliente | Novo pedido/mesa/comanda | POST `/api/tabs`, POST `/api/orders` | `test_service_table_employee_link`; vínculo não nulo |

## Regras de negócio

| ID | Regra | Serviço/backend | Verificação |
|---|---|---|---|
| RN01 | Alterar/cancelar só antes do preparo | `edit_order`, `transition`, bloqueio `FOR UPDATE`, versão | Rejeição após preparo, rollback de reserva, versões concorrentes |
| RN02 | Cancelamento exclusivo do gerente | `transition`: manager + waiting | Funcionário comum/cliente recebem 403; gerente cancela/libera; preparo recebe 409 |
| RN03 | Pedido enviado contém produto | `OrderInput.items` min_length=1; item quantity>0 | `test_empty_rejected` |

## Não funcionais — mapeamento provisório

| ID provisório | Eixo derivado desta solicitação | Implementação | Evidência/limite |
|---|---|---|---|
| RNF01* | Atualização em até 3 s com app ativo | Polling 2 s, invalidação, backoff, pausa em aba inativa, indicação de desatualização | Cinco amostras locais `latency-local.json`; não certificado na Neon/Vercel |
| RNF02* | Processar ao menos 10 pedidos concorrentes | Transações, locks em banco, constraints, idempotência | Testes: dez distintos, dez reenvios iguais, falta de estoque com concorrência |
| RNF03* | Interface responsiva/acessível em português | Layout 390/1024/1440, labels, Radix Dialog, foco, estados, teclado, cores+ícones+texto | E2E/screenshot; revisão visual; auditoria de acessibilidade documentada em TESTES |
| RNF04* | Segurança/autorização | Argon2, cookie HttpOnly/Secure, CSRF, RBAC/propriedade, login limitado, SQL parametrizado | Testes CSRF, perfil, outro cliente, limitação login; cookies Secure dependem HTTPS externo |
| RNF05* | Persistência consistente e implantação | PostgreSQL, SQLAlchemy, Alembic, snapshots, TLS, pooling, monorepo, configs Vercel | PostgreSQL local/migrations/build verificados; Neon/Vercel não implantados |
| RNF06* | Instalação PWA/offline seguro | Manifest/ícones/maskable, SW público, carrinho local, confirmação exige conexão, atualização por aviso | E2E do build offline e inspeção de cache; instalação física não certificada |
| RNF07* | Integrações desacopladas/transparentes | Protocolos Python, gateway/app demonstrativo, ID externo único, sem cobranças | Teste ID externo e pendência/falha; integração real depende provedores |

`*` Numeração proposta, sem equivalência afirmada aos RNFs originais do WhatsApp.

## Complementos

| Tema | Tela/API | Verificação |
|---|---|---|
| Mesa/comanda/conta | Mesas e Caixa; `/tables`, `/tabs`, `/tabs/{id}/close` | Pedido atendimento por mesa, estados derivados, quitação integral |
| Reserva/consumo/liberação | Ficha técnica, Estoque; `/stock/{id}/movements`, `/stock/movements` | Consumo único, cancelamento/liberação, ajuste, rollback, concorrência |
| Histórico de preço/receita | Pedidos/histórico, snapshots de item | Mudança de preço/receita não altera pedido anterior |
| Pagamento separado | Caixa/Meus pedidos; `/tabs/{id}/payments` | Pendência/falha sem receita; idempotência e fluxo completo |
| Dashboard | `/dashboard` | Agregações SQL, somente pagamentos paid; sem números de interface inventados |
| Auditoria | `/audit` | Responsável/horário/motivo persistidos nas operações |
