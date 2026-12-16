# Audit Report — code-smells-project

```text
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-15

## Summary
CRITICAL: 5 | HIGH: 2 | MEDIUM: 3 | LOW: 2
Total: 12 findings

## Findings

### F01 [CRITICAL] SQL Injection / execução de SQL arbitrário (AP01)
File: app.py:59-78, models.py:28, 48-49, 58-60, 68, 92, 110, 127-128, 140, 149-150, 155, 158-160, 164-165, 174, 188, 192, 220, 224, 280, 289-299
Description: Quase todas as queries montam a string concatenando dados do cliente, ex: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"` (models.py:110) e `" AND (nome LIKE '%" + termo + "%' ..."` (models.py:291). Além disso, `POST /admin/query` (app.py:59-78) executa qualquer SQL vindo do body (`cursor.execute(query)`, linha 69).
Impact: Dá para entrar como qualquer usuário com `' OR '1'='1' --` no login, ler a tabela `usuarios` inteira pela busca de produtos, e apagar ou alterar qualquer tabela pelo `/admin/query`.
Recommendation: Usar placeholders `?` com parâmetros em todas as queries e remover a execução de SQL arbitrário (ou restringi-la a admin autenticado) — Playbook: P01

### F02 [CRITICAL] Segredos hardcoded ou expostos (AP02)
File: app.py:7, 8, 88, controllers.py:285-289
Description: `SECRET_KEY = "minha-chave-super-secreta-123"` fixo no código (app.py:7), `DEBUG = True` (app.py:8) e `app.run(..., debug=True)` com `host="0.0.0.0"` (app.py:88). O `GET /health` devolve a própria `secret_key`, `debug: True` e `db_path` na resposta (controllers.py:286-289).
Impact: Qualquer cliente lê a chave secreta pelo health check e pode forjar sessões e tokens. O debugger do Werkzeug exposto na rede permite execução remota de código.
Recommendation: Ler `SECRET_KEY`, `DEBUG`, porta e caminho do banco de variáveis de ambiente (módulo de config) e tirar os dados sensíveis da resposta do `/health` — Playbook: P02

### F03 [CRITICAL] Senha insegura (AP03)
File: database.py:31, 75-79, models.py:83, 99, 110, 127-128
Description: As senhas são gravadas em texto puro (models.py:127-128) e comparadas em texto puro no SQL (models.py:110). O seed cria senhas fixas e fracas (`"admin123"`, `"123456"`, database.py:76-78). `get_todos_usuarios` e `get_usuario_por_id` incluem `"senha": row["senha"]` no retorno (models.py:83, 99), então `GET /usuarios` devolve as senhas.
Impact: Qualquer cliente obtém as senhas de todos os usuários, inclusive a do admin. Um vazamento do banco expõe as credenciais na hora.
Recommendation: Gerar hash com `werkzeug.security.generate_password_hash`/`check_password_hash`, migrar o seed para hash e tirar `senha` de toda serialização — Playbook: P03

### F04 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
File: app.py:14-16, 18-19, 24, 26, 28, 47-57, 59-78, controllers.py:176-180
Description: `POST /admin/reset-db` (apaga todas as tabelas) e `POST /admin/query` não têm nenhuma checagem. Criar, alterar e apagar produtos, listar usuários e todos os pedidos, mudar status de pedido e ver o relatório de vendas também são públicos. O login (controllers.py:176-180) não emite nenhuma credencial verificável: só devolve os dados do usuário.
Impact: Qualquer pessoa pode apagar o banco inteiro, executar SQL, mudar preços e status de pedidos e ler dados de todos os clientes.
Recommendation: O login passa a emitir um token assinado (com expiração); um decorator `@login_required`/`@admin_required` protege as rotas administrativas e de escrita — Playbook: P04

### F05 [CRITICAL] God Class / God File (AP05)
File: models.py:1-314, controllers.py:1-292, app.py:1-88
Description: `models.py` (314 linhas) cobre produtos, usuários, pedidos e relatórios, e mistura acesso a banco, regra de negócio (checagem de estoque em 139-146, faixas de desconto em 256-262) e formatação de resposta (dicts montados à mão, repetidos em 12-21, 31-40, 304-313). `controllers.py` (292 linhas) concentra os handlers de todos os domínios, com validação, notificações, formatação JSON e SQL direto (264-292). `app.py` define rotas e também contém handlers com SQL (47-78).
Impact: Não é possível testar nenhuma regra em isolamento, e qualquer mudança em um domínio mexe em arquivos compartilhados por todos.
Recommendation: Separar por domínio em models (dados), controllers (regras), routes (blueprints), com um config e um app factory — Playbook: P05

### F06 [HIGH] Regra de negócio na camada de rotas (AP06)
File: app.py:47-57, 59-78, controllers.py:24-62, 188-220, 237-255, 264-292
Description: Os handlers registrados como rotas executam SQL direto (reset-db, admin/query, health_check com 4 queries). `criar_produto` tem 39 linhas de validação e regra. `criar_pedido` dispara as "notificações" de email, SMS e push (208-210). `atualizar_status_pedido` decide as ações de cada status (247-250).
Impact: As regras (notificar, validar categoria, resetar banco) não podem ser reutilizadas nem testadas sem subir o servidor HTTP.
Recommendation: Deixar as rotas finas (parse do request → controller → resposta) e mover regras e acesso a dados para controllers/models — Playbook: P06

