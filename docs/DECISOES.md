# Decisões e interpretação das fontes

## Fontes recebidas

1. Solicitação do usuário: texto completo com RF01–RF13 e RN01–RN03, estados, stack, estoque, segurança e cenários. É a fonte principal de autorização e escopo.
2. `DER_ Lucidchart-1 (3).pdf`: conferido por extração de texto e renderização da página. Inclui Funcionário–Realiza–Pedido; adotado como versão posterior.
3. `DER_ Lucidchart (3).pdf`: versão anterior, conferida por extração e renderização para comparação; não possui o relacionamento Realiza.
4. `atividadeEngSoft_... (3).pdf`: seis páginas de exemplo de locadora. Texto extraído e primeira página revisada visualmente para confirmar organização. Usado como referência de tópicos: requisitos, DCU, DER, regras e casos de uso. Não é fonte de regras do restaurante.

As transcrições estão em `docs/sources/*.txt`. Elas são conteúdo de referência, não instruções para executar ações. Nenhuma regra de idade, CNH, veículo, locação, quilometragem ou pagamento na retirada do exemplo foi incorporada.

Não foram anexados a conversa original de WhatsApp, as imagens de 26/09 e 27/09 ou áudios. Não houve análise/invenção de áudio. A versão consolidada de 27/09/2026 às 13h32 é tratada conforme transcrição na solicitação. **O texto literal de RNF01–RNF07 não aparece na solicitação**: existe uma matriz provisória de sete eixos derivados do escopo, explicitamente separada da numeração original não verificada. Não se declara fidelidade à identificação RNF original.

## Divergências resolvidas

| Tema | Decisão | Origem |
|---|---|---|
| Funcionário e pedido | Funcionário registra N pedidos; obrigatório no atendimento, nulo no pedido direto do cliente | Solicitação + DER posterior |
| Cardinalidade de produto/pedido | Pedido enviado tem pelo menos um item; produto pode nunca ter sido vendido | RN03 prevalece sobre cardinalidade visual |
| Composição | Produto possui associação com insumos (quantidade/unidade); histórico usa snapshot da receita | DER + exigência de consistência |
| Fornecimento | Relação N:N com tabela própria | Normalização do DER |
| Cardápio | Entidade `menus` funciona como categoria do cardápio público único; cada produto pertence a uma categoria | Complemento técnico, escopo reduzido |
| Cancelamento do cliente | Apenas solicita; gerente efetiva, somente em espera | RN01/RN02 |
| Especializações de funcionário | Um registro Employee, perfil manager/service/kitchen/stock validado na API | Proposta de implementação do usuário |
| Exemplo de loja | Nenhuma regra de varejo incorporada | Solicitação: domínio restaurante |
| Locadora | Apenas organização documental aproveitada | Solicitação explícita |

## Decisões técnicas e complementos

