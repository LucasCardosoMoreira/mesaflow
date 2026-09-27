# Modelo implementado

Os nomes de tabela seguem inglês no código; a documentação e a interface usam português. `menus` representa categorias do cardápio público. PKs UUID, exceto associações com PK composta, sessão com hash de token e pedido com número sequencial de exibição adicional. Número do pedido não concede acesso.

```mermaid
erDiagram
    FUNCIONARIO o|--o{ SESSAO : autentica
    FUNCIONARIO o|--o{ PEDIDO : registra
    SESSAO o|--o{ PEDIDO : possui
    MESA o|--o{ COMANDA : recebe
    COMANDA ||--o{ PEDIDO : agrega
    COMANDA ||--o{ PAGAMENTO : recebe
    PEDIDO ||--|{ ITEM_PEDIDO : contem
    PRODUTO ||--o{ ITEM_PEDIDO : origina
    CARDAPIO ||--o{ PRODUTO : categoriza
    PRODUTO ||--|{ COMPOSICAO : usa
    MATERIA_PRIMA ||--o{ COMPOSICAO : integra
    FORNECEDOR ||--o{ FORNECEDOR_INSUMO : fornece
    MATERIA_PRIMA ||--o{ FORNECEDOR_INSUMO : fornecido
    PEDIDO ||--|{ HISTORICO_STATUS : registra
    PEDIDO o|--o{ MOVIMENTACAO_ESTOQUE : motiva
    MATERIA_PRIMA ||--o{ MOVIMENTACAO_ESTOQUE : movimenta

    FUNCIONARIO { string id PK string username UK string password_hash string role boolean active }
    SESSAO { string id PK string employee_id FK string csrf datetime expires_at }
    CARDAPIO { string id PK string name UK boolean active }
    PRODUTO { string id PK string category_id FK string name decimal price string image boolean active }
    MATERIA_PRIMA { string id PK string name UK string unit decimal balance decimal reserved decimal minimum boolean active }
    COMPOSICAO { string product_id PK,FK string ingredient_id PK,FK decimal quantity string unit }
    FORNECEDOR { string id PK string cnpj UK string name boolean active }
    FORNECEDOR_INSUMO { string supplier_id PK,FK string ingredient_id PK,FK }
    MESA { string id PK int number UK int seats }
    COMANDA { string id PK string table_id FK string name boolean closed datetime created_at }
    PEDIDO { string id PK int number UK string client_id FK string employee_id FK string tab_id FK string status string payment_method string mode decimal total int version string external_id UK }
    ITEM_PEDIDO { string id PK string order_id FK string product_id FK string name decimal price int quantity string notes json recipe_snapshot }
    PAGAMENTO { string id PK string tab_id FK decimal amount string status string method string provider string actor }
    HISTORICO_STATUS { string id PK string order_id FK string status string actor string reason datetime created_at }
    MOVIMENTACAO_ESTOQUE { string id PK string ingredient_id FK string order_id FK decimal quantity string kind string actor string reason datetime created_at }
```

## Complementos justificados

| Entidade | Necessidade |
|---|---|
| Sessão/identificação de cliente (`sessions`) | Isolar pedidos de visitantes e autenticar funcionários por cookie; hash do token persistido e validade |
| Mesa (`tables`) | Consumo local e mapa derivado das contas ativas |
| Comanda (`tabs`) | Agrupar pedidos, total e quitação integral; uma comanda ativa por mesa |
| Item de pedido (`order_items`) | Quantidade, observações, nome/preço e receita congelados |
| Pagamento (`payments`) | Separar escolha de forma e confirmação efetiva; registrar sucesso/pendência/falha |
| Histórico (`status_events`) | Responsável, motivo, horário e linha do tempo |
| Movimentação (`stock_moves`) | Rastrear entrada/ajuste, reserva, liberação e consumo |
| Auditoria (`audits`) | Rastreabilidade de ações administrativas, cancelamento, acesso e recebimento |
| Idempotência (`idempotency`) | Impedir criação/recebimento duplicados mesmo entre instâncias; fingerprint detecta payload alterado |
| Limite de login (`login_limits`) | Limitação de tentativas persistida, com janela e contagem |

Índice único parcial de `tabs.table_id` onde `closed=false` protege a comanda ativa. Chaves e FKs protegem associações; unique em usuário, categoria, insumo, CNPJ, número de mesa/pedido e ID externo. Constraints impedem preço/quantidade inválidos, status/papel desconhecido e reserva/saldo negativos. Índices em status/data do pedido, sessão do cliente, comanda, composição e datas dos históricos suportam consultas frequentes.

Totais/preços `NUMERIC(12,2)` e insumos `NUMERIC(14,3)`. Timestamps `TIMESTAMP WITH TIME ZONE`, gerados em UTC; exibição em America/Sao_Paulo. `active=false` preserva históricos. Composição atual fica normalizada; `recipe_snapshot` JSON no item é uma cópia histórica intencional e contém IDs/quantidades/unidades.

Estados financeiros vêm de pagamentos da comanda, nunca do valor `payment_method` no pedido. O campo status do pedido tem seis valores, com fluxos validados no serviço. Não há enumeração de IDs para controle de acesso; o backend verifica propriedade a cada operação.

As regras RN03 e ficha técnica mínima são validadas no serviço, porque constraints de linha não conseguem exigir filhos em todas as etapas da inserção. Código de referência: `backend/app/models.py`; DDL reproduzível na migração Alembic inicial.
