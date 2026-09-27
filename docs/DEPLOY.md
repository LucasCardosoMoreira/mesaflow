# Neon e Vercel — implantação reproduzível

Configuração verificada contra documentação oficial em 27/09/2026:

- [FastAPI na Vercel](https://vercel.com/docs/frameworks/backend/fastapi): entrada FastAPI `app`, inclusive módulo customizado por `[tool.vercel].entrypoint`; aplicativo como uma Function com Fluid compute.
- [Vite na Vercel](https://vercel.com/docs/frameworks/frontend/vite): preset Vite e rewrite SPA para deep links.
- [Rewrites](https://vercel.com/docs/routing/rewrites): encaminhamento a origem externa permite proxy da API.
- [Conexões Neon](https://neon.com/docs/connect/connection-pooling): pooled para aplicação, direta para migrações.

Não houve deploy nesta entrega. As configurações foram escritas e o build/migrations foram executados localmente; o comportamento da plataforma, domínio, cookies através do proxy, headers e cold start precisa ser conferido na implantação real.

## 1. Banco

Crie projeto Neon e branches independentes de desenvolvimento, preview/demonstração e produção. Use banco exclusivo também para testes automatizados. Copie as URLs pooled/direta para o backend, sem imprimi-las em logs.

```dotenv
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@ep-example-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require
DATABASE_URL_UNPOOLED=postgresql+psycopg://USER:PASSWORD@ep-example.us-east-2.aws.neon.tech/neondb?sslmode=require
```

Codifique caracteres especiais de usuário/senha conforme URL. O backend usa `NullPool`, deixando o pooling ao PgBouncer do Neon, com prepared statements automáticos desabilitados para compatibilidade. Locks são transacionais, não locks de sessão. `sslmode=require` é exigido fora do desenvolvimento; para políticas mais rígidas use validação de certificados conforme o provedor.

Migrações são uma etapa controlada de manutenção, antes de promover o frontend. Use a URL direta em `DATABASE_URL_UNPOOLED`. Não rode `downgrade` de forma automática em produção.

```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
```

Para produção: `ENVIRONMENT=production`, `DEMO_MODE=false`, defina temporariamente `BOOTSTRAP_PASSWORD` forte e execute `python -m app.seed` explicitamente uma vez. Remova o segredo de bootstrap do ambiente de execução depois. Isso cria somente o gerente. Nenhum cardápio demonstrativo ou funcionários de teste são inseridos em produção.

Para apresentação use ambiente `preview`, `DEMO_MODE=true`, senhas definidas por configuração e banco próprio. Dados são fictícios e o ambiente deve ficar identificado como demonstração.

## 2. Projeto backend

- Mesmo repositório, Root Directory `backend`.
- Framework Preset FastAPI; Python 3.12.
- Dependências `requirements.txt` (versões diretas) e lock completo `requirements.lock.txt`. Para reprodução exata substitua a instalação por `pip install -r requirements.lock.txt` conforme suporte do projeto.
- `pyproject.toml`: `entrypoint = "app.main:app"`.
- `vercel.json`: função `app/main.py`, maxDuration 30 s.
- Segredos `DATABASE_URL`/`DATABASE_URL_UNPOOLED` somente backend; não usar variáveis `VITE_` para credenciais.
- `APP_ORIGIN` é a origem pública exata do frontend (ex.: `https://mesaflow-demo.vercel.app`), sem `/api`.
- `ENVIRONMENT=preview` ou `production`. Cookie Secure habilitado para ambos.

Preferir backend e Neon em regiões próximas quando disponíveis; validar custo/limites no plano real. Use um domínio de preview estável por ambiente para CSRF, ou configure `APP_ORIGIN` para a URL específica a cada preview. Não liberar todas as origens. A API não habilita CORS aberto: o cliente usa o proxy da mesma origem.

## 3. Projeto frontend

- Mesmo repositório, Root Directory `frontend`.
- Framework Preset Vite, Node.js 22 LTS, `npm ci`, build `npm run build`, output `dist`.
- Substitua `https://REPLACE-BACKEND.vercel.app` em `vercel.json` pelo domínio do backend do mesmo ambiente. Nenhum segredo nessa URL.
- `/api/:path*` encaminha antes do fallback SPA. Assets estáticos existentes são servidos pela plataforma. Conferir status de JS/CSS, deep link `/app/mesas` e `/api/docs` na implantação.
- Configure opcionalmente `VITE_APP_NAME`. HTTPS fornecido pela hospedagem.
- Backends protegidos por Deployment Protection devem permitir requests do proxy mediante configuração segura de proteção; não embutir token no frontend ou em JSON público.

## 4. Verificação antes da apresentação

1. `/api/health` confirma banco; `/api/docs` exibe OpenAPI.
2. Uma janela de cliente e outra de cozinha: enviar, preparar, pronto, entregar e pagar. Reload em rotas profundas não deve voltar ao login quando a sessão está válida.
3. Inspecionar cookie: HttpOnly, Secure, SameSite=Lax, Path=/; origem frontend e CSRF funcionando via proxy.
4. Tentar API com perfil incorreto, token CSRF inválido e UUID de outra sessão. Recusa é obrigatória.
5. Executar carga no banco de testes Neon, nunca no banco da apresentação/produção. Repetir os testes de estoque/idempotência.
6. Medir atualização entre dois dispositivos ativos com banco quente e depois após suspensão/cold start. Registrar amostras novas separadas do resultado local. A meta de 3 s não está certificada externamente.
7. Chrome/Edge/Android/iOS compatível: revisar manifest, ícones, instalação e standalone; primeiro carregar cardápio, depois offline. Limitações de suporte/instalação variam por navegador.
8. Confirmar cache: somente assets e `/api/menu`; sem `/api/orders`, sessões, comandas ou rotas administrativas.
9. Testar recebimento pendente/falha sem aumento de receita e reenvio da mesma chave sem duplicação.
10. Conferir português, responsividade, logs sem tokens e ausência de credenciais no bundle/repositório.
