❯ /refactor-arch

  Read 1 file, listed 1 directory

================================
PHASE 1: PROJECT ANALYSIS

Language:      JavaScript (Node.js)
Framework:     Express ^4.18.2
Dependencies:  express ^4.18.2, sqlite3 ^5.1.6 (sem ORM, validação, CORS ou dotenv)
Database:      SQLite em memória (':memory:'), SQL puro com driver sqlite3. As seeds rodam no boot e os dados somem ao reiniciar.
Domain:        LMS com checkout: venda de cursos (users, courses, enrollments, payments, audit_logs)
Architecture:  Monolito sem camadas. A classe AppManager concentra criação do banco, seeds, rotas, regras de pagamento, validação e formatação da resposta. utils.js mistura config com segredos, estado global e "criptografia".
Source files:  3 files analyzed (src/app.js, src/AppManager.js, src/utils.js)
DB tables:     users, courses, enrollments, payments, audit_logs
Run command:   npm start → node src/app.js (porta 3000)
Endpoints:     3 endpoints
  POST   /api/checkout                 body: { usr, eml, pwd, c_id, card }
  GET    /api/admin/financial-report
  DELETE /api/users/:id

================================
ARCHITECTURE AUDIT REPORT

Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-15

Summary

CRITICAL: 4 | HIGH: 3 | MEDIUM: 2 | LOW: 2
Total: 11 findings

Findings

F01 [CRITICAL] Segredos hardcoded ou expostos (AP02)

File: src/utils.js:2-4, src/AppManager.js:45
Description: Há credenciais literais no código: dbPass: "senha_super_secreta_prod_123", dbUser: "admin_master" e paymentGatewayKey: "pk_live_1234567890abcdef". Além disso, a linha 45 grava no log o número completo do cartão e a chave do gateway: console.log(\Processando cartão ${cc} na chave ${config.paymentGatewayKey}`). Impact: Quem tiver acesso ao repositório ou aos logs obtém a chave de produção do gateway e os números de cartão dos clientes. Isso também viola o PCI-DSS. Recommendation: Carregar a configuração de variáveis de ambiente com um módulo config` central e não registrar cartão nem chave em log — Playbook: P02

F02 [CRITICAL] Senha insegura (AP03)

File: src/utils.js:17-23, src/AppManager.js:18, 68
Description: badCrypto é um "hash" caseiro que só repete os 2 primeiros caracteres do base64 da senha e corta o resultado em 10 caracteres: senhas com o mesmo prefixo geram o mesmo valor, e é reversível. O seed grava a senha '123' em texto puro (linha 18), e o checkout usa a senha padrão fixa "123456" quando pwd não é enviado (linha 68).
Impact: As senhas podem ser recuperadas ou colidem trivialmente, e contas criadas sem senha ficam com uma senha conhecida.
Recommendation: Usar um hash seguro com salt (crypto.scrypt), remover a senha padrão e não gravar senha em texto puro no seed — Playbook: P03

F03 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)

File: src/AppManager.js:80, 131
Description: GET /api/admin/financial-report expõe a receita e a lista de alunos, e DELETE /api/users/:id apaga qualquer usuário. Nenhum dos dois tem middleware nem checagem de identidade ou papel.
Impact: Qualquer pessoa na rede pode ler dados financeiros e pessoais ou apagar usuários.
Recommendation: Criar um middleware de autenticação por token (Bearer, vindo de variável de ambiente) e aplicá-lo às rotas admin e de exclusão — Playbook: P04

F04 [CRITICAL] God Class / God File (AP05)

File: src/AppManager.js:4-139
Description: A classe AppManager cria a conexão (linha 7), define o schema e as seeds (linhas 10-23), registra todas as rotas (linhas 25-138), aplica regras de pagamento e matrícula, valida a entrada e formata as respostas. Ela cobre os domínios checkout, relatórios e usuários.
Impact: Nada pode ser testado isoladamente, e qualquer mudança mexe no arquivo inteiro.
Recommendation: Dividir em config/, database/, models/ (um por entidade), controllers/, routes/ e middlewares/ — Playbook: P05

F05 [HIGH] Regra de negócio na camada de rotas (AP06)

