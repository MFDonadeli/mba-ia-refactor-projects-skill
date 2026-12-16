# task-manager-api

API de Task Manager em Python/Flask, organizada em camadas MVC (resultado da skill `refactor-arch`).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste SECRET_KEY, PORT etc.
python app.py
```

A aplicação sobe em `http://localhost:5000` (variável `PORT`). Na primeira execução o banco SQLite (`instance/tasks.db`) é criado e populado com as contas e tasks de teste. `python seed.py` apaga e recria esses dados.

Contas de teste: `joao@email.com` / `1234` (admin), `maria@email.com` / `abcd` (user), `pedro@email.com` / `pass` (manager).

## Estrutura

```
app.py                 # entry point (python app.py)
seed.py                # recria os dados de teste
src/
├── app.py             # create_app(): composition root
├── config/settings.py # configuração via variáveis de ambiente
├── database.py        # instância do ORM + criação das tabelas
├── seed.py            # dados iniciais
├── models/            # entidades e consultas (User, Task, Category)
├── controllers/       # regras de negócio e autorização
├── views/             # blueprints (rotas finas)
├── middlewares/       # autenticação e error handler central
├── validators/        # validação de entrada (create/update)
├── services/          # integrações externas (token, e-mail SMTP)
└── utils/             # funções puras
```

## Autenticação

`POST /login` devolve um `token` assinado (expira em `TOKEN_MAX_AGE_SECONDS`, padrão 1h). Envie-o no header `Authorization: Bearer <token>`.

| Acesso | Endpoints |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users` (cadastro com role `user`), `GET /categories` |
| Próprio usuário ou admin | `GET/PUT/DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>`, `GET/PUT/DELETE /tasks/<id>` (dono da task), `POST /tasks` (para si mesmo) |
| Admin | `GET /users`, `GET /tasks`, `GET /tasks/search`, `GET /tasks/stats`, `GET /reports/summary`, `POST/PUT/DELETE /categories`, alterar `role`/`active`, criar usuário com role diferente de `user`, atribuir tasks a outros usuários |

Sem token: `401`. Token válido sem permissão: `403`.
