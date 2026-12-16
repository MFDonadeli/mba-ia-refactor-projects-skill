# Phase 1 — task-manager-api

```text
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1 (ORM), flask-cors 4.0.0, marshmallow 3.20.1 (declarada, não usada), requests 2.31.0 (não usada), python-dotenv 1.0.0 (não usada)
Database:      SQLite (sqlite:///tasks.db) via ORM SQLAlchemy (Flask-SQLAlchemy)
Domain:        Gerenciador de tarefas — users, tasks (status/prioridade/prazo/tags), categories e relatórios de produtividade
Architecture:  Parcialmente em camadas — já existem models/, routes/, services/, utils/ com um arquivo por entidade, mas as rotas concentram validação, regra de negócio, queries e formatação; config hardcoded; sem controllers
Source files:  15 files analyzed (app.py, database.py, seed.py, models/__init__.py, models/user.py, models/task.py, models/category.py, routes/__init__.py, routes/user_routes.py, routes/task_routes.py, routes/report_routes.py, services/__init__.py, services/notification_service.py, utils/__init__.py, utils/helpers.py)
DB tables:     users, tasks, categories
Run command:   python seed.py && python app.py (porta 5000)
Endpoints:     22 endpoints
  GET    /
  GET    /health
  GET    /users
  GET    /users/<int:user_id>
  POST   /users
  PUT    /users/<int:user_id>
  DELETE /users/<int:user_id>
  GET    /users/<int:user_id>/tasks
  POST   /login
  GET    /tasks
  GET    /tasks/<int:task_id>
  POST   /tasks
  PUT    /tasks/<int:task_id>
  DELETE /tasks/<int:task_id>
  GET    /tasks/search
  GET    /tasks/stats
  GET    /reports/summary
  GET    /reports/user/<int:user_id>
  GET    /categories
  POST   /categories
  PUT    /categories/<int:cat_id>
  DELETE /categories/<int:cat_id>
================================
```

```
================================
```