File: src/AppManager.js:28-78, 80-129, 131-137
Description: O handler de checkout tem cerca de 50 linhas com 5 callbacks aninhados. Ele cria o usuário, decide a aprovação do pagamento (cc.startsWith("4") ? "PAID" : "DENIED", linha 46) e grava matrícula, pagamento e auditoria sem transação. O relatório calcula a receita dentro do handler (linhas 108-110). O DELETE remove o usuário e deixa matrículas e pagamentos órfãos, e a própria resposta admite isso (linha 135).
Impact: As regras não são reutilizáveis nem testáveis sem HTTP. Uma falha no meio do checkout deixa matrícula sem pagamento.
Recommendation: Extrair as regras para controllers/serviços (checkout em transação, exclusão em cascata) e deixar as rotas finas — Playbook: P06

F06 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)

File: src/utils.js:9-15, 25, src/AppManager.js:7, src/app.js:8-9
Description: globalCache e totalRevenue são variáveis de módulo exportadas, e logAndCache muta globalCache a cada checkout. AppManager instancia o próprio banco (new sqlite3.Database(':memory:')) em vez de recebê-lo.
Impact: O estado é compartilhado entre requisições, o cache cresce sem limite e não dá para injetar um banco de teste.
Recommendation: Criar um composition root em app.js que monta a conexão e a injeta em models e controllers, e remover o cache global — Playbook: P07

F07 [HIGH] Validação ausente, duplicada ou inconsistente (AP10)

File: src/AppManager.js:29-35, 46, 132
Description: Os campos do body só são checados quanto à presença (linha 35), sem tipo nem formato. Se card chegar como número, cc.startsWith (linha 46) lança uma exceção dentro do callback do sqlite. Também não há validação de e-mail, de c_id ou do :id do DELETE. A severidade subiu de MEDIUM para HIGH porque essa exceção fica sem tratamento e derruba o processo inteiro.
Impact: Uma única requisição malformada derruba a API para todos os clientes, e dados inválidos entram no banco.
Recommendation: Criar uma camada de validação centralizada (validators/) chamada antes do controller e que devolva 400 — Playbook: P10

F08 [MEDIUM] Query N+1 (AP08)

File: src/AppManager.js:83-106
Description: O relatório busca todos os cursos, depois roda uma query de matrículas por curso (linha 92) e duas queries por matrícula, de usuário (linha 104) e de pagamento (linha 106). Isso dá 1 + C + 2·E queries com contadores manuais de callbacks pendentes.
Impact: O número de queries cresce com o número de matrículas, e a lógica de contadores é frágil: um erro deixa a resposta pendurada.
Recommendation: Usar uma única query com LEFT JOIN entre courses, enrollments, users e payments e agregar em memória — Playbook: P08

F09 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)

File: src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 92-93, 104, 106, 133-135
Description: Cada callback trata o erro do seu jeito, com respostas em texto puro ("Erro DB", "Erro Pagamento"). Na linha 38, um erro de banco é confundido com 404. Nas linhas 57, 92, 104, 106 e 133, err é ignorado: se a query da linha 92 falhar, enrollments.length lança TypeError. O DELETE responde sucesso mesmo com erro ou id inexistente. Não existe error handler central.
Impact: As falhas ficam escondidas ou derrubam o processo, e as respostas de erro são inconsistentes.
Recommendation: Promisificar o acesso ao banco, propagar erros com next(err) e usar um middleware de erro central — Playbook: P11

F10 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)

File: src/AppManager.js:29-33, 46, 108, 132, src/utils.js:19
Description: As variáveis têm uma ou duas letras (u, e, p, cid, cc). A aprovação depende da string literal "4", e os status 'PAID'/'DENIED' são literais espalhados. O loop usa o número mágico 10000.
Impact: A regra de aprovação e os status ficam escondidos e duplicados no código.
Recommendation: Criar constantes nomeadas (PAYMENT_STATUS, APPROVED_CARD_PREFIX) e nomes descritivos, mantendo os nomes de campo do contrato (usr, eml...) — Playbook: P12

F11 [LOW] Higiene: código morto e console.log no lugar de logging (AP13)

File: src/app.js:13, src/utils.js:5, 10, 13, 25, src/AppManager.js:2, 45
Description: console.log é usado como log da aplicação (app.js:13, utils.js:13, AppManager.js:45). totalRevenue é importado sem uso (AppManager.js:2). dbUser, dbPass, smtpUser e o export de globalCache nunca são usados.
Impact: Há ruído na leitura, e os logs não têm nível nem destino configurável.
Recommendation: Criar um logger simples com níveis e remover o código morto — Playbook: P13

Deprecated APIs

Nenhuma API deprecated detectada.

