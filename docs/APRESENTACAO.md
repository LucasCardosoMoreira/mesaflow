# Roteiro acadêmico — 8 a 10 minutos

## Preparação

Abra quatro sessões independentes: cliente no celular/390 px, atendimento no desktop, cozinha no tablet/1024 px e gerente no desktop. Pode usar contextos separados/incógnito. Contas e senhas vêm de `backend/.env`. Use banco demonstrativo exclusivo, com seed inicial. Não é necessário serviço externo para a apresentação local.

1. **Contexto (1 min):** mostrar restaurante, atores e fluxo: cardápio → pedido → cozinha → entrega → pagamento. Explicar que os PDFs de DER foram normalizados e a locadora serviu só de referência documental.
2. **Cliente (1,5 min):** buscar Classic da casa; abrir detalhe; adicionar 1 unidade com "sem cebola"; revisar carrinho. Identificar nome, escolher retirada/mesa/delivery e forma de pagamento. Confirmar e mostrar status Em espera + pagamento Pendente. Número não dá acesso a outro cliente.
3. **Edição e regra (1 min):** antes do preparo, aumentar quantidade. Na cozinha confirmar Iniciar preparo. Cliente recebe atualização e não pode editar; uma chamada direta à API também seria recusada (mostrar teste/OpenAPI).
4. **Cozinha e entrega (1 min):** observações destacadas, tempo decorrido, responsável e próximo passo. Marcar Pronto; atendimento confirma entrega. Para delivery demonstrar Pronto → Em entrega → Entregue, sem pular etapas.
5. **Caixa (1 min):** conferir saldo. Primeiro simular pendência/falha: receita permanece igual. Depois sucesso integral: pagamento Pago e comanda encerrada quando todos os pedidos foram entregues. Nenhuma cobrança real.
6. **Cancelamento (1 min):** criar outro pedido em espera; cliente solicita cancelamento. Gerente informa motivo e cancela; comparar estoque reservado antes/depois. Pedido em preparo não pode ser cancelado nem pelo gerente. Funcionário comum recebe 403.
7. **Administração/estoque (1 min):** dashboard derivado do banco, ficha técnica, fornecedores e insumos, movimentação com motivo, funcionários por perfil e auditoria. Alterar preço sem modificar pedido antigo. Não desativar produto usado no fluxo principal antes de terminar a apresentação.
8. **Qualidade (1 min):** mostrar resultados dos testes de API, dez pedidos simultâneos e medição local entre sessões. Abrir build PWA, carregar cardápio online, desligar conexão e editar rascunho. Confirmar pedido fica bloqueado. Reconectar e revalidar.

Feche mostrando a matriz, o diagrama e a lista de limitações: RNF original não anexado, integração externa demonstrativa, quitação integral, Neon/Vercel dependentes de configuração e medição externa pendente. Não afirmar homologação ou deploy inexistente.
