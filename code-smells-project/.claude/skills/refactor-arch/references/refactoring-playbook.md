# Playbook de Refatoração

Use este arquivo na **Fase 3 (Refatoração)**. Cada padrão `Pxx` corrige o anti-pattern `APxx` de mesmo número do catálogo (`anti-patterns.md`).

As instruções são independentes de linguagem, framework e domínio. Utilize os recursos equivalentes da stack existente e preserve os nomes, entidades, regras de negócio e contratos do projeto. Aplique os padrões pertinentes aos problemas identificados.

Cada padrão traz exemplos **antes/depois** em Python/Flask e Node.js/Express usando um domínio fictício de biblioteca (livros, membros, empréstimos). Eles ilustram a transformação; aplique-a com os nomes, mensagens e formato de resposta do projeto que está sendo refatorado.

## Ordem de aplicação

1. **Estrutura:** P07 → P02 → P05 → P06.
2. **Segurança:** P01 → P03 → P04.
3. **Robustez:** P11 → P10 → P08 → P09.
4. **Acabamento:** P12 → P13.
5. **Validação:** boot + chamada de todos os endpoints do inventário (ver `SKILL.md`).

Regras gerais:

- Preserve paths, métodos, status codes e formato das respostas (ver `mvc-guidelines.md`, seção 4), exceto pelas mudanças necessárias à correção de segurança, que devem ser documentadas.
- Não adicione dependências novas se a biblioteca padrão, o framework ou as dependências existentes resolverem o problema de forma segura.
- Depois de cada etapa grande, verifique se a aplicação ainda inicia.

---

## P01 — Queries parametrizadas

**Corrige:** AP01 (SQL Injection).

**O que fazer:**

- Substitua a concatenação e interpolação de valores em comandos SQL por parâmetros vinculados, utilizando o driver ou ORM existente.
- Em filtros dinâmicos, monte as condições separadamente dos valores e mantenha todos os dados externos parametrizados. Valide identificadores SQL dinâmicos por uma lista de valores permitidos.
- Nas consultas de autenticação, localize a conta e verifique a senha separadamente conforme P03.
- Remova endpoints que executam SQL arbitrário recebido do cliente. Se houver necessidade administrativa legítima, substitua-os por operações predefinidas, restritas e autorizadas. Documente a decisão no resumo da Fase 3.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python / sqlite3):**
```python
cursor.execute("SELECT * FROM members WHERE email = '" + email + "' AND password = '" + password + "'")
```
**Depois:**
```python
cursor.execute("SELECT * FROM members WHERE email = ?", (email,))
# a senha é verificada depois, comparando com o hash (ver P03)
```

**Filtro dinâmico — Antes:**
```python
query = "SELECT * FROM books WHERE 1=1"
if term:
    query += " AND title LIKE '%" + term + "%'"
cursor.execute(query)
```
**Depois:**
```python
query = "SELECT * FROM books WHERE 1=1"
params = []
if term:
    query += " AND title LIKE ?"
    params.append(f"%{term}%")
cursor.execute(query, params)
```

**Antes (Node / sqlite3):**
```js
db.all(`SELECT * FROM books WHERE id = ${req.params.id}`, cb);
```
**Depois:**
```js
db.all("SELECT * FROM books WHERE id = ?", [req.params.id], cb);
```

**Endpoint que executa SQL recebido do cliente:** não existe versão segura. Remova a rota, ou, se ela precisar existir, proteja com P04 (admin) e só a registre quando a config de debug estiver ativa. Documente a decisão no resumo da Fase 3.

**Critério de conclusão:** nenhuma entrada externa é incorporada diretamente à estrutura de comandos SQL.

---

## P02 — Configuração via variáveis de ambiente

**Corrige:** AP02 (segredos hardcoded ou expostos).

**O que fazer:**

