# Audit Report — task-manager-api

```text
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-15

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 4 | LOW: 2
Total: 12 findings

## Findings

### F01 [CRITICAL] Segredos hardcoded ou expostos (AP02)
File: app.py:11, 13, 34, services/notification_service.py:7-10
Description: SECRET_KEY fixa ('super-secret-key-123', linha 13), URI do banco fixa (linha 11), app.run(debug=True, host='0.0.0.0') (linha 34) e credenciais SMTP literais no serviço de notificação (email_user='taskmanager@gmail.com', email_password='senha123', linhas 9-10).
Impact: Segredos vazam com o repositório; o debugger do Werkzeug exposto em 0.0.0.0 permite execução remota de código; a SECRET_KEY conhecida permite forjar sessões/tokens assinados.
Recommendation: Mover para config.py lendo variáveis de ambiente (.env + .env.example), com debug desligado por padrão — Playbook: P02

### F02 [CRITICAL] Senha insegura (AP03)
File: models/user.py:21, 29, 32, routes/user_routes.py:33, 64, 85, 115, 129, 209, seed.py:19, 26, 33
Description: Senhas guardadas com hashlib.md5 sem salt (linhas 29 e 32); User.to_dict() inclui 'password' (linha 21), então o hash vai na resposta de GET /users/<id>, POST /users, PUT /users/<id> e POST /login; tamanho mínimo de 4 caracteres; seed com senhas triviais ('1234', 'abcd', 'pass').
Impact: Qualquer cliente lê o hash MD5 de qualquer usuário e o quebra em segundos com rainbow tables.
Recommendation: Usar werkzeug.security (generate_password_hash/check_password_hash) e remover password de to_dict() — Playbook: P03

### F03 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
File: routes/user_routes.py:210, 92-132, 134-151, routes/task_routes.py:156-238, routes/report_routes.py:190-223
Description: O login devolve um token falso e previsível ('fake-jwt-token-' + str(user.id), linha 210) que nunca é verificado. Nenhuma rota exige autenticação: qualquer pessoa pode apagar usuários (DELETE /users/<id>), promover-se a admin (PUT /users/<id> com "role": "admin", linhas 119-122) e apagar tasks e categorias.
Impact: Tomada de contas e escalada de privilégio sem credenciais; qualquer dado pode ser destruído.
Recommendation: Emitir um token assinado e verificável no login e criar um decorator @login_required / @admin_required para as rotas de escrita — Playbook: P04

### F04 [HIGH] God Class / God File (AP05)
File: routes/report_routes.py:1-223, routes/task_routes.py:1-299, routes/user_routes.py:1-211
Description: Cada arquivo de rotas acessa o banco, valida entrada, aplica regra de negócio e formata a resposta. report_routes.py também mistura dois domínios: relatórios e o CRUD completo de categories (linhas 157-223). Severidade baixada de CRITICAL para HIGH porque já existe uma separação real em models/ e um arquivo por entidade.
Impact: Nada pode ser testado sem subir o HTTP; CRUD de categorias fica escondido em "reports".
Recommendation: Separar routes (finas) / controllers (regra) / models (persistência) por domínio, criando category_routes e category_controller — Playbook: P05

### F05 [HIGH] Regra de negócio na camada de rotas (AP06)
File: routes/task_routes.py:11-63, 85-154, 156-223, 273-299, routes/user_routes.py:42-90, 92-132, 153-183, routes/report_routes.py:12-101, 103-155
Description: Handlers com 30 a 90 linhas de cálculos e loops. A regra de "atrasada" (due_date < utcnow e status fora de done/cancelled) aparece copiada em 6 lugares (task_routes.py:30-39, 71-80, 284-287, user_routes.py:171-180, report_routes.py:34-37, 132-135) mesmo existindo Task.is_overdue() em models/task.py:50-60. A taxa de conclusão é recalculada em task_routes.py:296 e report_routes.py:67 e 151.
Impact: Regras divergem quando mudam e não podem ser testadas isoladamente.
Recommendation: Extrair para controllers (TaskController, UserController, ReportController) e reutilizar Task.is_overdue — Playbook: P06

### F06 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)
File: app.py:9-31, services/notification_service.py:6, 15
Description: A app é criada no import do módulo, com db.create_all() executado no import (linhas 30-31), então seed.py faz `from app import app` e herda esses efeitos. NotificationService guarda notificações numa lista em memória (self.notifications, linha 6) e instancia smtplib.SMTP internamente (linha 15).
Impact: Não dá para criar apps isoladas para teste nem trocar configuração ou dependências; o estado em memória se perde e vaza entre requisições.
Recommendation: Usar uma app factory create_app(config) como composition root e injetar config/transport no serviço — Playbook: P07

### F07 [MEDIUM] Query N+1 (AP08)
File: routes/task_routes.py:41-57, 275-281, routes/user_routes.py:22, routes/report_routes.py:15-28, 55-68, 159-164
Description: GET /tasks faz User.query.get e Category.query.get para cada task (linhas 42 e 51); GET /users usa lazy load len(u.tasks) por usuário; summary roda uma query por usuário (linha 56) e 12 COUNTs separados (linhas 15-28); GET /categories faz um COUNT por categoria (linha 163).
Impact: O número de queries cresce linearmente com os dados e os endpoints de listagem e relatório ficam lentos.
Recommendation: Usar eager loading (joinedload) e agregações com GROUP BY — Playbook: P08

### F08 [MEDIUM] API deprecated (AP09)
File: routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227, routes/user_routes.py:29, 94, 136, 155, routes/report_routes.py:105, 192, 213, models/user.py:14, models/task.py:15, 16, 52, models/category.py:11, utils/helpers.py:38, services/notification_service.py:35, seed.py:66, 67, 69, 70, 74, routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133
Description: Model.query.get(id) é API legada no SQLAlchemy 2.x (LegacyAPIWarning). datetime.utcnow() está deprecated desde o Python 3.12, e o ambiente roda Python 3.15.
Impact: Gera warnings hoje e quebra em versões futuras do SQLAlchemy/Python.
Recommendation: Trocar por db.session.get(Model, id) e por datetime.now(timezone.utc) (helper utcnow naive para manter o formato) — Playbook: P09

### F09 [MEDIUM] Validação ausente, duplicada ou inconsistente (AP10)
File: routes/task_routes.py:96-114, 167-184, 261, 264, routes/user_routes.py:61-65, 102-125, routes/report_routes.py:180, 196-202, utils/helpers.py:57-108
Description: priority é comparada sem checar o tipo (`priority < 1`, linha 113): "priority": "alta" gera TypeError e 500. int(priority) / int(user_id) na busca (linhas 261, 264) dão 500 com valor não numérico. PUT /categories não verifica o body (data None em 197 → 500). color não é validada (180, 202), embora exista is_valid_color. As regras de criar e atualizar divergem (mensagens e checagens diferentes em task_routes 96-100 vs 167-170, user_routes 64 vs 115; name/active sem validação no update). process_task_data em helpers.py:57-108 reimplementa tudo e nunca é usado.
Impact: Entrada inválida derruba a requisição com 500 ou grava dados inconsistentes.
Recommendation: Centralizar em validators/schemas usados por create e update — Playbook: P10

### F10 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)
File: routes/task_routes.py:13, 62, 137, 151, 204, 221, 236, routes/user_routes.py:87, 130, 149, routes/report_routes.py:186, 207, 221, utils/helpers.py:46, 49, 88, services/notification_service.py:23
Description: `except:` sem tipo em 11 pontos e `except Exception` em outros; o mesmo bloco try/rollback/`return jsonify({'error': ...}), 500` repetido em cada handler; não há error handler central na app.
Impact: Esconde bugs reais (inclusive KeyboardInterrupt/SystemExit) e espalha código repetido.
Recommendation: Exceções de domínio + @app.errorhandler centralizado com rollback — Playbook: P11

### F11 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)
File: routes/report_routes.py:24-28, 45, 129, routes/task_routes.py:32, 104, 113, 141, routes/user_routes.py:64, 71, 115, models/task.py:39, 46, 53, utils/helpers.py:110-116
Description: Literais de negócio espalhados ('done', 'cancelled', 1..5, `priority <= 2`, `days=7`, `len(password) < 4`, `['user','admin','manager']`); nomes p1..p5, u, t, c, cat; `type(tags) == list`. As constantes VALID_STATUSES, VALID_ROLES etc. existem em helpers.py:110-116 mas nunca são usadas.
Impact: As regras ficam escondidas e são fáceis de mudar num lugar e esquecer em outro.
Recommendation: Criar constantes nomeadas num único módulo e renomear as variáveis — Playbook: P12

### F12 [LOW] Higiene: código morto e print no lugar de logging (AP13)
File: app.py:7, routes/task_routes.py:7, 149, 153, 219, 234, routes/user_routes.py:6, 83, 89, 147, routes/report_routes.py:7-8, models/task.py:3, 38-48, models/user.py:34-38, utils/helpers.py:2-7, 9-55, services/notification_service.py:1-48
Description: Imports não usados (os, sys, json, time, hashlib, re, math, format_date, calculate_percentage); métodos mortos (Task.validate_status/validate_priority, User.is_admin, quase todo helpers.py); NotificationService nunca referenciado; print() usado para registrar eventos (linhas 83, 89, 147, 149, 153, 219, 234 e helpers 39-41).
Impact: Ruído na leitura; os logs não têm nível nem destino configurável.
Recommendation: Configurar o logging e remover o código morto — Playbook: P13

## Deprecated APIs

| File:line | Deprecated | Modern replacement |
|---|---|---|
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227 | Model.query.get(id) | db.session.get(Model, id) |
| routes/user_routes.py:29, 94, 136, 155 | Model.query.get(id) | db.session.get(Model, id) |
| routes/report_routes.py:105, 192, 213 | Model.query.get(id) | db.session.get(Model, id) |
| models/user.py:14, models/task.py:15, 16, 52, models/category.py:11 | datetime.utcnow | datetime.now(timezone.utc) (helper utcnow) |
| routes/task_routes.py:31, 72, 215, 285, routes/user_routes.py:172, routes/report_routes.py:35, 42, 45, 71, 133 | datetime.utcnow() | datetime.now(timezone.utc) (helper utcnow) |
| utils/helpers.py:38, services/notification_service.py:35, seed.py:66, 67, 69, 70, 74 | datetime.utcnow() | datetime.now(timezone.utc) (helper utcnow) |

## Refactoring Plan (Phase 3 preview)
- Target architecture: reorganização parcial — manter models/, routes/, services/, utils/ e adicionar config, controllers, validators e middleware
- Main changes:
  - config.py com variáveis de ambiente + app factory create_app() (sem efeitos no import) + .env.example
  - controllers/ (task, user, category, report) com a regra de negócio; rotas finas; CRUD de categories sai de report_routes para category_routes
  - Senha com werkzeug.security, to_dict sem password, token assinado (itsdangerous) + decorators de autenticação/admin nas rotas de escrita
  - Validação centralizada, exceções de domínio + error handler global, logging no lugar de print
  - Eliminar N+1 (joinedload/GROUP BY) e trocar APIs deprecated; remover código morto
- Endpoints to preserve: 22 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================
```