### F07 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)
File: database.py:4-5, 7-10, models.py:1, 5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 286, controllers.py:3, 266, app.py:4, 49, 66
Description: A conexão é uma variável global (`db_connection = None`) alterada com `global db_connection` e aberta com `check_same_thread=False` (database.py:10). Ela é compartilhada entre todas as threads e requisições. Todas as funções chamam `get_db()` diretamente, e o caminho `"loja.db"` está fixo (database.py:5).
Impact: Requisições concorrentes dividem a mesma conexão e as mesmas transações, o que pode gerar commits parciais e race conditions. Também não dá para trocar o banco nos testes.
Recommendation: Usar uma conexão por requisição (`flask.g` + `teardown_appcontext`), com o caminho do banco vindo do config, injetada pelo app factory — Playbook: P07

### F08 [MEDIUM] Query N+1 (AP08)
File: models.py:139-146, 154-166, 177-200, 209-232, 239-254, controllers.py:269-274
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem uma query de itens por pedido (linhas 188 e 220) e uma query de produto por item (192 e 224), usando `cursor2` e `cursor3`. `criar_pedido` busca o mesmo produto duas vezes por item (140 e 155). `relatorio_vendas` faz 5 queries `COUNT`/`SUM` separadas, e o health check faz mais 3.
Impact: Listar N pedidos com M itens custa 1 + N + N·M queries, então o endpoint fica mais lento conforme os dados crescem.
Recommendation: Usar `JOIN` entre `pedidos`, `itens_pedido` e `produtos` agrupado em memória, buscar os produtos do pedido em lote (`WHERE id IN (...)`) e trocar os COUNTs por um `SUM(CASE ...)`/`GROUP BY status` — Playbook: P08

### F09 [MEDIUM] Validação ausente, duplicada ou inconsistente (AP10)
File: controllers.py:26-54, 66-90, 118-121, 148-158, 169-171, 195-201, 239-242, app.py:61-62
Description: As validações de produto são copiadas entre criar e atualizar, e a cópia de atualizar não checa tamanho do nome nem categoria (66-90 vs 26-54). `preco < 0` não confere o tipo, então uma string gera `TypeError` e 500. `login` e `atualizar_status_pedido` chamam `dados.get` sem checar se `dados` é `None` (170, 240), e o mesmo vale para `app.py:62`. Os itens do pedido não são validados (`produto_id` ausente vira `KeyError`; quantidade negativa ou zero é aceita e aumenta o estoque). `float(preco_min)` sem tratamento gera 500 (119). Não há checagem de email duplicado nem de formato.
Impact: Entrada inválida derruba a requisição com 500 ou grava dados inconsistentes, como estoque inflado por quantidade negativa.
Recommendation: Criar um módulo de validação único por entidade, usado em criar e atualizar, que devolve 400 com mensagem clara — Playbook: P10

### F10 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)
File: controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292, app.py:77-78
Description: Todas as funções repetem `except Exception as e: return jsonify({"erro": str(e)}), 500`, devolvendo a mensagem interna da exceção para o cliente. Isso aparece 16 vezes em controllers.py e mais uma em app.py.
Impact: Detalhes internos (SQL, nomes de tabelas, stack) vazam para o cliente, o código repetido se espalha por todo lado e as falhas não são registradas de forma adequada.
Recommendation: Registrar um error handler central (`@app.errorhandler`) com exceções de domínio (NotFound, ValidationError) e uma resposta 500 genérica com log — Playbook: P11

### F11 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)
File: models.py:187, 191, 193, 219, 223, 225, 257-262, controllers.py:14, 47-50, 52, 56, 64, 98, 136, 160, 242, 247, 249
Description: As faixas de desconto (`> 10000`, `* 0.1`, `> 5000`, `* 0.05`, `> 1000`, `* 0.02`) estão soltas no código. Os limites `2`/`200` do nome e as listas literais de categorias e de status também. Há nomes sem significado (`cursor2`, `cursor3`, `prod`) e o built-in `id` usado como parâmetro e variável.
Impact: As regras de negócio ficam escondidas no meio do código e são fáceis de divergir entre arquivos.
Recommendation: Criar constantes nomeadas (`CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `FAIXAS_DESCONTO`) e renomear as variáveis — Playbook: P12

### F12 [LOW] Higiene: código morto e print no lugar de logging (AP13)
File: models.py:2, database.py:2, app.py:56, 83-86, controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250, 268
Description: Há imports nunca usados (`import sqlite3` em models.py:2, `import os` em database.py:2). Eventos e erros são registrados com `print`, incluindo o email do usuário em login e cadastro (161, 179, 182). O `SELECT 1` em controllers.py:268 é redundante.
Impact: Os logs saem sem nível nem destino configurável e com dados pessoais, e o código morto atrapalha a leitura.
Recommendation: Configurar o `logging` com níveis, tirar dados pessoais das mensagens e remover os imports e o código mortos — Playbook: P13

## Deprecated APIs
Nenhuma API deprecated detectada.

| File:line | Deprecated | Modern replacement |
|---|---|---|
| — | — | — |

## Refactoring Plan (Phase 3 preview)
- Target architecture: MVC completo (o projeto é um monolito sem camadas)
- Main changes:
  - App factory com `config.py` lendo variáveis de ambiente (`SECRET_KEY`, `DEBUG`, `DATABASE_PATH`, `PORT`) e conexão por requisição via `flask.g`
  - Models por domínio (`produto`, `usuario`, `pedido`) só com SQL parametrizado; pedidos com JOIN e relatório com agregação única
  - Controllers por domínio com as regras (estoque, desconto, notificações) e validadores centralizados
  - Routes em blueprints finos, mantendo os mesmos paths e o mesmo formato `{"dados", "sucesso", ...}`
  - Senhas com hash, `senha` removida das respostas, login emitindo token assinado e decorators `login_required`/`admin_required` nas rotas sensíveis
  - Error handler central, `logging` no lugar de `print`, e remoção de `app.py`/`controllers.py`/`models.py`/`database.py` antigos (o comando continua `python app.py`)
- Endpoints to preserve: 19 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================
```