- Centralize a leitura de configurações em um módulo próprio e carregue-o no composition root.
- Externalize credenciais, chaves, tokens, parâmetros de banco, porta e modo de debug.
- Valide a presença e o tipo das configurações necessárias. Mantenha o debug desativado por padrão.
- Preserve os valores padrão não sensíveis necessários ao funcionamento original, incluindo porta e caminho do banco. Nunca utilize credenciais padrão em produção.
- Remova ou mascare dados sensíveis dos logs.
- Crie um `.env.example` com os nomes das variáveis, sem valores secretos reais. Não versione arquivos com segredos.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python):**
```python
app.config["SECRET_KEY"] = "change-me-123"
app.run(debug=True)
```
**Depois — `src/config/settings.py`:**
```python
import os

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "<mesmo arquivo de banco usado antes>")
    PORT = int(os.environ.get("PORT", "<mesma porta usada antes>"))
```
```python
# composition root
app.config.from_object(Settings)
```

**Antes (Node):**
```js
const config = { dbPass: "prod-password", apiKey: "sk_live_abc123", port: 3000 };
```
**Depois — `src/config/settings.js`:**
```js
module.exports = {
  port: Number(process.env.PORT || 3000), // mesma porta usada antes
  dbPass: process.env.DB_PASS || "",
  apiKey: process.env.API_KEY || "",
};
```

**Dados sensíveis em log — Antes:**
```js
console.log(`Charging card ${cardNumber} with key ${config.apiKey}`);
```
**Depois:**
```js
logger.info(`Charging card ending in ${String(cardNumber).slice(-4)}`);
```

Crie também um `.env.example` listando as variáveis, **sem valores reais**. Valores padrão no código servem apenas para desenvolvimento local e nunca são credenciais de produção. Os padrões devem reproduzir o comportamento original (mesma porta, mesmo arquivo de banco) para que a aplicação continue iniciando igual.

**Critério de conclusão:** a aplicação inicia com configuração válida e não depende de segredos fixos no código.

---

## P03 — Hash de senha seguro + resposta sem campos sensíveis

**Corrige:** AP03 (senha insegura).

**O que fazer:**

- Substitua armazenamento em texto puro, codificação reversível e hashes inadequados por mecanismos de hashing de senha reconhecidos, com salt e custo computacional apropriado.
- Centralize a geração e a verificação dos hashes utilizando recursos seguros da stack existente.
- Exclua senhas, hashes e outros campos secretos das respostas e dos logs.
- Remova senhas padrão fixas. Valide os campos obrigatórios conforme P10.
- Atualize os dados iniciais de teste para armazenar hashes das mesmas senhas de teste, preservando a possibilidade de autenticação.
- Quando existirem contas persistidas com formato antigo, defina uma estratégia segura de migração ou redefinição de senha.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python):**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
**Depois (Werkzeug já vem com o Flask):**
```python
from werkzeug.security import generate_password_hash, check_password_hash

def set_password(self, pwd):
    self.password = generate_password_hash(pwd)

def check_password(self, pwd):
    return check_password_hash(self.password, pwd)
```

**Antes (Node):**
```js
function weakHash(pwd) { return Buffer.from(pwd).toString("base64"); }
```
**Depois (módulo `crypto` nativo):**
```js
const crypto = require("crypto");

function hashPassword(password) {
  const salt = crypto.randomBytes(16).toString("hex");
  const hash = crypto.scryptSync(password, salt, 64).toString("hex");
  return `${salt}:${hash}`;
}

function verifyPassword(password, stored) {
  const [salt, hash] = stored.split(":");
  const candidate = crypto.scryptSync(password, salt, 64).toString("hex");
  return crypto.timingSafeEqual(Buffer.from(hash, "hex"), Buffer.from(candidate, "hex"));
}
```

**Senha na resposta — Antes:**
```python
def to_dict(self):
    return {"id": self.id, "email": self.email, "password": self.password}
```
**Depois:**
```python
def to_dict(self):
    return {"id": self.id, "email": self.email}
```

Remova senhas padrão fixas (ex: `password || "123456"`): se a senha é obrigatória, valide-a com P10.
Se o projeto gera dados iniciais (seed) com senhas em texto puro, atualize o seed para gravar o hash das **mesmas** senhas de teste, para que o login continue funcionando.

**Critério de conclusão:** criação de contas e autenticação funcionam sem armazenar ou expor senhas em formato inseguro.

---