Refactoring Plan (Phase 3 preview)

- Target architecture: MVC completo (o projeto é um monolito sem camadas)
- Main changes:
  - src/config/ com env vars (porta, chave do gateway, token admin) e src/database/ com a conexão injetada, schema e seed
  - src/models/ (User, Course, Enrollment, Payment, AuditLog) com queries parametrizadas e promisificadas, e relatório com JOIN
  - src/controllers/ (checkout em transação, relatório, exclusão de usuário em cascata) e src/routes/ finas
  - src/middlewares/ (autenticação Bearer para admin/delete, validação e error handler central) e src/utils/ (hash scrypt, logger)
  - Remoção de AppManager.js e utils.js; npm start e porta 3000 mantidos
- Endpoints to preserve: 3 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]

Churned for 54s · done 7:36 PM

❯ y

  Read 2 files, ran 1 shell command

Agora a linha de base: subo a aplicação original e chamo cada endpoint.

  Listed 1 directory, ran 2 shell commands

Linha de base registrada: checkout devolve 200/400/404 em texto ou JSON, o relatório e o DELETE devolvem 200, e a ordem do relatório não é determinística. Agora crio a estrutura MVC.

  Ran 1 shell command · 1 failed

⏺ Bash(cd /Users/mfdonadeli/projects/MBA/mba-ia-refactor-projects-skill/ecommerce-api-legacy/src &&
      cat > config/settings.js <<'EOF'…)
ok
Created src/config/settings.js +21
const nodeEnv = process.env.NODE_ENV || 'development';

const settings = {
    nodeEnv,
    isProduction: nodeEnv === 'production',
    port: Number(process.env.PORT || 3000),
    databasePath: process.env.DATABASE_PATH || ':memory:',
    paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
    adminToken: process.env.ADMIN_TOKEN || '',
    logLevel: process.env.LOG_LEVEL || 'info',
};

if (!Number.isInteger(settings.port) || settings.port <= 0) {
    throw new Error('PORT inválida');
}

if (settings.isProduction && !settings.adminToken) {
    throw new Error('ADMIN_TOKEN é obrigatório em produção');
}

module.exports = settings;
Created src/config/logger.js +16
const LEVELS = { error: 0, warn: 1, info: 2, debug: 3 };

function createLogger(level = 'info') {
    const threshold = LEVELS[level] ?? LEVELS.info;
    const write = (name, stream) => (...args) => {
        if (LEVELS[name] <= threshold) stream(new Date().toISOString(), `[${name.toUpperCase()}]`, ...args);
    };
    return {
        error: write('error', console.error),
        warn: write('warn', console.warn),
        info: write('info', console.log),
        debug: write('debug', console.log),
    };
}

module.exports = { createLogger };
Created src/database/connection.js +53
const sqlite3 = require('sqlite3');

/**
 * Cria a conexão SQLite e expõe helpers baseados em Promise.
 * Transações são serializadas por uma fila, pois a conexão é única.
 */
