# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória e já carrega seeds automaticamente no boot.

As variáveis de ambiente estão em `.env.example` (`PORT`, `DATABASE_PATH`, `PAYMENT_GATEWAY_KEY`, `ADMIN_TOKEN`, `NODE_ENV`, `LOG_LEVEL`).

## Estrutura

```
src/
├── server.js        # entry point (npm start)
├── app.js           # composition root: cria banco, models, controllers, rotas e middlewares
├── config/          # settings (variáveis de ambiente) e logger
├── database/        # conexão SQLite (Promises + transações), schema e seed
├── models/          # acesso a dados por entidade
├── controllers/     # regras de negócio (checkout, relatório, usuários)
├── routes/          # mapeamento método + path → controller
├── middlewares/     # autenticação de admin e error handler central
├── validators/      # validação de entrada
├── services/        # integração com gateway de pagamento (simulado)
└── utils/           # hash de senha, erros de domínio, asyncHandler
```

## Autenticação

Estes endpoints exigem o header `Authorization: Bearer <ADMIN_TOKEN>` e respondem `401` sem ele:

- `GET /api/admin/financial-report`
- `DELETE /api/users/:id`

Defina `ADMIN_TOKEN` no ambiente. Se ele não estiver definido (fora de produção), um token aleatório é gerado no boot e exibido uma vez no log. Em `NODE_ENV=production`, `ADMIN_TOKEN` é obrigatório.

Exemplos de requisições estão em `api.http`.
