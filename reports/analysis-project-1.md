# Phase 1 — code-smells-project

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib)
Database:      SQLite (`loja.db`) via SQL puro (`sqlite3.connect`), sem ORM; schema e seed criados automaticamente em `get_db()`
Domain:        E-commerce / loja virtual — produtos, usuários, pedidos e itens de pedido, com relatório de vendas
Architecture:  Monolito sem camadas — os nomes `models.py`/`controllers.py` não separam camadas: cada arquivo cobre todos os domínios; `controllers.py` mistura validação, regras, notificações e SQL (health); `models.py` mistura SQL, regras de negócio (estoque, desconto) e formatação; `app.py` tem rotas com SQL direto
Source files:  4 files analyzed (app.py, controllers.py, database.py, models.py)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Run command:   python app.py (porta 5000) — seed automático no primeiro boot
Endpoints:     19 endpoints
  GET    /
  GET    /health
  GET    /produtos
  GET    /produtos/busca            (query: q, categoria, preco_min, preco_max)
  GET    /produtos/<int:id>
  POST   /produtos                  (body: nome, descricao, preco, estoque, categoria)
  PUT    /produtos/<int:id>         (body: nome, descricao, preco, estoque, categoria)
  DELETE /produtos/<int:id>
  GET    /usuarios
  GET    /usuarios/<int:id>
  POST   /usuarios                  (body: nome, email, senha)
  POST   /login                     (body: email, senha)
  POST   /pedidos                   (body: usuario_id, itens[{produto_id, quantidade}])
  GET    /pedidos
  GET    /pedidos/usuario/<int:usuario_id>
  PUT    /pedidos/<int:pedido_id>/status   (body: status)
  GET    /relatorios/vendas
  POST   /admin/reset-db
  POST   /admin/query               (body: sql)
================================
```