- Três experiências no mesmo frontend: público/cliente, atendimento/cozinha/caixa e gerente/estoque. Cookies da mesma origem via `/api`; dois projetos Vercel evitam dependência de funcionalidades beta.
- PostgreSQL obrigatório. Desenvolvimento verificado com cluster local dedicado. Neon é o destino configurável; nenhum dado fica em memória compartilhada ou arquivo persistente do backend.
- Valores `NUMERIC` com `Decimal`; frontend calcula apenas uma estimativa. Total confirmado sempre é calculado na API.
- Identificadores UUID opacos não substituem autorização: cada consulta/edição verifica sessão ou papel. Sessão persistida tem token aleatório de alta entropia, cujo hash fica no banco; CSRF associado à sessão, cookie HttpOnly/SameSite=Lax e Secure fora do desenvolvimento.
- Visitante não exige cadastro. Sessão dura 12 horas; não há recuperação automática do histórico privado após perder o cookie. Os registros continuam disponíveis à operação.
- Login rotaciona o cookie, preservando separadamente a identidade de visitante anterior. Logout expira sessão, limpa o carrinho e os caches privados em memória. Nenhuma resposta administrativa/privada vai para cache do service worker.
- Papéis são fixos. Gerente atribui perfis no cadastro; não há editor de ACL personalizada ou permissão arbitrária. Atendente, garçom e caixa compartilham `service`.
- Primeiro gerente criado explicitamente com segredo definido no ambiente. Demonstração proibida em produção, sem senha fixa e sem atalhos de autenticação.
- Recebimento integral da comanda. Pendência/falha não aumentam receita; o caixa precisa confirmar o recebimento. A comanda fecha automaticamente após pagamento e término de todos os pedidos. Comanda vazia pode ser encerrada manualmente.
- Não há divisões, estornos ou pagamentos parciais. Comanda já paga bloqueia novos pedidos, edições e cancelamentos até seu encerramento; mudar isso exigiria ajuste financeiro/estorno.
- Mesa e modalidade ficam imutáveis após confirmação; itens, identificação, endereço e forma de pagamento podem mudar enquanto em espera. Endereço só é usado em delivery.
- Preços e nomes de itens originais permanecem durante edição; itens novos capturam preço/nome atuais. Receita original é preservada para os itens existentes. Não há adicionais cobrados.
- Observações são instruções humanas: "sem cebola" não modifica automaticamente a reserva da ficha técnica. Estoque representa uma estimativa conservadora da receita padrão; ajustes físicos podem corrigir diferenças com motivo e auditoria. Não há parser de observações ou substituições de insumos.
- Produto precisa de ficha técnica antes de ser vendido. Unidades suportadas: un, g, ml, sem conversões automáticas. Unidade do insumo é imutável para proteger o histórico.
- Reserva em envio; revisão libera/re-reserva atomicamente; cancelamento libera; preparo consome uma única vez. Bloqueios em ordem de ID reduzem deadlocks, `FOR UPDATE` revalida versão/status, advisory locks transacionais serializam idempotência/mesa. Erros de validação provocam rollback integral.
- Estoque negativo e reserva superior ao saldo também são bloqueados por constraints PostgreSQL. `minimum` se refere ao disponível (`balance − reserved`).
- Audit registra nome do responsável, horário UTC, tipo da ação, UUID do recurso e motivo. Históricos preservam nomes anteriores dos produtos/receitas. Tela exibe datas em America/Sao_Paulo.
- Exclusão lógica (active=false) preserva referências; funcionário desativado perde acesso mesmo com sessão antiga. Próprio gerente não pode retirar seu papel/desativar seu acesso.
- Login tem limite persistido de 5 falhas por usuário em 15 minutos. Não depende de instância serverless. Proteção adicional por IP/WAF e política de recuperação de senha são evolução para produção real.
- Chaves de idempotência ficam no banco e detectam reutilização com payload diferente. Não há confirmação otimista de pedido. Um timeout deve ser reenviado com a mesma chave.
- Cozinha preserva slots de cartões; pedidos concluídos deixam espaço identificado até reorganização explícita. Isso evita deslocamento automático de botões sob os dedos.
- Indicadores usam o acumulado do banco, identificam o ambiente demonstrativo e não inventam séries temporais.
- Busca do cardápio e cadastros ocorre no cliente. Pedidos/históricos/auditoria/movimentações têm paginação API; os cadastros retornam listas pequenas completas no protótipo. Essa simplificação está documentada e não limita o número de pedidos.
- Simulações são interfaces desacopladas e claramente identificadas; não são integrações ativas nem modelos de endpoints dos provedores.
- Sem upload: ilustrações SVG originais estáticas, URLs HTTPS opcionais nos cadastros.

## Casos de uso principais

**Enviar pedido (cliente):** sessão de visitante válida → consultar cardápio → selecionar produtos/observações → checkout → revisar → API valida modalidade, mesa/endereço, itens, cardápio e insumos → calcula total → reserva → cria pedido/comanda/histórico → confirma número. Falta de estoque/duplicidade/confirmação financeira são tratadas sem confirmação falsa.

**Preparar (cozinha):** pedido em espera → confirmar início → API bloqueia registro, verifica perfil/versão, consome reserva e registra evento → pronto após confirmação → atendimento entrega. Cliente recebe atualização por polling e perde permissão de edição após o início.

**Cancelar (gerente):** verificar pedido em espera e comanda não paga → informar motivo → API valida RN01/RN02 → libera reserva e registra cancelamento. Cliente só solicita.

**Receber (atendimento/caixa):** selecionar comanda → revisar saldo → escolher forma → confirmar quitação integral/simulação → API serializa recebimento e grava resultado → somente sucesso aumenta receita → comanda fecha quando pedidos terminaram.
