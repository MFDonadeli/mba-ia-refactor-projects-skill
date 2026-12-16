# Phase 1 — ecommerce-api-legacy

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js)
Framework:     Express ^4.18.2
Dependencies:  express ^4.18.2, sqlite3 ^5.1.6 (sem ORM, validação, CORS ou dotenv)
Database:      SQLite em memória (`':memory:'`), SQL puro com driver `sqlite3`. As seeds rodam no boot e os dados somem ao reiniciar.
Domain:        LMS com checkout: venda de cursos (users, courses, enrollments, payments, audit_logs)
Architecture:  Monolito sem camadas. A classe `AppManager` concentra criação do banco, seeds, rotas, regras de pagamento, validação e formatação da resposta. `utils.js` mistura config com segredos, estado global e "criptografia".
Source files:  3 files analyzed (src/app.js, src/AppManager.js, src/utils.js)
DB tables:     users, courses, enrollments, payments, audit_logs
Run command:   npm start → node src/app.js (porta 3000)
Endpoints:     3 endpoints
  POST   /api/checkout                 body: { usr, eml, pwd, c_id, card }
  GET    /api/admin/financial-report
  DELETE /api/users/:id
================================
```