function createDatabase(databasePath) {
    const raw = new sqlite3.Database(databasePath);
    let queue = Promise.resolve();

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        raw.run(sql, params, function onRun(err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    const exec = (sql) => new Promise((resolve, reject) => {
        raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    });

    function transaction(work) {
        const result = queue.then(async () => {
            await exec('BEGIN');
            try {
                const value = await work();
                await exec('COMMIT');
                return value;
            } catch (err) {
                await exec('ROLLBACK').catch(() => {});
                throw err;
            }
… +13 lines
Created src/database/schema.js +13
const SCHEMA = `
    CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, pass TEXT);
    CREATE TABLE IF NOT EXISTS courses (id INTEGER PRIMARY KEY, title TEXT, price REAL, active INTEGER);
    CREATE TABLE IF NOT EXISTS enrollments (id INTEGER PRIMARY KEY, user_id INTEGER, course_id INTEGER);
    CREATE TABLE IF NOT EXISTS payments (id INTEGER PRIMARY KEY, enrollment_id INTEGER, amount REAL, status TEXT);
    CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY, action TEXT, created_at DATETIME);
`;

function createSchema(db) {
    return db.exec(SCHEMA);
}

module.exports = { createSchema };
Created src/database/seed.js +20
const { hashPassword } = require('../utils/password');
const { PAYMENT_STATUS } = require('../models/payment.model');

/** Dados iniciais de teste (mesmos do projeto original; senha agora em hash). */
async function seed(db) {
    const existing = await db.get('SELECT COUNT(*) AS total FROM users');
    if (existing.total > 0) return;

    await db.transaction(async () => {
        await db.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            ['Leonan', 'leonan@fullcycle.com.br', hashPassword('123')]);
        await db.run('INSERT INTO courses (title, price, active) VALUES (?, ?, ?), (?, ?, ?)',
            ['Clean Architecture', 997.0, 1, 'Docker', 497.0, 1]);
        await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [1, 1]);
        await db.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [1, 997.0, PAYMENT_STATUS.PAID]);
    });
}

module.exports = { seed };
… +3 files changed
src/utils/password.js
src/utils/errors.js
src/utils/asyncHandler.js
(files that changed while this command ran, by the command or by another process; a convenience view, not a review or audit of the command)

⏺ Bash(cat > models/user.model.js <<'EOF'…)
ok
Created src/models/user.model.js +26
class UserModel {
    constructor(db) {
        this.db = db;
    }

    findIdByEmail(email) {
        return this.db.get('SELECT id FROM users WHERE email = ?', [email]);
    }

    findById(userId) {
        return this.db.get('SELECT id, name, email FROM users WHERE id = ?', [userId]);
    }

    async create({ name, email, passwordHash }) {
        const { lastID } = await this.db.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)', [name, email, passwordHash]);
        return lastID;
    }

    async deleteById(userId) {
        const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [userId]);
        return changes;
    }
}

module.exports = UserModel;
Created src/models/course.model.js +28
const COURSE_ACTIVE = 1;

class CourseModel {
    constructor(db) {
        this.db = db;
    }

    findActiveById(courseId) {
        return this.db.get('SELECT * FROM courses WHERE id = ? AND active = ?', [courseId, COURSE_ACTIVE]);
    }

    /** Cursos com matrículas, alunos e pagamentos em uma única query (substitui o N+1). */
    findAllWithEnrollmentsAndPayments() {
        return this.db.all(`
            SELECT c.id AS course_id, c.title AS course_title,
                   e.id AS enrollment_id,
                   u.name AS student_name,
                   p.amount AS payment_amount, p.status AS payment_status
            FROM courses c
            LEFT JOIN enrollments e ON e.course_id = c.id
            LEFT JOIN users u ON u.id = e.user_id
            LEFT JOIN payments p ON p.enrollment_id = e.id
            ORDER BY c.id, e.id
        `);
    }
}

module.exports = CourseModel;
Created src/models/enrollment.model.js +17
class EnrollmentModel {
    constructor(db) {
        this.db = db;
    }

    async create({ userId, courseId }) {
        const { lastID } = await this.db.run(
            'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
        return lastID;
    }

    deleteByUserId(userId) {
        return this.db.run('DELETE FROM enrollments WHERE user_id = ?', [userId]);
    }
}

module.exports = EnrollmentModel;
Created src/models/payment.model.js +26
const PAYMENT_STATUS = Object.freeze({
    PAID: 'PAID',
    DENIED: 'DENIED',
});

class PaymentModel {
    constructor(db) {
        this.db = db;
    }

    async create({ enrollmentId, amount, status }) {
        const { lastID } = await this.db.run(
            'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, amount, status]);
        return lastID;
    }

    deleteByUserId(userId) {
        return this.db.run(
            'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)',
            [userId]);
    }
}

module.exports = PaymentModel;
module.exports.PAYMENT_STATUS = PAYMENT_STATUS;
Created src/models/auditLog.model.js +11
class AuditLogModel {
    constructor(db) {
        this.db = db;
    }

    record(action) {
        return this.db.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]);
    }
}

module.exports = AuditLogModel;
… +3 files changed
src/services/paymentGateway.service.js
src/validators/checkout.validator.js
src/validators/user.validator.js

⏺ Bash(cat > controllers/checkout.controller.js <<'EOF'…)
{
  "name": "desafio-arquitetura-ia-boilerplate",
  "version": "1.0.0",
… +10 lines
Created src/controllers/checkout.controller.js +39
const { validateCheckout } = require('../validators/checkout.validator');
const { NotFoundError, ValidationError, PaymentDeclinedError } = require('../utils/errors');
const { hashPassword } = require('../utils/password');
const { PAYMENT_STATUS } = require('../models/payment.model');

class CheckoutController {
    constructor({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway }) {
        Object.assign(this, { db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway });
    }

    async checkout(body) {
        const { name, email, password, courseId, cardNumber } = validateCheckout(body);

        const course = await this.courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const existingUser = await this.userModel.findIdByEmail(email);
        if (!existingUser && !password) throw new ValidationError();

        const status = this.paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

        const enrollmentId = await this.db.transaction(async () => {
            const user = await this.userModel.findIdByEmail(email);
            const userId = user
                ? user.id
                : await this.userModel.create({ name, email, passwordHash: hashPassword(password) });

            const newEnrollmentId = await this.enrollmentModel.create({ userId, courseId });
            await this.paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status });
            await this.auditLogModel.record(`Checkout curso ${courseId} por ${userId}`);
            return newEnrollmentId;
        });

        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }
}

