# Análise de Projeto — Heurísticas

Use este arquivo na **Fase 1 (Análise)**. O objetivo é descobrir, sem executar nada, qual é a stack, o domínio, a arquitetura atual e o contrato de endpoints que precisa ser preservado.

## 1. Arquivos a ignorar

Nunca analise nem conte como código-fonte:
`node_modules/`, `.venv/`, `venv/`, `env/`, `__pycache__/`, `.git/`, `.claude/`, `dist/`, `build/`, `coverage/`, lockfiles (`package-lock.json`, `yarn.lock`, `poetry.lock`), bancos de dados (`*.db`, `*.sqlite`), logs e arquivos binários.

## 2. Detecção de linguagem

| Sinal (na raiz do projeto) | Linguagem |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, arquivos `*.py` | Python |
| `package.json` + arquivos `*.js` / `*.mjs` / `*.cjs` | JavaScript (Node.js) |
| `package.json` + `tsconfig.json` ou `*.ts` | TypeScript (Node.js) |
| `pom.xml`, `build.gradle` | Java |
| `go.mod` | Go |
| `composer.json` | PHP |
| `Gemfile` | Ruby |

Se houver mais de um sinal, a linguagem principal é a que tem mais linhas de código-fonte.

## 3. Detecção de framework e versão

Leia o arquivo de dependências e confirme pelos imports no código.

| Framework | Dependência | Import / uso no código |
|---|---|---|
| Flask | `flask` | `from flask import Flask`, `Flask(__name__)` |
| FastAPI | `fastapi` | `FastAPI()` |
| Django | `django` | `settings.py`, `urls.py`, `manage.py` |
| Express | `express` | `require('express')` / `import express`, `express()` |
| Fastify | `fastify` | `fastify()` |
| NestJS | `@nestjs/core` | decorators `@Controller()` |

A **versão** vem do arquivo de dependências (`flask==3.1.1`, `"express": "^4.18.2"`). Registre também as demais dependências relevantes (ORM, CORS, validação, etc.).

## 4. Detecção de banco de dados

| Sinal | Banco / acesso |
|---|---|
| `import sqlite3`, `sqlite3.connect(...)` | SQLite, SQL puro (Python) |
| `require('sqlite3')`, `new sqlite3.Database(...)` | SQLite, SQL puro (Node) |
| `flask_sqlalchemy`, `SQLAlchemy()`, `db.Model` | ORM SQLAlchemy |
| `SQLALCHEMY_DATABASE_URI = 'sqlite:///...'` / `postgresql://` / `mysql://` | Banco indicado pela URI |
| `mongoose`, `pymongo` | MongoDB |
| `pg`, `psycopg2` | PostgreSQL |
| `':memory:'` | Banco em memória (dados somem ao reiniciar) |

**Tabelas/entidades:** procure `CREATE TABLE <nome>`, `__tablename__ = '<nome>'`, `class X(db.Model)` ou schemas do ORM.

## 5. Domínio da aplicação

Deduza pelos nomes de tabelas, entidades e rotas — leia o código, não adivinhe pelo nome da pasta. Exemplos ilustrativos:
- `books`, `members`, `loans` → Biblioteca (empréstimo de livros)
- `accounts`, `transactions`, `transfers` → Banco digital
- `rooms`, `guests`, `reservations` → Reservas de hotel
- `posts`, `comments`, `authors` → Blog / CMS

Descreva em uma linha, citando as entidades principais encontradas no projeto.

## 6. Inventário de endpoints (contrato a preservar)

Liste **todos** os endpoints com método e path. Onde procurar:

| Stack | Padrões |
|---|---|
| Flask | `@app.route("/path", methods=[...])`, `app.add_url_rule("/path", ..., methods=[...])`, `@bp.route(...)` + `Blueprint(..., url_prefix=...)` + `app.register_blueprint(bp, url_prefix=...)` |
| Express | `app.get/post/put/patch/delete('/path', ...)`, `router.<método>(...)` + `app.use('/prefixo', router)` |

Regras:
- Sem `methods`, uma rota Flask é `GET`.
- Combine o prefixo do blueprint/router com o path da rota.
- Registre parâmetros de path (`<int:id>`, `:id`) e, se houver, o formato do body esperado.
- Anote como o app é iniciado (comando e porta) — ver seção 8.

## 7. Classificação da arquitetura atual

| Classificação | Sinais |
|---|---|
| **Monolito sem camadas** | Poucos arquivos fazendo tudo; SQL, regras e rotas misturados; God Class |
| **Parcialmente em camadas** | Já existem pastas como `models/`, `routes/`, `services/`, `utils/`, mas com responsabilidades vazando (regra de negócio em rotas, SQL em controllers, config hardcoded) |
| **MVC adequado** | Camadas separadas conforme `mvc-guidelines.md`, config externa, error handler central |

A classificação define a estratégia da Fase 3:
- Monolito → criar a estrutura MVC completa.
- Parcialmente em camadas → preservar o que já está adequado; mover/extrair apenas o necessário.

O nome dos arquivos não define camadas. Se cada arquivo concentra todos os domínios e mistura SQL, regras e formatação, classifique como monolito, mesmo que os arquivos se chamem models/controllers. "Parcialmente em camadas" exige separação real de responsabilidades (ex: pastas por camada, um arquivo por entidade), ainda que com vazamentos.

## 8. Como iniciar a aplicação (para a validação da Fase 3)

| Stack | Instalação | Execução | Porta padrão |
|---|---|---|---|
| Python/Flask | `pip install -r requirements.txt` (de preferência em `.venv`) | `python app.py` (ou o arquivo com `app.run`) | 5000 |
| Node/Express | `npm install` | `npm start` (script `start` do `package.json`) | a definida em `app.listen` / config |

Se existir script de seed (`seed.py`, `npm run seed`), registre-o: pode ser necessário para que os endpoints retornem dados.

## 9. Formato de saída da Fase 1

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <linguagem>
Framework:     <framework> <versão>
Dependencies:  <dependências relevantes>
Database:      <banco + forma de acesso (SQL puro / ORM)>
Domain:        <domínio — entidades principais>
Architecture:  <classificação — justificativa curta>
Source files:  <N> files analyzed (<lista>)
DB tables:     <tabelas>
Run command:   <comando> (porta <porta>)
Endpoints:     <N> endpoints
  GET    /path
  POST   /path
  ...
================================
```