## P04 — Autenticação e autorização por decorator/middleware

**Corrige:** AP04 (endpoint sensível sem proteção).

**O que fazer:**

- Identifique os endpoints sensíveis e centralize as verificações de autenticação em middleware, decorator ou mecanismo equivalente.
- Utilize mecanismos de autenticação consolidados da stack. Valide a autenticidade, validade e expiração das credenciais antes de disponibilizar a identidade ao restante da aplicação.
- Verifique permissões, papéis e propriedade dos recursos nas operações que exigem autorização. Restrinja alterações de privilégios a usuários autorizados.
- Substitua tokens falsos ou previsíveis por credenciais seguras, mantendo o nome do campo da resposta de login.
- Retorne 401 para autenticação ausente ou inválida e 403 para permissões insuficientes.
- Se não houver login e for necessário proteger operações administrativas, utilize uma credencial administrativa segura fornecida pela configuração, documentando a decisão.
- Registre no resumo da Fase 3 os endpoints que passaram a exigir autenticação e valide-os com credenciais apropriadas, além dos casos de acesso negado.
- Decida quais endpoints proteger pela tabela da regra 6 de `mvc-guidelines.md`, seção 4.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python):**
```python
@member_bp.route("/members/<int:member_id>", methods=["PUT"])
def update_member(member_id):
    ...  # qualquer pessoa altera qualquer conta, inclusive o papel
```
**Depois — `src/middlewares/auth.py` (itsdangerous já vem com o Flask):**
```python
from functools import wraps
from flask import current_app, g, request
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from src.middlewares.error_handler import UnauthorizedError, ForbiddenError

def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])

def generate_token(user):
    return _serializer().dumps({"id": user.id, "role": user.role})

def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            raise UnauthorizedError("Token ausente")
        try:
            g.current_user = _serializer().loads(header[7:], max_age=3600)
        except (BadSignature, SignatureExpired):
            raise UnauthorizedError("Token inválido")
        return view(*args, **kwargs)
    return wrapper

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapper(*args, **kwargs):
        if g.current_user["role"] != "admin":
            raise ForbiddenError("Acesso restrito a administradores")
        return view(*args, **kwargs)
    return wrapper
```
```python
@member_bp.route("/members/<int:member_id>", methods=["PUT"])
@login_required
def update_member(member_id):
    return member_controller.update(member_id, request.get_json(), g.current_user)
```
No controller: só o próprio usuário ou um admin altera a conta, e só admin altera o papel (`role`). O endpoint de login passa a devolver um token gerado por `generate_token` no lugar de qualquer token falso ou previsível, mantendo o mesmo nome de campo na resposta.

**Depois (Node) — `src/middlewares/auth.js`:**
```js
const crypto = require("crypto");
const { secretKey } = require("../config/settings");

function sign(payload) {
  const data = Buffer.from(JSON.stringify(payload)).toString("base64url");
  const sig = crypto.createHmac("sha256", secretKey).update(data).digest("base64url");
  return `${data}.${sig}`;
}

function requireAdmin(req, res, next) {
  const [data, sig] = (req.headers.authorization || "").replace("Bearer ", "").split(".");
  const expected = data && crypto.createHmac("sha256", secretKey).update(data).digest("base64url");
  if (!data || sig !== expected) return res.status(401).json({ error: "Token inválido" });
  const user = JSON.parse(Buffer.from(data, "base64url").toString());
  if (user.role !== "admin") return res.status(403).json({ error: "Acesso negado" });
  req.user = user;
  next();
}

module.exports = { sign, requireAdmin };
```
```js
router.delete("/api/members/:id", requireAdmin, memberController.remove);
```

**Impacto no contrato:** um endpoint que passa a exigir autenticação responde `401` sem token. Na validação, chame-o **com** um token válido e registre no resumo da Fase 3 quais endpoints passaram a ser protegidos. Se o projeto não tiver nenhuma forma de obter um token (não há login), proteja com um token de admin lido da config (`ADMIN_TOKEN`) e documente.

**Critério de conclusão:** operações protegidas somente são executadas por identidades devidamente autenticadas e autorizadas.

---

