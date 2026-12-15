# Catálogo de Anti-Patterns

Use este catálogo na **Fase 2 (Auditoria)**. Para cada arquivo-fonte do projeto, verifique TODOS os itens abaixo.

## Como usar

1. Procure os **sinais de detecção** de cada item. Eles valem para qualquer linguagem; os exemplos em Python e JavaScript são ilustrativos.
2. Cada ocorrência vira um finding com: severidade, arquivo, linha(s) exata(s), descrição, impacto e recomendação.
3. Ocorrências do mesmo anti-pattern em vários lugares podem ser agrupadas em um único finding, listando todas as linhas.
4. **Ajuste de severidade:** use a severidade padrão do item. Suba ou desça **no máximo um nível** apenas se o impacto concreto justificar (ex: uma validação ausente que derruba o processo inteiro pode subir de MEDIUM para HIGH). Sempre explique o motivo na descrição.

## Escala de severidade

| Nível | Critério |
|---|---|
| CRITICAL | Falha de segurança ou arquitetura que expõe dados sensíveis, permite acesso indevido ou viola completamente a separação de responsabilidades |
| HIGH | Violação forte de MVC/SOLID que dificulta muito manutenção e testes |
| MEDIUM | Problemas de padronização, duplicação, performance moderada ou validação |
| LOW | Legibilidade, nomenclatura, magic numbers, higiene de código |

## Índice

| ID | Anti-pattern | Severidade padrão | Correção no playbook |
|---|---|---|---|
| AP01 | SQL Injection / execução de SQL arbitrário | CRITICAL | P01 |
| AP02 | Segredos hardcoded ou expostos | CRITICAL | P02 |
| AP03 | Senha insegura (texto puro, hash fraco, exposta na resposta) | CRITICAL | P03 |
| AP04 | Endpoint sensível sem autenticação/autorização | CRITICAL | P04 |
| AP05 | God Class / God File | CRITICAL | P05 |
| AP06 | Regra de negócio na camada de rotas | HIGH | P06 |
| AP07 | Estado global mutável / acoplamento sem injeção de dependência | HIGH | P07 |
| AP08 | Query N+1 | MEDIUM | P08 |
| AP09 | API deprecated | MEDIUM | P09 |
| AP10 | Validação ausente, duplicada ou inconsistente | MEDIUM | P10 |
| AP11 | Tratamento de erro genérico, disperso ou ignorado | MEDIUM | P11 |
| AP12 | Legibilidade: magic numbers e nomes ruins | LOW | P12 |
| AP13 | Higiene: código morto e print/console.log no lugar de logging | LOW | P13 |

---

## AP01 — SQL Injection / execução de SQL arbitrário
**Severidade:** CRITICAL
**Sinais de detecção:**
- SQL montado por concatenação ou interpolação com variáveis: `+ str(x)`, `f"...{x}"`, `"%s" % x`, `` `...${x}` ``
- `execute(query)` / `db.run(sql)` / `db.all(sql)` em que a string não usa placeholders (`?`, `%s`, `:nome`)
- Endpoint que recebe SQL do cliente (body ou query string) e o executa
**Exemplo:**
- Python: `cursor.execute("SELECT * FROM members WHERE email = '" + email + "'")`
- JS: `` db.all(`SELECT * FROM users WHERE id = ${req.params.id}`) ``
**Por que importa:** permite ler, alterar ou apagar qualquer dado e burlar o login.
**Correção:** P01 — Queries parametrizadas.