module.exports = CheckoutController;
Created src/controllers/report.controller.js +34
const { PAYMENT_STATUS } = require('../models/payment.model');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
    constructor({ courseModel }) {
        this.courseModel = courseModel;
    }

    async financialReport() {
        const rows = await this.courseModel.findAllWithEnrollmentsAndPayments();
        const reportByCourse = new Map();

        for (const row of rows) {
            if (!reportByCourse.has(row.course_id)) {
                reportByCourse.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            const courseData = reportByCourse.get(row.course_id);
            if (row.enrollment_id === null) continue;

            if (row.payment_status === PAYMENT_STATUS.PAID) {
                courseData.revenue += row.payment_amount;
            }
            courseData.students.push({
                student: row.student_name ?? UNKNOWN_STUDENT,
                paid: row.payment_amount ?? 0,
            });
        }

        return [...reportByCourse.values()];
    }
}

module.exports = ReportController;
Created src/controllers/user.controller.js +27
const { validateUserId } = require('../validators/user.validator');
const { NotFoundError } = require('../utils/errors');

class UserController {
    constructor({ db, userModel, enrollmentModel, paymentModel, auditLogModel }) {
        Object.assign(this, { db, userModel, enrollmentModel, paymentModel, auditLogModel });
    }

    /** Remove o usuário junto com suas matrículas e pagamentos, de forma atômica. */
    async remove(rawUserId) {
        const userId = validateUserId(rawUserId);

        await this.db.transaction(async () => {
            const user = await this.userModel.findById(userId);
            if (!user) throw new NotFoundError('Usuário não encontrado');

            await this.paymentModel.deleteByUserId(userId);
            await this.enrollmentModel.deleteByUserId(userId);
            await this.userModel.deleteById(userId);
            await this.auditLogModel.record(`Usuário ${userId} removido`);
        });

        return 'Usuário deletado';
    }
}

module.exports = UserController;
Created src/routes/checkout.routes.js +10
const { Router } = require('express');
const { asyncHandler } = require('../utils/asyncHandler');

module.exports = (checkoutController) => {
    const router = Router();
    router.post('/api/checkout', asyncHandler(async (req, res) => {
        res.status(200).json(await checkoutController.checkout(req.body));
    }));
    return router;
};
Created src/routes/report.routes.js +10
const { Router } = require('express');
const { asyncHandler } = require('../utils/asyncHandler');

module.exports = (reportController, requireAdmin) => {
    const router = Router();
    router.get('/api/admin/financial-report', requireAdmin, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport());
    }));
    return router;
};
… +9 files changed
src/routes/user.routes.js
src/middlewares/auth.js
src/middlewares/errorHandler.js
+6 more

Agora a validação: subo a aplicação refatorada com um token conhecido e repito as chamadas da linha de base.

  Ran 1 shell command

Todos os endpoints batem com a linha de base. Agora testo o boot sem ADMIN_TOKEN, o modo produção e o checklist.

  Ran 2 shell commands

Esse processo node não é meu, então deixo como está. Por último, atualizo o README e o api.http.