## P05 — Dividir God Class / God File em camadas

**Corrige:** AP05.

**O que fazer:**

- Identifique responsabilidades misturadas em arquivos ou classes excessivamente abrangentes.
- Separe models responsáveis pelo acesso a dados, controllers responsáveis pelo fluxo e pelas regras de negócio, e routes responsáveis pelo roteamento.
- Organize os módulos por entidade ou recurso, respeitando as convenções do projeto.
- Mova inicialização do banco, criação de tabelas e dados iniciais para um módulo próprio, acionado pelo composition root.
- Atualize todas as referências e remova o arquivo antigo após confirmar que não é mais utilizado.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Node) — uma classe que faz tudo:**
```js
class LibraryManager {
  constructor() { this.db = new sqlite3.Database(":memory:"); }
  initDb() { /* CREATE TABLE ... + dados iniciais */ }
  setupRoutes(app) {
    app.post("/api/loans", (req, res) => { /* 50 linhas: SQL + regra + resposta */ });
    app.get("/api/reports/overdue", (req, res) => { /* ... */ });
  }
}
```
**Depois — uma responsabilidade por arquivo:**
```js
// src/models/book.model.js — só acesso a dados
class BookModel {
  constructor(db) { this.db = db; }
  findAvailableById(id) {
    return new Promise((resolve, reject) =>
      this.db.get("SELECT * FROM books WHERE id = ? AND available = 1", [id],
        (err, row) => (err ? reject(err) : resolve(row))));
  }
}
module.exports = BookModel;
```
```js
// src/controllers/loan.controller.js — fluxo e regras
class LoanController {
  constructor({ bookModel, memberModel, loanModel }) {
    Object.assign(this, { bookModel, memberModel, loanModel });
  }
  create = async (req, res, next) => {
    try {
      const book = await this.bookModel.findAvailableById(req.body.bookId);
      if (!book) return res.status(404).send("Livro não encontrado");
      // ... demais passos chamando models
    } catch (err) { next(err); }
  };
}
module.exports = LoanController;
```
```js
// src/routes/loan.routes.js — só roteamento
const { Router } = require("express");
module.exports = (loanController) => {
  const router = Router();
  router.post("/api/loans", loanController.create);
  return router;
};
```

**Antes (Python):** um único `models.py` com SQL, regras de negócio e formatação de resposta para várias entidades.
**Depois:** `src/models/<entidade>_model.py` (um por entidade, só acesso a dados) e `src/controllers/<recurso>_controller.py` (regras). Ex: um cálculo de multa por atraso sai do model e vai para o controller do recurso correspondente.

A criação das tabelas e os dados iniciais vão para um módulo próprio (ex: `src/database.py` / `src/database.js`), chamado pelo composition root. Depois de migrar tudo, **apague o arquivo antigo**.

**Critério de conclusão:** cada módulo possui responsabilidade definida e a aplicação mantém os fluxos existentes.

---

## P06 — Extrair regra de negócio da rota para o controller

**Corrige:** AP06.

**O que fazer:**

- Mantenha as rotas restritas ao recebimento da requisição, encaminhamento ao controller e integração com a resposta HTTP.
- Transfira cálculos, decisões, regras e coordenação de operações para os controllers correspondentes.
- Delegue acesso a dados aos models ou à camada de persistência.
- Centralize regras repetidas em um único método na camada apropriada.
- Preserve resultados, mensagens e estrutura das respostas.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Flask):**
```python
@report_bp.route("/reports/member/<int:member_id>")
def member_report(member_id):
    member = Member.query.get(member_id)
    if not member:
        return jsonify({"error": "Membro não encontrado"}), 404
    loans = Loan.query.filter_by(member_id=member_id).all()
    returned = 0
    for l in loans:
        if l.status == "returned":
            returned = returned + 1
    # ... mais 30 linhas de contagem
    return jsonify(report), 200
```
**Depois — rota fina:**
```python
@report_bp.route("/reports/member/<int:member_id>")
def member_report(member_id):
    return jsonify(report_controller.member_report(member_id)), 200
```
**Controller:**
```python
def member_report(member_id):
    member = db.session.get(Member, member_id)
    if not member:
        raise NotFoundError("Membro não encontrado")
    loans = Loan.query.filter_by(member_id=member_id).all()
    stats = {
        "total_loans": len(loans),
        "returned": sum(1 for l in loans if l.status == LoanStatus.RETURNED),
        "overdue": sum(1 for l in loans if l.is_overdue()),
        # ...
    }
    return {"member": {"id": member.id, "name": member.name}, "statistics": stats}
```
Regras repetidas em várias rotas (ex: "está atrasado?") passam a usar **um único** método no model ou no controller.

