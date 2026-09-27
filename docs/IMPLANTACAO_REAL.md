# Implantação realizada — 27/09/2026

- Aplicação: https://mesaflow-kappa.vercel.app
- Backend: https://mesaflow-api.vercel.app
- OpenAPI pela mesma origem: https://mesaflow-kappa.vercel.app/api/docs
- Repositório privado: https://github.com/LucasCardosoMoreira/mesaflow
- Vercel: equipe `lucas-projects-8e7372f5`, projetos `mesaflow` (root `frontend`, Vite, Node 22) e `mesaflow-api` (root `backend`, FastAPI, Python 3.12), ambos vinculados ao GitHub.
- Neon: projeto `MesaFlow`, ID `crimson-base-02061919`, PostgreSQL 18 em AWS us-east-1. Projeto separado do Portaria.

## Ambiente de apresentação

A URL pública usa o alvo de publicação `production` da Vercel, mas a aplicação está explicitamente em `ENVIRONMENT=preview`, `DEMO_MODE=true`, conectada somente à branch Neon `demonstracao`. É um ambiente acadêmico com dados fictícios e pagamentos simulados; não é uma operação comercial de produção. A branch `desenvolvimento` também recebeu migrações e seed, e é a conexão configurada para o alvo preview do backend. A branch padrão original do Neon ficou sem dados demonstrativos, reservada para futura produção.

O proxy `/api` usa o backend publicado, cookies HttpOnly/Secure/SameSite=Lax e origem exata `https://mesaflow-kappa.vercel.app`. Não foi necessário habilitar CORS aberto nem desativar proteção de implantação. URLs de preview distintas exigem ajustar o proxy e `APP_ORIGIN` para o par correspondente antes de usá-las; a verificação abaixo cobre a URL estável da apresentação.

## Segredos e persistência

Conexão pooled com TLS somente no backend. Migrações executadas explicitamente com conexão direta; seed idempotente executado uma vez em cada branch demonstrativa. Senhas de inicialização não foram incluídas nas variáveis de execução da Vercel. Nenhum segredo foi enviado ao GitHub. Arquivos `.env`, `.cloud`, `.vercel`, caches, dependências e PostgreSQL local são excluídos do repositório/implantação. As credenciais de demonstração são as mesmas já fornecidas localmente, definidas por configuração.

## Verificações executadas no ambiente publicado

1. Playwright: `E2E_URL=https://mesaflow-kappa.vercel.app npx playwright test e2e/mesaflow.spec.ts --grep "Cardápio, carrinho" --reporter=line`: **1 teste passou em 20,7 s**. Fluxo cliente → alteração em espera → cozinha → preparo → pronto → atendimento → entregue → caixa → pagamento simulado pago, com navegador e API reais usando Neon.
2. Os quatro logins `gerente`, `atendimento`, `cozinha`, `estoque` foram validados pela API publicada. Funcionários comuns receberam HTTP 403 ao consultar `/api/admin/employees`.
3. Cookies de sessão conferidos com HttpOnly, Secure e SameSite=Lax.
4. Health do backend e pelo proxy: HTTP 200, `status=ok`, `demo=true`.
5. Cardápio, OpenAPI, login, rota profunda `/app/mesas`, manifest e service worker: HTTP 200. Evidência em `cloud-checks.json`.

O teste criou um pedido fictício de apresentação, entregue e pago por simulação, que permanece no histórico. Os screenshots `cliente-mobile.png` e `cozinha-tablet.png` foram atualizados durante este teste externo. Os demais resultados de `TESTES.md` continuam sendo os resultados locais previamente documentados: a carga de dez pedidos, instalação física de PWA e meta de atualização entre dispositivos não foram recertificadas na nuvem nesta implantação. Integrações iFood/99Food/gateway permanecem simulações.

## Ajustes necessários na implantação

A Vercel usa `uv` para instalar o projeto Python. Foi necessário declarar build backend setuptools, restringir descoberta de pacotes a `app*` e declarar dependências dinâmicas a partir de `requirements.txt`, evitando que `migrations` fosse tratado como pacote. `.vercelignore` impede envio de caches locais sem permissões de leitura. O frontend usa o alias público `mesaflow-kappa.vercel.app`, pois `mesaflow.vercel.app` não foi atribuído a esta conta.