⏺ Bash(cat > README.md <<'EOF'
      # ecommerce-api-legacy…)
./.env.example
./README.md
./api.http
… +28 lines
Updated README.md +28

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

Defina `ADMIN_TOKEN` no ambiente. Se ele não estiver definido (fora de produção), um token aleatório é gerado no boot e exibido uma vez no log. Em `NODE_ENV=production`, `ADMIN_TOKEN` é obrigató
rio.

Exemplos de requisições estão em `api.http`.
Updated api.http +3
@baseUrl = http://localhost:3000
@adminToken = <valor de ADMIN_TOKEN>

### Checkout - sucesso
POST {{baseUrl}}/api/checkout


### Relatório financeiro administrativo
GET {{baseUrl}}/api/admin/financial-report
Authorization: Bearer {{adminToken}}

### Deletar usuário
DELETE {{baseUrl}}/api/users/1
Authorization: Bearer {{adminToken}}

================================
PHASE 3: REFACTORING COMPLETE

New Project Structure

ecommerce-api-legacy/
├── .env.example
├── README.md
├── api.http
├── package.json            (start → node src/server.js)
└── src/
    ├── server.js           # entry point
    ├── app.js              # composition root
    ├── config/             settings.js, logger.js
    ├── database/           connection.js, schema.js, seed.js
    ├── models/             user, course, enrollment, payment, auditLog (.model.js)
    ├── controllers/        checkout, report, user (.controller.js)
    ├── routes/             checkout, report, user (.routes.js)
    ├── middlewares/        auth.js, errorHandler.js
    ├── validators/         checkout.validator.js, user.validator.js
    ├── services/           paymentGateway.service.js
    └── utils/              password.js, errors.js, asyncHandler.js
Removed: src/AppManager.js, src/utils.js

Validation

  ✓ Application boots without errors
  ✓ All endpoints respond correctly (3/3 do inventário)
  ✓ Zero anti-patterns remaining
  ✓ Checklist de conformidade (mvc-guidelines.md, seção 6)

Detalhes da validação:
- Checkout: os 5 cenários devolveram o mesmo status, tipo de conteúdo e corpo da linha de base (200 JSON, 400 "Pagamento recusado", 404, 400 "Bad Request").
- Proteção: o relatório e o DELETE respondem igual à linha de base com o token, e 401 sem token ou com token errado.
- Casos que antes falhavam: um card enviado como número agora é aceito (antes derrubava o processo), um JSON malformado dá 400, e um id inexistente ou inválido no DELETE dá 404 ou 400.

Contract changes

- Novo token de admin: GET /api/admin/financial-report e DELETE /api/users/:id agora exigem Authorization: Bearer <ADMIN_TOKEN>. Sem o token, respondem 401 Unauthorized.
- DELETE apaga em cascata: as matrículas e os pagamentos do usuário são apagados na mesma transação. A mensagem passou de "Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco." para "Usuário deletado". Um id inexistente agora dá 404 "Usuário não encontrado", e um id não numérico dá 400.
- Senha obrigatória para conta nova: acabou a senha padrão "123456". Se o checkout criar um usuário novo e não vier pwd, a resposta é 400 "Bad Request".
- Validação mais rígida no checkout: agora são checados o formato do e-mail, se c_id é inteiro positivo e se card tem 4 a 19 dígitos. Qualquer falha dá 400 "Bad Request".
- Pagamento recusado não cria mais usuário: antes, o usuário era criado mesmo com o pagamento recusado. Agora o pagamento é processado antes, e todas as gravações (usuário, matrícula, pagamento, auditoria) acontecem numa única transação.
- Ordem do relatório: passou a ser sempre por curso e por matrícula. Antes, a ordem variava a cada chamada.

Notes

- Porta: a validação rodou na porta 3000. A porta 3055 foi usada só para testar o token gerado no boot. Todos os processos que iniciei foram encerrados.
- Variáveis de ambiente: estão em .env.example:
  - PORT, padrão 3000
  - DATABASE_PATH, padrão :memory:
  - PAYMENT_GATEWAY_KEY
  - ADMIN_TOKEN: se ficar vazio fora de produção, um token aleatório é gerado e aparece uma vez no log. Com NODE_ENV=production, a aplicação não sobe sem ele.
  - NODE_ENV e LOG_LEVEL
- Sem dependências novas: o hash de senha usa crypto.scrypt com salt, e o logger e o token de admin também usam só o módulo nativo do Node.
- Seed mantida: o usuário Leonan continua com a senha de teste "123", agora gravada em hash.
- Removidos por estarem sem uso: globalCache (só era escrito, nunca lido), totalRevenue, dbUser, dbPass e smtpUser. O log do cartão agora mostra só os 4 últimos dígitos, e a chave do gateway não aparece mais.
- Relatório: usa uma única query com LEFT JOIN em vez do N+1. Matrículas órfãs que já existam no banco continuam aparecendo como "Unknown".
- SQL fora de models/: o único caso está em src/database/, que cuida do schema e da seed.
- Atualizados também: README.md (autenticação e estrutura) e api.http (header Authorization).
- Não fiz commit.

Cogitated for 2m 49s · done 7:40 PM