**Critério de conclusão:** as rotas não concentram regras de negócio nem consultas diretas ao banco.

---

## P07 — Injeção de dependência e composition root

**Corrige:** AP07 (estado global mutável / acoplamento).

**O que fazer:**

- Crie um composition root responsável por carregar configurações, inicializar dependências, registrar rotas, middlewares e tratamento de erros.
- Substitua estado global mutável compartilhado por dependências com ciclo de vida explícito.
- Injete conexões, models, caches e demais serviços nos componentes que os utilizam.
- Gerencie abertura, reutilização e encerramento das conexões conforme os mecanismos da stack. Se houver ORM, integre-o ao ciclo de vida da aplicação.
- Mantenha o entry point enxuto e preserve o comando original de inicialização.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python):**
```python
db_connection = None

def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("library.db", check_same_thread=False)
    return db_connection
```
**Depois — conexão por requisição, criada a partir da config:**
```python
# src/database.py
import sqlite3
from flask import current_app, g

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```
```python
# src/app.py — composition root
def create_app():
    app = Flask(__name__)
    app.config.from_object(Settings)
    database.init_app(app)
    register_error_handlers(app)
    app.register_blueprint(book_routes.bp)
    app.register_blueprint(member_routes.bp)
    return app
```
```python
# app.py (raiz) — entry point fino, mesmo comando de execução de antes
from src.app import create_app
from src.config.settings import Settings

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Settings.PORT, debug=Settings.DEBUG)
```
Se o projeto usa um ORM (ex: Flask-SQLAlchemy), mantenha a instância do ORM em `src/database.py` e chame `db.init_app(app)` dentro de `create_app()`.

**Antes (Node):**
```js
let cache = {};
module.exports = { cache }; // modificado por vários módulos
```
**Depois — dependências criadas no composition root e injetadas:**
```js
// src/app.js
const db = createDatabase(settings);
const cache = new Map();
const bookModel = new BookModel(db);
const loanController = new LoanController({ bookModel, cache /* ... */ });

const app = express();
app.use(express.json());
app.use(loanRoutes(loanController));
app.use(errorHandler);
app.listen(settings.port, () => logger.info(`Servidor na porta ${settings.port}`));
```

**Critério de conclusão:** a montagem da aplicação está centralizada e as dependências têm responsabilidades e ciclos de vida definidos.

---

## P08 — Eliminar N+1 com JOIN, eager loading ou agregação

**Corrige:** AP08.

**O que fazer:**

- Identifique consultas repetidas dentro de loops e carregamentos de relacionamentos que crescem com a quantidade de registros.
- Substitua-os por JOINs, eager loading, consultas em lote ou agregações, conforme a stack e o caso.
- Consolide contagens e agrupamentos repetidos em consultas agregadas quando adequado.
- Reconstrua os resultados mantendo as mesmas chaves, aninhamentos, ordenação e tratamento de relacionamentos ausentes do contrato original.
- Verifique que a redução de consultas não altera os resultados.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python / sqlite3) — 1 + N + N×M queries:**
```python
for loan in loans:
    c2.execute("SELECT * FROM loan_items WHERE loan_id = " + str(loan["id"]))
    for item in c2.fetchall():
        c3.execute("SELECT title FROM books WHERE id = " + str(item["book_id"]))
```
**Depois — uma query com JOIN, agrupada em Python:**
```python
cursor.execute("""
    SELECT l.id AS loan_id, l.member_id, l.status,
           i.book_id, COALESCE(b.title, 'Desconhecido') AS book_title
    FROM loans l
    LEFT JOIN loan_items i ON i.loan_id = l.id
    LEFT JOIN books b ON b.id = i.book_id
    ORDER BY l.id
""")
loans = {}
for r in cursor.fetchall():
    loan = loans.setdefault(r["loan_id"], {
        "id": r["loan_id"], "member_id": r["member_id"], "status": r["status"], "items": [],
    })
    if r["book_id"] is not None:
        loan["items"].append({"book_id": r["book_id"], "book_title": r["book_title"]})
return list(loans.values())
```

