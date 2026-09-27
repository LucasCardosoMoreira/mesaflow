# Atualização visual a partir do modelo Stitch

Referência fornecida: `stitch_meu_pit_dog_pwa (1).zip`, com telas de início do atendimento, novo pedido, cozinha e mesas/contas. Os HTMLs e DESIGN.md foram tratados como material de design, não como novos requisitos de negócio.

## Telas atualizadas

- `/app`: início operacional para gerente e atendimento. Atalho principal de novo pedido, cartões de mesas, preparo e contas com saldo, mais pedidos prontos ou em espera há 15 minutos. Valores derivados da API. O dashboard gerencial continua disponível em `/app/gestao`.
- `/app/novo`: catálogo e comanda juntos no desktop/tablet. Quantidades, observações, identificação, mesa, modalidade, pagamento previsto e revisão continuam funcionando. No celular, botão fixo leva à comanda e transfere o foco. O pedido só é confirmado após resposta do backend.
- `/app/cozinha`: filtros por etapa, contadores reais, observações destacadas, ações laranja/verde, opção de ampliar o texto. Polling mantém posições dos cartões; reorganização ocorre por ação explícita.
- `/app/mesas`: indicadores clicáveis, busca por mesa/cliente, mapa com status escrito e saldo. Detalhes aparecem ao lado no desktop e em diálogo acessível no tablet/celular.
- Navegação da equipe: item Novo pedido permanente, acesso Início para atendimento, fundo claro, item ativo laranja, identificação do operador e do modo de demonstração. Menu fechado em telas pequenas também fica fora da navegação por teclado.

## Interpretação do modelo

Foram usados cartões brancos, superfícies claras azuladas, laranja queimado, verde para conclusão e recebimento, tipografia sem serifa e áreas de toque confortáveis. Mantidos o nome MesaFlow e as imagens estáticas existentes. Relógio e data usam America/Sao_Paulo.

Não foram copiados dados inventados, temperatura da chapa, tempo médio não calculado, sons não implementados, setores de mesas inexistentes, impressão inexistente ou promessa de operar pedidos offline. As regras de permissão, cancelamento, estoque, cálculo de preços e pagamento continuam no backend. O atendimento acompanha a fila pela tela de pedidos; não ganha acesso às ações exclusivas da cozinha.

## Verificação local em 27/09/2026

- Build TypeScript/Vite/PWA concluído.
- Dois testes existentes passaram (18,6 s): cliente → alteração → cozinha → entrega → caixa; cadastros/ficha técnica/dashboard e acesso de almoxarife.
- Teste operacional novo passou (8,9 s): filtros, seleção de mesa, detalhes laterais, pedido por mesa com comanda integrada, botão móvel de comanda, visualização pela cozinha, filtros e ampliação de texto.
- As quatro telas foram verificadas em 1440×1000, 1024×768 e 390×844, sem rolagem horizontal.
- Axe não detectou violações WCAG A/AA nas quatro telas operacionais verificadas. Evidência: `redesign-accessibility.json`; capturas: `screenshots/redesign/`.
- Teste adicional de acessibilidade passou (4,6 s): cardápio, modal de produto, login e dashboard gerencial, sem violações detectadas.
- Uma rolagem horizontal inicialmente identificada no cardápio móvel foi corrigida com limites dos filhos do grid e rolagem interna das categorias. O teste usa nomes únicos para não confundir pedidos de execuções anteriores.

## Verificação da publicação em 27/09/2026

- Commit de implementação `c0438ba` publicado automaticamente pelo GitHub na Vercel, com estado READY.
- Teste operacional executado em `https://mesaflow-kappa.vercel.app`: passou em 20,0 s. Incluiu autenticação, quatro telas nos três tamanhos, verificações Axe, comanda integrada e envio de pedido por mesa visto pela cozinha.
- Capturas em `screenshots/redesign/` e `redesign-accessibility.json` foram atualizadas com essa execução online.

Os testes usam dados fictícios e deixam seus pedidos no histórico. Nenhuma cobrança real foi realizada. Resultados automatizados não equivalem a auditoria manual completa de acessibilidade ou certificação em dispositivos físicos.
