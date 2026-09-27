# MesaFlow

Protótipo acadêmico funcional de gestão de pedidos para restaurante/lanchonete. React + TypeScript + Vite, Tailwind CSS, componentes Radix acessíveis, React Router, TanStack Query, React Hook Form e Zod. API FastAPI/Pydantic, SQLAlchemy, Alembic e PostgreSQL. Preparado para Neon e Vercel; não há acesso ao banco pelo navegador.

## Executar

Pré-requisitos: Node.js 22 LTS, Python 3.12 e PostgreSQL 16 ou superior (validado com 18). O ambiente entregue tem dependências instaladas e um cluster local exclusivo em `.postgres`, porta 55432.

```powershell
# Na raiz do repositório
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
npm.cmd --prefix frontend ci

# Opcional: usar o PostgreSQL instalado no Windows para o banco local.
# O script restringe o servidor a 127.0.0.1; autenticação trust é SOMENTE local.
.\scripts\start-local-db.ps1

Copy-Item backend/.env.example backend/.env
```

Edite `backend/.env`: configure `DATABASE_URL`, `BOOTSTRAP_PASSWORD` e `DEMO_PASSWORD` com no mínimo 12 caracteres. `DEMO_MODE=true` é permitido apenas fora de produção. Não há senha padrão embutida no código. No ambiente local preparado nesta entrega, as senhas aleatórias já estão no arquivo ignorado `backend/.env`.

```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.seed
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal, na raiz:

```powershell
npm.cmd --prefix frontend run dev
```

Abra **http://localhost:5173** (use exatamente esse host, correspondente a `APP_ORIGIN`). API OpenAPI: **http://localhost:8000/api/docs**. O proxy Vite encaminha `/api` e preserva os cookies na mesma origem. Para usar celular real, configure um endereço de rede e `APP_ORIGIN` correspondente ou uma implantação HTTPS; a configuração local entregue escuta somente loopback.

### Contas

| Usuário | Perfil | Senha configurada |
|---|---|---|
| gerente | Gerente | `BOOTSTRAP_PASSWORD` |
| atendimento | Atendimento/garçom/caixa | `DEMO_PASSWORD` |
| cozinha | Cozinha | `DEMO_PASSWORD` |
| estoque | Almoxarife | `DEMO_PASSWORD` |

`python -m app.seed` é explícito e idempotente: cria o primeiro gerente, sem sobrescrever senhas já cadastradas. Sem demonstração, cria apenas o gerente inicial. Para trocar senhas depois, use Funcionários. Nunca chama migrations ou seed em startup/requisições. Bootstrap deve ser executado uma vez, em um único processo de manutenção.

Para testar cliente e funcionários simultaneamente, use perfis separados, janela anônima ou navegadores diferentes. Uma sessão de cliente não equivale a uma conta cadastrada: o cookie secreto tem validade de 12 horas. Encerrar ou perder essa sessão elimina o acesso de visitante; a equipe mantém o histórico operacional. Não compartilhe números de pedido como credenciais.

## Funciona

- Cardápio com imagens estáticas originais, categorias, busca, disponibilidade, quantidade e observações; carrinho local e checkout revisado.
- Cliente por sessão segura; pedidos individuais, retirada, delivery e mesa; acompanhamento, edição em espera e solicitação de cancelamento.
- Atendimento registra pedidos com funcionário vinculado, abre comandas e entrega pedidos. Mapa de mesas deriva da comanda ativa.
- Cozinha inicia e conclui preparo; cartões preservam posições durante polling. Reagrupamento explícito pelo usuário.
- Caixa registra quitação integral; estado financeiro separado do pedido; comandas encerram quando todos os pedidos terminam e o saldo está quitado.
- Gerente cancela somente antes do preparo. Produtos, categorias, insumos, fornecedores e funcionários têm cadastro, edição e desativação lógica.
- Fichas técnicas, associação fornecedor–insumo, reservas, consumo, liberação e ajustes transacionais de estoque.
- Dashboard com dados efetivos do banco, ranking, alertas, histórico e auditoria.
- Idempotência em pedidos/recebimentos, controle de versão, bloqueios PostgreSQL, validação e autorização na API.
- PWA instalável em navegadores compatíveis; cache apenas de assets e cardápio público; carrinho como rascunho local; operações offline bloqueadas.

## Simulado e dependências externas

Gateway de pagamento, iFood e 99Food são **Demonstração**, com contratos Python em `backend/app/integrations.py`. Não há QR Pix real, cobrança, dados de cartão nem conexão ativa com provedores. Pagamentos reais dependem de contrato, credenciais, homologação, callbacks autenticados e reconciliação. Fora da demonstração o caixa registra apenas recebimento manual confirmado por funcionário.

Divisão de conta, pagamento parcial, estorno, taxa de entrega, adicionais cobrados, compras avançadas, fiscal, folha e contabilidade estão fora do protótipo. Pedidos de comanda paga não podem ser alterados/cancelados; liberar isso exigiria estorno consistente. A modalidade/mesa é imutável após o envio. Receita e preço de itens já pedidos são preservados, inclusive numa edição em espera; novos itens usam os valores atuais. Observações não modificam automaticamente a receita ("sem cebola" é orientação humana), conforme registrado em [decisões](docs/DECISOES.md).

Não houve implantação externa. Neon/Vercel dependem da configuração de projetos, URLs e credenciais. O banco executado na verificação foi PostgreSQL local real, não um mock ou SQLite.

## Neon e Vercel

Siga [DEPLOY.md](docs/DEPLOY.md). Dois projetos do mesmo repositório: raízes `backend` e `frontend`. FastAPI usa entrada `app.main:app` em `pyproject.toml`; Vite usa build `dist`. Substitua `REPLACE-BACKEND` em `frontend/vercel.json` antes de implantar. A regra `/api` precede o fallback da SPA.

Banco Neon: URL com `postgresql+psycopg://`, TLS `sslmode=require`, hostname `-pooler` para a aplicação e URL direta para Alembic. Credenciais apenas no backend. Ambientes development, preview e production usam branches/bancos separados; nunca aponte os testes ao banco real.