**Antes (SQLAlchemy):**
```python
for m in Member.query.all():
    member_loans = Loan.query.filter_by(member_id=m.id).all()
```
**Depois — agregação em uma query:**
```python
from sqlalchemy import func, case

rows = (
    db.session.query(
        Member.id, Member.name,
        func.count(Loan.id).label("total"),
        func.sum(case((Loan.status == "returned", 1), else_=0)).label("returned"),
    )
    .outerjoin(Loan, Loan.member_id == Member.id)
    .group_by(Member.id)
    .all()
)
```
Várias contagens separadas (`filter_by(status=...).count()` para cada status) viram um único `GROUP BY status`.

**Antes (Node):** `forEach` de livros → `db.all` de empréstimos → `db.get` de membro para cada empréstimo.
**Depois:**
```js
db.all(`
  SELECT b.title, m.name AS member, l.status
  FROM books b
  LEFT JOIN loans l ON l.book_id = b.id
  LEFT JOIN members m ON m.id = l.member_id
`, [], (err, rows) => {
  if (err) return next(err);
  // agrupar por livro em memória, mantendo o mesmo formato de resposta de antes
});
```

Ao reescrever, **mantenha exatamente o formato da resposta original** (mesmas chaves e aninhamento).

**Critério de conclusão:** a quantidade de consultas não cresce desnecessariamente com cada registro retornado.

---

## P09 — Substituir APIs deprecated

**Corrige:** AP09.

**O que fazer:**

- Consulte o catálogo `anti-patterns.md` (AP09) e identifique APIs obsoletas utilizadas no projeto.
- Substitua-as por alternativas suportadas pela versão instalada da linguagem, framework ou biblioteca.
- Verifique mudanças de comportamento, tipos, valores de retorno e exceções.
- Preserve a compatibilidade de datas e horários com os dados persistidos, evitando misturar valores com e sem timezone nas comparações.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes:**
```python
from datetime import datetime
created_at = db.Column(db.DateTime, default=datetime.utcnow)
if self.due_date < datetime.utcnow(): ...
member = Member.query.get(member_id)
```
**Depois:**
```python
from datetime import datetime, timezone

def utcnow():
    # mantém datetime "naive" em UTC para continuar comparável com os valores já gravados
    return datetime.now(timezone.utc).replace(tzinfo=None)

created_at = db.Column(db.DateTime, default=utcnow)
if self.due_date < utcnow(): ...
member = db.session.get(Member, member_id)
```

**Node:**
```js
// Antes
const buf = new Buffer(data);
const { pathname } = url.parse(req.url);
// Depois
const buf = Buffer.from(data);
const { pathname } = new URL(req.url, `http://${req.headers.host}`);
```
Consulte a tabela completa em `anti-patterns.md` (AP09). Cuidado com mudanças de comportamento: ao trocar por datetimes com timezone, compare sempre valores do mesmo tipo (naive com naive, aware com aware).

**Critério de conclusão:** as APIs obsoletas identificadas foram substituídas sem regressões de comportamento.

---

## P10 — Camada de validação centralizada

**Corrige:** AP10.

**O que fazer:**

- Centralize as regras de validação em módulos próprios, organizados por recurso ou operação.
- Valide a estrutura da entrada, campos obrigatórios, tipos, limites e valores permitidos antes de utilizá-los.
- Reutilize regras comuns entre criação e atualização, respeitando as diferenças legítimas entre operações completas e parciais.
- Corrija inconsistências entre caminhos que deveriam aplicar as mesmas regras.
- Realize conversões de tipo somente após validar os valores recebidos.
- Preserve as mensagens, o formato e o status 400 das respostas de validação existentes, acrescentando as verificações necessárias.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python) — criar e atualizar com checagens copiadas e diferentes:**
```python
def create_book():
    if "title" not in data: ...
    if data["copies"] < 0: ...
    if data.get("genre") not in VALID_GENRES: ...