## AP02 — Segredos hardcoded ou expostos
**Severidade:** CRITICAL
**Sinais de detecção:**
- Variáveis com nome `SECRET`, `KEY`, `PASS`, `PASSWORD`, `TOKEN`, `API_KEY` recebendo string literal
- Strings com formato de chave: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`
- `DEBUG = True` / `debug=True` fixo no código
- `print`/`console.log`/`logger` que escreve senha, token, chave ou número de cartão
**Exemplo:**
- Python: `app.config["SECRET_KEY"] = "change-me-123"`
- JS: `` console.log(`Charging card ${cardNumber} with key ${config.apiKey}`) ``
**Por que importa:** o segredo vaza junto com o repositório ou os logs; o modo debug pode permitir execução remota de código.
**Correção:** P02 — Configuração via variáveis de ambiente (e remover dados sensíveis dos logs).

## AP03 — Senha insegura
**Severidade:** CRITICAL
**Sinais de detecção:**
- Senha gravada ou comparada sem hash (`senha = '" + senha + "'`, `pass` salvo direto)
- Hash fraco ou caseiro: `md5`, `sha1` sem salt, `base64`, funções próprias de "criptografia"
- Senha padrão fixa no código (`"123456"`, `"admin123"`)
- Campo de senha (ou hash) incluído em `to_dict()`, serializer ou resposta JSON
**Exemplo:**
- Python: `self.password = hashlib.md5(pwd.encode()).hexdigest()`
- JS: `hash += Buffer.from(pwd).toString('base64')`
**Por que importa:** senhas vazadas ou quebráveis comprometem as contas dos usuários.
**Correção:** P03 — Hash seguro + resposta sem campos sensíveis.

## AP04 — Endpoint sensível sem autenticação/autorização
**Severidade:** CRITICAL
**Sinais de detecção:**
- Rotas `admin`, `reset`, `delete`, `query`, alteração de `role`/senha sem decorator, middleware ou checagem de usuário
- Endpoint que altera dados de um recurso pelo ID sem verificar se o requisitante é o dono ou admin
- Token falso ou previsível (`'fake-token-' + id`) ou login que não emite credencial verificável
**Exemplo:**
- Python: `@app.route("/admin/purge", methods=["POST"])` sem nenhuma verificação
- JS: `app.delete('/api/users/:id', (req, res) => { ... })` sem middleware de auth
**Por que importa:** qualquer pessoa pode apagar dados ou assumir contas.
**Correção:** P04 — Middleware/decorator de autenticação e autorização.

## AP05 — God Class / God File
**Severidade:** CRITICAL
**Sinais de detecção:**
- Um arquivo ou classe que faz **três ou mais** destes: acessa o banco, define rotas, contém regra de negócio, valida entrada, formata resposta
- Arquivo com mais de ~300 linhas cobrindo vários domínios (ex: livros, membros e empréstimos no mesmo arquivo)
- Classe "Manager"/"Helper"/"Utils" que concentra rotas e persistência
**Exemplo:**
- Python: um único `models.py` com SQL, cálculo de multa e formatação para várias entidades
- JS: `class LibraryManager { initDb() {...} setupRoutes(app) {...} }`
**Por que importa:** impossível testar em isolamento; qualquer mudança afeta tudo.
**Correção:** P05 — Dividir em Model / Controller / Routes por domínio.

## AP06 — Regra de negócio na camada de rotas
**Severidade:** HIGH
**Sinais de detecção:**
- Handler de rota (`@app.route`, `@bp.route`, `app.get/post`) com cálculos, loops sobre dados, regras condicionais de domínio ou várias queries
- Handler com mais de ~30 linhas
- Mesma regra de negócio reimplementada em várias rotas
**Exemplo:**
- Python: rota que calcula atraso, conta status e monta estatísticas inline
- JS: rota de empréstimo que cria o membro, cobra taxa e registra o empréstimo dentro do handler
**Por que importa:** a regra não é reutilizável nem testável sem subir o servidor HTTP.
**Correção:** P06 — Extrair regra de negócio para controller.

## AP07 — Estado global mutável / acoplamento sem injeção de dependência
**Severidade:** HIGH
**Sinais de detecção:**
- Variável de módulo alterada em tempo de execução: `global x`, `let cache = {}` exportado e modificado
- Conexão de banco global criada no import do módulo
- Classes que instanciam suas dependências internamente (`this.db = new Database()`) em vez de recebê-las
**Exemplo:**
- Python: `db_connection = None` + `global db_connection`
- JS: `let cache = {}; module.exports = { cache }` (modificado por vários módulos)
**Por que importa:** gera efeitos colaterais entre requisições e impede trocar dependências em testes.
**Correção:** P07 — Injeção de dependência / composition root.

## AP08 — Query N+1
**Severidade:** MEDIUM
**Sinais de detecção:**
- Chamada ao banco dentro de `for`/`forEach`/`map` que percorre o resultado de outra query
- Acesso a relacionamento ORM dentro de loop (`m.loans`, `Model.query.filter_by(x_id=item.id)`)
- Callbacks de banco aninhados dentro de `forEach`
- Várias queries `COUNT` separadas que poderiam ser uma só com `GROUP BY`
**Exemplo:**
- Python: `for m in members: Loan.query.filter_by(member_id=m.id).all()`
- JS: `books.forEach(b => db.all("SELECT ... WHERE book_id = ?", [b.id], ...))`
**Por que importa:** o número de queries cresce com os dados (1 + N) e o endpoint fica lento.
**Correção:** P08 — JOIN / eager loading / agregação.

## AP09 — API deprecated
**Severidade:** MEDIUM
**Sinais de detecção:** uso de qualquer API da tabela abaixo (ou outra marcada como obsoleta na documentação da versão usada no projeto).

| Stack | Obsoleto | Moderno |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| Python ≥ 3.12 | `datetime.utcfromtimestamp()` | `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy 2.x / Flask-SQLAlchemy 3.x | `Model.query.get(id)` | `db.session.get(Model, id)` |
| Flask ≥ 2.3 | `@app.before_first_request` | executar no setup do app / `with app.app_context()` |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` |
| Node.js | `url.parse()` | `new URL()` |
| Node.js | `fs.exists()` | `fs.existsSync()` / `fs.promises.access()` |
| Express ≥ 4.16 | `body-parser` separado | `express.json()` / `express.urlencoded()` |
| Express 4 → 5 | `req.param()` | `req.params` / `req.query` / `req.body` |

**Por que importa:** gera warnings hoje e quebra em versões futuras.
**Correção:** P09 — Substituir pela API moderna.

## AP10 — Validação ausente, duplicada ou inconsistente
**Severidade:** MEDIUM
**Sinais de detecção:**
- Campo do body usado sem checar presença ou tipo (ex: método de string chamado em valor que pode ser número)
- As mesmas checagens copiadas entre criar e atualizar, com diferenças entre elas
- `request.get_json()` / `req.body` acessado sem verificar se é válido
**Exemplo:**
- Python: criar valida `genre`, atualizar não
- JS: `if (!cc) ...; cc.startsWith("4")` — quebra se `cc` não for string
**Por que importa:** dados inválidos entram no banco ou a aplicação quebra com erro 500.
**Correção:** P10 — Camada de validação centralizada.

## AP11 — Tratamento de erro genérico, disperso ou ignorado
**Severidade:** MEDIUM
**Sinais de detecção:**
- `except:` sem tipo ou `except Exception` em todas as funções
- `try/except` repetido em cada handler com o mesmo `return jsonify({"erro": str(e)}), 500`
- Callback que recebe `err` e não o verifica
- Mensagem de erro interna (`str(e)`) devolvida ao cliente
**Exemplo:**
- Python: `except: db.session.rollback(); return jsonify({...}), 500`
- JS: `db.run(sql, [id], (err) => { res.send("ok") })`
**Por que importa:** esconde falhas, vaza detalhes internos e espalha código repetido.
**Correção:** P11 — Error handler centralizado.

## AP12 — Legibilidade: magic numbers e nomes ruins
**Severidade:** LOW
**Sinais de detecção:**
- Números ou strings literais com significado de negócio em condicionais (`> 10000`, `* 0.1`, `'admin'`, `'done'`)
- Variáveis de 1-2 letras fora de índices de loop (`u`, `e`, `p`, `cc`)
- Sufixos numéricos sem significado (`p1`..`p5`, `cursor2`)
- Nome de built-in usado como variável (`id`, `type`, `list`, `input`)
**Exemplo:**
- Python: `if days_late > 30: fine = days_late * 2.5`
- JS: `let u = req.body.usr; let e = req.body.eml;`
**Por que importa:** dificulta leitura e manutenção; a regra fica escondida no código.
**Correção:** P12 — Constantes nomeadas e renomeação.

## AP13 — Higiene: código morto e print no lugar de logging
**Severidade:** LOW
**Sinais de detecção:**
- Imports nunca usados no arquivo
- Funções, variáveis ou exports não referenciados
- `print(...)` / `console.log(...)` para registrar eventos da aplicação
**Exemplo:**
- Python: `import os, sys, json` sem uso
- JS: `const { unusedHelper } = require('./utils')` nunca usado
**Por que importa:** ruído na leitura; logs sem nível nem destino configurável.
**Correção:** P13 — Logger configurado e remoção de código morto.