Documentação oficial conferida em 27/09/2026: [FastAPI na Vercel](https://vercel.com/docs/frameworks/backend/fastapi), [Vite na Vercel](https://vercel.com/docs/frameworks/frontend/vite), [rewrites](https://vercel.com/docs/routing/rewrites), [pooling Neon](https://neon.com/docs/connect/connection-pooling). Não há configuração legada `@vercel/python` com `builds`/`routes`.

## Testes e PWA

Os testes de API usam banco **exclusivo** cujo nome termina em `_test`; aplicam Alembic e limpam apenas esse banco. O script local cria `mesaflow_test`.

```powershell
cd backend
# Opcional: TEST_DATABASE_URL para outro banco exclusivo de testes
..\.venv\Scripts\python.exe -m pytest -q
..\.venv\Scripts\python.exe -m alembic check
..\.venv\Scripts\python.exe -m pip check
cd ..
npm.cmd --prefix frontend run build
# Com Chrome instalado, backend e frontend locais em execução
npm.cmd --prefix frontend run test:e2e
```

O service worker fica desabilitado no desenvolvimento. Para testar a PWA construída, pare o servidor Vite dev e execute:

```powershell
npm.cmd --prefix frontend run preview -- --port 5173
# Em outro terminal na raiz:
$env:E2E_PWA_URL='http://localhost:5173'
npm.cmd --prefix frontend run test:e2e -- --grep 'PWA'
```

Use Chrome/Edge DevTools → Application para Manifest/Service Workers/Cache Storage. `localhost` é contexto seguro para teste; produção requer HTTPS. A página `/offline.html` explica a contingência. Navegações offline recebem a SPA pré-carregada. O cardápio só funciona offline após uma primeira consulta online. Nova versão gera aviso, sem reiniciar automaticamente durante trabalho.

Polling aproximadamente a cada 2 segundos nas telas operacionais; TanStack Query deduplica requests da mesma chave, pausa em abas inativas, repete com backoff e invalida após ações. O resultado medido localmente e as limitações externas estão em [TESTES.md](docs/TESTES.md) e [latency-local.json](docs/latency-local.json). Não se presume que o intervalo de polling prove desempenho na Neon/Vercel.

## Documentação acadêmica

- [Decisões e análise das fontes](docs/DECISOES.md).
- [Matriz de rastreabilidade RF/RN/RNF](docs/RASTREABILIDADE.md) — numeração RNF provisória porque o texto original RNF01–RNF07 não foi anexado.
- [Modelo de dados e diagrama](docs/MODELO.md).
- [Roteiro de apresentação](docs/APRESENTACAO.md).
- [Testes efetivamente executados](docs/TESTES.md).
- [Capturas das interfaces](docs/screenshots).

Para substituir o nome, configure `VITE_APP_NAME` no frontend e ajuste os títulos do manifest (`frontend/vite.config.ts`) e OpenAPI (`backend/app/main.py`). As imagens locais não dependem de serviços externos ou uploads no disco do backend.
# Aplicação publicada

Ambiente acadêmico de demonstração: https://mesaflow-kappa.vercel.app. Código salvo no repositório privado https://github.com/LucasCardosoMoreira/mesaflow. Detalhes de Neon, Vercel e testes externos em [docs/IMPLANTACAO_REAL.md](docs/IMPLANTACAO_REAL.md).