def update_book(book_id):
    if "title" not in data: ...
    if data["copies"] < 0: ...
    # genre não é validado
```
**Depois — `src/validators/book_validator.py`:**
```python
VALID_GENRES = {"fiction", "science", "history"}

def validate_book(data):
    if not isinstance(data, dict):
        raise ValidationError("Dados inválidos")
    for field in ("title", "copies"):
        if field not in data:
            raise ValidationError(f"{field} é obrigatório")
    if not isinstance(data["copies"], int) or data["copies"] < 0:
        raise ValidationError("copies não pode ser negativo")
    if data.get("genre") is not None and data["genre"] not in VALID_GENRES:
        raise ValidationError("genre inválido")
```
Criar e atualizar chamam a mesma função. **Mantenha as mesmas mensagens e status (400)** que o projeto já devolvia; apenas acrescente as regras que faltavam em um dos caminhos.

**Antes (Node) — campo usado sem checar o tipo:**
```js
if (!memberId || !code) return res.status(400).send("Bad Request");
const prefix = code.startsWith("VIP"); // quebra se code não for string
```
**Depois — `src/validators/loan.validator.js`:**
```js
function validateLoan(body) {
  const { memberId, code } = body || {};
  if (!memberId || !code) return "Bad Request";
  if (typeof code !== "string" && typeof code !== "number") return "Bad Request";
  return null;
}
module.exports = { validateLoan };
```
```js
const error = validateLoan(req.body);
if (error) return res.status(400).send(error);
const code = String(req.body.code);
```

**Critério de conclusão:** entradas inválidas são rejeitadas de forma consistente antes de atingir regras de negócio ou persistência.

---

## P11 — Error handler centralizado

**Corrige:** AP11.

**O que fazer:**

- Centralize o tratamento de erros em um handler ou middleware registrado conforme o ciclo de execução do framework.
- Diferencie erros esperados de validação, autenticação, autorização e recurso inexistente de falhas inesperadas.
- Preserve status codes, formato, chaves e campos adicionais das respostas de erro existentes, exceto informações internas sensíveis.
- Registre falhas inesperadas internamente e retorne uma mensagem genérica com status 500.
- Encaminhe erros síncronos, assíncronos e de banco ao tratamento apropriado. Nunca devolva sucesso quando a operação falhar.
- Remova blocos repetitivos de tratamento de erros quando forem substituídos pelo mecanismo centralizado.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes (Python) — try/except repetido em todo handler:**
```python
def list_books():
    try:
        ...
    except Exception as e:
        print("ERRO: " + str(e))
        return jsonify({"error": str(e)}), 500
```
**Depois — `src/middlewares/error_handler.py`:**
```python
import logging
from flask import jsonify

logger = logging.getLogger(__name__)

class AppError(Exception):
    status_code = 400
    def __init__(self, message):
        super().__init__(message)
        self.message = message

class ValidationError(AppError): status_code = 400
class UnauthorizedError(AppError): status_code = 401
class ForbiddenError(AppError): status_code = 403
class NotFoundError(AppError): status_code = 404

ERROR_KEY = "error"  # use a mesma chave de erro que o projeto já usava nas respostas

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({ERROR_KEY: err.message}), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        logger.exception("Erro inesperado")
        return jsonify({ERROR_KEY: "Erro interno do servidor"}), 500
```
Os controllers apenas lançam `NotFoundError(...)`, `ValidationError(...)`. Se o projeto devolve campos extras junto do erro (ex: `"success": false`), inclua-os no handler para manter o formato.

**Depois (Express) — middleware com 4 argumentos, registrado por último:**
```js
// src/middlewares/errorHandler.js
const logger = require("../config/logger");

class AppError extends Error {
  constructor(message, status = 400) { super(message); this.status = status; }
}

