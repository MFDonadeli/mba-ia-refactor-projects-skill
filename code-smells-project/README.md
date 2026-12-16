# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`, reorganizada em MVC.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000` (altere com `PORT`). O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração

Todas as variáveis estão em `.env.example` (exporte-as no ambiente). Principais:

| Variável | Padrão | Observação |
|---|---|---|
| `PORT` | `5000` | |
| `DATABASE_PATH` | `loja.db` | |
| `FLASK_DEBUG` | `false` | |
| `SECRET_KEY` | aleatória a cada boot | **Obrigatória** com `APP_ENV=producao`; sem ela os tokens deixam de valer ao reiniciar |
| `APP_ENV` | `desenvolvimento` | Em `producao` as contas de teste não são criadas |
| `TOKEN_MAX_AGE_SECONDS` | `3600` | Validade do token |

Contas de teste (desenvolvimento): `admin@loja.com / admin123` (admin), `joao@email.com / 123456`, `maria@email.com / senha123`.

## Autenticação

`POST /login` devolve `dados.token`. Envie-o em `Authorization: Bearer <token>`.

| Acesso | Endpoints |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>`, `POST /pedidos` (o `usuario_id` deve ser o do token) |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` |

Sem token → `401`; sem permissão → `403`. O endpoint `POST /admin/query` (execução de SQL arbitrário) foi removido.

## Estrutura

```
app.py                 entry point (python app.py)
src/app.py             create_app(): composition root
src/config/settings.py configuração via ambiente
src/database.py        conexão por requisição + schema
src/seed.py            dados iniciais
src/models/            acesso a dados (SQL parametrizado)
src/controllers/       regras de negócio e fluxo
src/views/             blueprints (rotas)
src/middlewares/       error handler e autenticação
src/validators/        validação de entrada
src/services/          tokens e notificações
```