// mantenha o mesmo formato de erro que o projeto já usava (texto puro ou JSON)
function errorHandler(err, req, res, next) {
  if (err instanceof AppError) return res.status(err.status).send(err.message);
  logger.error(err);
  res.status(500).send("Erro interno do servidor");
}

module.exports = { AppError, errorHandler };
```
Erros em callbacks e Promises são repassados com `next(err)`; erros de banco nunca são ignorados:
```js
// Antes
db.run("DELETE FROM members WHERE id = ?", [id], (err) => { res.send("ok"); });
// Depois
db.run("DELETE FROM members WHERE id = ?", [id], (err) => {
  if (err) return next(err);
  res.send("ok");
});
```

**Critério de conclusão:** os erros são tratados consistentemente, sem vazamento de detalhes internos ou falhas silenciosas.

---

## P12 — Constantes nomeadas e renomeação

**Corrige:** AP12.

**O que fazer:**

- Substitua números mágicos e strings repetidas que representam regras de negócio por constantes nomeadas, enums ou estruturas equivalentes.
- Utilize nomes descritivos para variáveis, funções, parâmetros e estruturas de dados.
- Agrupe valores relacionados quando isso reduzir repetição e melhorar a clareza.
- Preserve valores armazenados no banco, nomes de campos externos e regras de negócio, incluindo limites e ordem de avaliação.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes:**
```python
if days_late > 30:
    fine = days_late * 2.5
elif days_late > 7:
    fine = days_late * 1.0
```
**Depois:**
```python
# dias mínimos de atraso → valor da multa por dia (da maior faixa para a menor)
FINE_RATES = [(30, 2.5), (7, 1.0)]

def calculate_fine(days_late):
    for min_days, rate in FINE_RATES:
        if days_late > min_days:
            return days_late * rate
    return 0
```

**Antes:**
```js
let m = req.body.mbr; let b = req.body.bk_id;
```
**Depois** (o contrato do body não muda, só os nomes internos):
```js
const { mbr: memberId, bk_id: bookId } = req.body;
```

**Antes:** `s1 = ...count()` … `s4 = ...count()` / `def get_book(id):`
**Depois:** um dicionário `count_by_status` / `def get_book(book_id):`

Status e papéis usados como strings soltas (`"returned"`, `"admin"`) viram constantes ou enum (`LoanStatus.RETURNED`, `Role.ADMIN`). O valor gravado no banco e devolvido na API continua o mesmo.

**Critério de conclusão:** o código expressa claramente a finalidade de cada valor e identificador sem modificar contratos externos.

---

## P13 — Logger configurado e remoção de código morto

**Corrige:** AP13.

**O que fazer:**

- Substitua impressões de diagnóstico dispersas por um mecanismo de logging consistente.
- Configure o logger uma única vez no composition root ou módulo de configuração correspondente.
- Utilize níveis adequados de log e associe a verbosidade à configuração da aplicação.
- Não registre segredos ou dados sensíveis.
- Identifique imports, variáveis, funções e exports sem uso. Confirme a ausência de referências, inclusive registros indiretos, antes de removê-los.

**Exemplos (domínio fictício de biblioteca — ilustrativos, não copie nomes):**

**Antes:**
```python
import os, sys, json, datetime   # os, sys, json sem uso
print("Livro criado com ID: " + str(book_id))
```
**Depois:**
```python
import datetime
import logging

logger = logging.getLogger(__name__)
logger.info("Livro criado com ID %s", book_id)
```
Configure o logging uma vez, no composition root:
```python
logging.basicConfig(level=logging.DEBUG if Settings.DEBUG else logging.INFO)
```

**Node:**
```js
// src/config/logger.js — sem dependências externas
const logger = {
  info: (...args) => console.log(new Date().toISOString(), "[INFO]", ...args),
  error: (...args) => console.error(new Date().toISOString(), "[ERROR]", ...args),
};
module.exports = logger;
```
Remova imports, variáveis, funções e exports não usados. Antes de remover, confirme com uma busca no projeto que não há outra referência.

**Critério de conclusão:** o logging é consistente e o código comprovadamente inutilizado foi removido sem afetar a aplicação.