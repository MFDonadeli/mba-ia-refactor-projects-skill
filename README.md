# Refatoração Arquitetural Automatizada com a Skill `refactor-arch`

Este repositório contém a skill **`refactor-arch`** para o Claude Code e o resultado da sua execução em três projetos legados com stacks diferentes. A skill analisa a codebase, audita anti-patterns por severidade, pede confirmação e refatora o projeto para o padrão **MVC**, validando que a aplicação continua funcionando.

| Projeto | Stack | Domínio |
|---|---|---|
| `code-smells-project/` | Python + Flask | API de e-commerce |
| `ecommerce-api-legacy/` | Node.js + Express | LMS com checkout de cursos |
| `task-manager-api/` | Python + Flask + SQLAlchemy | Gerenciador de tarefas |

Estrutura da entrega:

```
.
├── README.md
├── code-smells-project/      # código refatorado + .claude/skills/refactor-arch/
├── ecommerce-api-legacy/     # código refatorado + .claude/skills/refactor-arch/
├── task-manager-api/         # código refatorado + .claude/skills/refactor-arch/
└── reports/
    ├── audit-project-1.md    # saída da Fase 2 — projeto 1
    ├── audit-project-2.md    # saída da Fase 2 — projeto 2
    ├── audit-project-3.md    # saída da Fase 2 — projeto 3
    ├── analysis-project-*.md # saída da Fase 1 de cada projeto
    └── validation-project-*.log  # aplicações rodando após a refatoração
```

---

## A) Análise Manual

Antes de construir a skill, os três projetos foram lidos manualmente. Os achados abaixo serviram de insumo para o catálogo de anti-patterns e de gabarito para avaliar a Fase 2.

### Projeto 1 — code-smells-project (Python/Flask)

| Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|
| CRITICAL | Rota `/admin/query` executa o SQL recebido no body | app.py:59-78 | Qualquer cliente lê ou apaga o banco inteiro, sem autenticação |
| CRITICAL | SQL Injection por concatenação de strings, inclusive no login | models.py:28, 49, 58-60, 110, 291 | `' OR '1'='1` faz login sem senha |
| CRITICAL | `SECRET_KEY` hardcoded e `DEBUG=True` | app.py:7-8, 88 | A chave vaza no git; o debugger do Werkzeug permite execução remota de código |
| CRITICAL | Senhas em texto puro e devolvidas na API | database.py:76-78; models.py:83, 99 | `GET /usuarios` expõe a senha de todos |
| HIGH | `/admin/reset-db` apaga tudo sem autenticação | app.py:47-57 | Uma requisição destrói todos os dados |
| HIGH | Conexão global mutável com `check_same_thread=False` | database.py:4-10 | Estado compartilhado entre threads, sem injeção de dependência |
| MEDIUM | Query N+1: `SELECT` dentro de loops aninhados | models.py:187-193, 219-225 | 1 + N + N×M queries onde um JOIN resolveria |
| MEDIUM | Validação de produto duplicada e inconsistente (só a criação valida categoria) | controllers.py:24-62 vs 64-96 | A atualização grava dados que a criação rejeitaria |
| LOW | Faixas de desconto como magic numbers (`10000`, `5000`, `1000`) | models.py:257-262 | Regra de negócio escondida no código |
| LOW | Parâmetro `id` sobrescreve o built-in do Python | models.py:24; controllers.py:56 | Confunde a leitura e pode causar bugs sutis |

### Projeto 2 — ecommerce-api-legacy (Node.js/Express)

| Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|
| CRITICAL | Número completo do cartão **e** a chave do gateway no log | src/AppManager.js:45 | Viola PCI-DSS; quem acessa os logs vê cartões e a chave de produção |
| CRITICAL | Credenciais hardcoded (`dbPass`, `pk_live_...`) | src/utils.js:3-4 | Chave *live* de pagamento commitada |
| CRITICAL | God Class `AppManager` (banco, rotas e regras) | src/AppManager.js:4-139 | Nada é testável isoladamente |
| HIGH | Hash de senha caseiro (`badCrypto`, base64 truncado) e senha padrão `"123456"` | src/utils.js:17-23; src/AppManager.js:68 | Base64 é reversível; contas sem senha ficam com senha conhecida |
| HIGH | Estado global mutável (`globalCache`) | src/utils.js:9, 12-15 | Cache sem limite compartilhado entre requisições |
| MEDIUM | Query N+1 no relatório financeiro | src/AppManager.js:89-106 | 2 queries por matrícula, por curso |
| MEDIUM | `card` sem validação de tipo antes de `.startsWith()` | src/AppManager.js:35, 46 | Um `card` numérico lança TypeError dentro de callback e derruba o processo |
| MEDIUM | DELETE de usuário deixa matrículas e pagamentos órfãos | src/AppManager.js:131-137 | Perda de integridade referencial |
| LOW | Nomes pouco claros (`u`, `e`, `p`, `cid`, `cc`) | src/AppManager.js:29-33 | Dificulta a leitura |
| LOW | `totalRevenue` importado e nunca usado | src/AppManager.js:2 | Código morto |

### Projeto 3 — task-manager-api (Python/Flask)

| Severidade | Problema | Arquivo:linha | Justificativa |
|---|---|---|---|
| CRITICAL | `PUT /users/<id>` altera senha e `role` de qualquer conta sem autenticação | routes/user_routes.py:92-132 | Qualquer pessoa se promove a admin |
| CRITICAL | Senha com MD5 sem salt, e o hash é devolvido em `to_dict()` | models/user.py:21, 29-32 | Hashes expostos e quebráveis por rainbow table |
| CRITICAL | `SECRET_KEY` e senha SMTP hardcoded | app.py:13; services/notification_service.py:9-10 | Segredos no repositório |
| HIGH | Token falso (`'fake-jwt-token-' + id`) | routes/user_routes.py:210 | Token previsível que não autentica nada |
| MEDIUM | Query N+1 no relatório | routes/report_routes.py:53-56 | Uma query por usuário |
| MEDIUM | Lógica de `Task.is_overdue()` reimplementada nas rotas | routes/task_routes.py:31, 72; routes/user_routes.py:171-180; routes/report_routes.py:34-36 | A regra pode divergir entre endpoints |
| MEDIUM | APIs deprecated: `datetime.utcnow()` e `Query.get()` | models/task.py:15-16, 52; routes/user_routes.py:29, 94 | Warnings hoje, quebra em versões futuras |
| LOW | Variáveis `p1`…`p5` | routes/report_routes.py:24-28 | Nomes sem significado |
| LOW | `os`, `sys` e `json` importados sem uso | app.py:7 | Código morto |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                        # o "prompt": fluxo das 3 fases e regras de saída
└── references/
    ├── project-analysis.md         # heurísticas de detecção de stack, domínio, arquitetura e endpoints
    ├── anti-patterns.md            # catálogo AP01–AP13 com sinais de detecção e severidade
    ├── report-template.md          # formato exato do relatório da Fase 2
    ├── mvc-guidelines.md           # camadas, árvore alvo, regras obrigatórias e checklist
    └── refactoring-playbook.md     # padrões P01–P13 com "o que fazer", exemplos antes/depois e critério de conclusão
```

| Área de conhecimento exigida | Arquivo |
|---|---|
| Análise de projeto | `project-analysis.md` |
| Catálogo de anti-patterns | `anti-patterns.md` |
| Template de relatório | `report-template.md` |
| Guidelines de arquitetura | `mvc-guidelines.md` |
| Playbook de refatoração | `refactoring-playbook.md` |

### Decisões de design

- **`SKILL.md` diz o que fazer; as referências guardam o conhecimento.** O `SKILL.md` descreve o fluxo e aponta para a seção de referência que define cada formato ou regra. Nenhum formato é repetido em dois lugares, para o modelo não receber instruções conflitantes.
- **`disable-model-invocation: true`.** A skill reescreve o projeto inteiro, então só roda quando chamada explicitamente com `/refactor-arch`.
- **Inventário de endpoints na Fase 1.** A lista de método + path é o contrato que a Fase 3 precisa preservar, o que torna a validação objetiva.
- **Pausa obrigatória.** A Fase 2 termina com a pergunta `[y/n]` e nenhum arquivo é alterado antes da resposta.
- **Linha de base antes de refatorar.** A Fase 3 sobe a aplicação original, registra status e formato de cada endpoint e compara com a versão refatorada.
- **Rastreabilidade.** Cada finding cita o anti-pattern (`APxx`) e o padrão de correção (`Pxx`); a numeração é a mesma nos dois arquivos.
- **Critério de conclusão por padrão.** Cada padrão do playbook termina com uma condição verificável, usada pelo modelo para decidir quando a correção está completa.

### Catálogo de anti-patterns

| ID | Anti-pattern | Severidade | Por que entrou |
|---|---|---|---|
| AP01 | SQL Injection / execução de SQL arbitrário | CRITICAL | Projeto 1 inteiro monta SQL por concatenação |
| AP02 | Segredos hardcoded ou expostos (inclui dados sensíveis em log e `DEBUG=True`) | CRITICAL | Aparece nos 3 projetos |
| AP03 | Senha insegura (texto puro, hash fraco, exposta na resposta) | CRITICAL | Aparece nos 3 projetos |
| AP04 | Endpoint sensível sem autenticação/autorização | CRITICAL | Aparece nos 3 projetos |
| AP05 | God Class / God File | CRITICAL | Projetos 1 e 2 |
| AP06 | Regra de negócio na camada de rotas | HIGH | Principal problema do Projeto 3 |
| AP07 | Estado global mutável / acoplamento sem DI | HIGH | Projetos 1 e 2 |
| AP08 | Query N+1 | MEDIUM | Aparece nos 3 projetos |
| AP09 | **API deprecated** (tabela obsoleto → moderno para Python, SQLAlchemy, Flask, Node e Express) | MEDIUM | Requisito do desafio; presente no Projeto 3 |
| AP10 | Validação ausente, duplicada ou inconsistente | MEDIUM | Aparece nos 3 projetos |
| AP11 | Tratamento de erro genérico, disperso ou ignorado | MEDIUM | Aparece nos 3 projetos |
| AP12 | Magic numbers e nomes ruins | LOW | Aparece nos 3 projetos |
| AP13 | Código morto e `print`/`console.log` no lugar de logging | LOW | Aparece nos 3 projetos |

Cada item tem: severidade padrão, sinais de detecção concretos (verificáveis por busca ou leitura de uma função), exemplos em Python e JavaScript, impacto e o padrão de correção. A severidade pode subir ou descer **um nível** quando o impacto concreto justificar, com o motivo escrito no finding.

### Como a skill foi mantida agnóstica de tecnologia

1. **Regras genéricas.** Os sinais de detecção descrevem o padrão ("chamada ao banco dentro de um loop que percorre o resultado de outra query"), não uma sintaxe.
2. **Exemplos em mais de uma stack e em domínio neutro.** Os exemplos usam Python/Flask e Node.js/Express num domínio fictício de biblioteca (livros, membros, empréstimos), que não aparece em nenhum dos projetos-alvo. Isso evita que o modelo associe um anti-pattern a uma sintaxe ou copie nomes dos exemplos.
3. **Heurísticas de detecção multi-stack.** `project-analysis.md` traz tabelas de detecção de linguagem, framework, banco e rotas para várias stacks, e o formato de saída é o mesmo para todas.
4. **Estratégia adaptativa.** A Fase 3 cria a estrutura MVC completa em monolitos e faz reorganização parcial em projetos já organizados. A classificação não se baseia no nome dos arquivos: um `models.py` que concentra todos os domínios continua sendo monolito.
5. **Contrato e comando preservados.** Paths, métodos, status, formato de resposta e o comando de execução (`python app.py`, `npm start`) são mantidos; mudanças intencionais ficam listadas em "Contract changes".
6. **Cópias idênticas.** A mesma pasta `.claude/skills/refactor-arch/` está nos três projetos, conferida com `diff -r`.

### Desafios encontrados e como foram resolvidos

| # | Desafio | Solução |
|---|---|---|
| 1 | `Unknown command: /refactor-arch`: o arquivo estava salvo como `SKILLmd` e as referências fora de `references/` | Corrigido o nome e a estrutura; caminhos no `SKILL.md` apontam para `references/` |
| 2 | Os primeiros exemplos vinham dos próprios projetos-alvo (`AppManager`, `produtos`), acoplando a skill | Todos os exemplos reescritos num domínio neutro, com aviso "ilustrativos, não copie nomes" |
| 3 | O `SKILL.md` repetia os formatos de saída com dados do Projeto 1 e contradizia o template | O `SKILL.md` passou a apontar para a referência de cada formato (fonte única) |
| 4 | Experimento: playbook só com texto, sem código. No Projeto 1 a qualidade se manteve | Os exemplos voltaram (requisito do desafio e menor risco em Node); o texto novo foi mantido e cada padrão ganhou "critério de conclusão" |
| 5 | A autenticação variava entre execuções: uma subiu sem usuários de teste, outra bloqueou o reset até para admin (`ALLOW_DB_RESET`) | Regra 6 do `mvc-guidelines.md` com tabela de acesso por tipo de endpoint e regras complementares: sem travas extras, contas de teste mantidas, `ADMIN_TOKEN` para projetos sem login |
| 6 | Um monolito com arquivos `models.py`/`controllers.py` foi classificado como "parcialmente em camadas" | Critério explícito: o nome dos arquivos não define camadas |
| 7 | O bloco da Fase 1 sumia: o Claude Code resume o texto escrito entre chamadas de ferramenta | Regra de saída: ler tudo primeiro e imprimir os blocos das Fases 1 e 2 juntos na mensagem final |
| 8 | Conflito entre o AP02 ("não logar segredos") e a regra 6 ("exibir o token gerado no boot") | Exceção explícita no AP02 para o token de desenvolvimento |
| 9 | A porta 5000 é ocupada pelo AirPlay no macOS | A skill usa outra porta livre na validação e registra isso no resumo |
| 10 | Execuções feitas sobre cópias já refatoradas | Procedimento de restauração do código original antes de cada execução; nessas execuções a skill reconheceu o código como "MVC adequado" e fez só correções pontuais, o que confirmou a estratégia adaptativa |

---

## C) Resultados

### Resumo das auditorias

| Projeto | Stack | Arquitetura detectada | CRITICAL | HIGH | MEDIUM | LOW | Total | Deprecated |
|---|---|---|---|---|---|---|---|---|
| code-smells-project | Python/Flask 3.1.1 | Monolito sem camadas | 5 | 2 | 3 | 2 | **12** | Nenhuma |
| ecommerce-api-legacy | Node.js/Express 4.18 | Monolito sem camadas | 4 | 3 | 2 | 2 | **11** | Nenhuma |
| task-manager-api | Python/Flask 3.0.0 | Parcialmente em camadas | 3 | 3 | 4 | 2 | **12** | `Query.get()`, `datetime.utcnow()` |

Cobertura da análise manual pela Fase 2:

| Projeto | Achados manuais encontrados pela skill |
|---|---|
| code-smells-project | 5/5 — `/admin/query` e SQL Injection (F01), N+1 (F08), validação duplicada (F09), magic numbers e `id` (F11) |
| ecommerce-api-legacy | 5/5 — cartão no log (F01), `card` sem tipo (F07), N+1 (F08), nomes ruins (F10), `totalRevenue` (F11) |
| task-manager-api | 5/5 — `PUT /users` sem autenticação (F03), `is_overdue` duplicado (F05), N+1 (F07), `p1..p5` (F11), imports sem uso (F12) |

A skill também encontrou problemas que não estavam na análise manual, como a `SECRET_KEY` devolvida pelo `/health` e quantidades negativas que aumentavam o estoque (Projeto 1), e a falta de transação no checkout (Projeto 2).

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md).

### Antes e depois

| Projeto | Antes | Depois |
|---|---|---|
| code-smells-project | 4 arquivos planos, monolito | `src/` com config, models, controllers, views, validators, middlewares, services |
| ecommerce-api-legacy | `AppManager.js` (God Class) + `utils.js` | `src/` com config, database, models, controllers, routes, middlewares, validators, services, utils |
| task-manager-api | `models/`, `routes/`, `services/`, `utils/`, com a regra de negócio nas rotas | `src/` com controllers novos, validators, middlewares, config e rotas finas |

### Checklist de validação

| Item | Projeto 1 | Projeto 2 | Projeto 3 |
|---|---|---|---|
| **Fase 1** — Linguagem detectada corretamente | ✓ | ✓ | ✓ |
| Framework detectado corretamente | ✓ | ✓ | ✓ |
| Domínio descrito corretamente | ✓ | ✓ | ✓ |
| Número de arquivos condiz com a realidade | ✓ (4) | ✓ (3) | ✓ (15) |
| **Fase 2** — Relatório segue o template | ✓ | ✓ | ✓ |
| Cada finding tem arquivo e linhas exatos | ✓ | ✓ | ✓ |
| Findings ordenados por severidade | ✓ | ✓ | ✓ |
| Mínimo de 5 findings | ✓ (12) | ✓ (11) | ✓ (12) |
| Detecção de APIs deprecated (se aplicável) | ✓ (não se aplica) | ✓ (não se aplica) | ✓ |
| Pausa e pede confirmação antes da Fase 3 | ✓ | ✓ | ✓ |
| **Fase 3** — Estrutura de diretórios segue MVC | ✓ | ✓ | ✓ |
| Configuração extraída para módulo de config | ✓ | ✓ | ✓ |
| Models criados para abstrair dados | ✓ | ✓ | ✓ |
| Views/Routes separadas | ✓ | ✓ | ✓ |
| Controllers concentram o fluxo | ✓ | ✓ | ✓ |
| Error handling centralizado | ✓ | ✓ | ✓ |
| Entry point claro | ✓ `python app.py` | ✓ `npm start` | ✓ `python app.py` |
| Aplicação inicia sem erros | ✓ | ✓ | ✓ |
| Endpoints originais respondem corretamente | ✓ 18/19 (`/admin/query` removido de propósito) | ✓ 3/3 | ✓ 22/22 |

### Aplicações rodando após a refatoração

Logs das chamadas aos endpoints após a refatoração: [`reports/validation-project-1.log`](reports/validation-project-1.log), [`reports/validation-project-2.log`](reports/validation-project-2.log), [`reports/validation-project-3.log`](reports/validation-project-3.log).

### Mudanças intencionais de contrato

Em todos os projetos a skill aplicou a mesma política de segurança, definida na regra 6 do `mvc-guidelines.md`:

- endpoints sensíveis passaram a exigir `Authorization: Bearer <token>` (401 sem token, 403 sem permissão);
- senhas e hashes saíram das respostas e passaram a ser gravados com hash seguro (scrypt);
- a execução de SQL enviado pelo cliente (`POST /admin/query`, Projeto 1) foi removida;
- entradas inválidas que antes geravam 500 passaram a responder 400.

Cada relatório da Fase 3 lista essas mudanças na seção "Contract changes", e o README de cada projeto explica como obter o token.

### Comportamento da skill em stacks diferentes

- **Mesmo catálogo, soluções idiomáticas.** Em Python a conexão passou a ser por requisição (`flask.g`); em Node o acesso ao banco foi promisificado, com fila de transações para a conexão única do SQLite. Em ambos, hash com a biblioteca nativa (`werkzeug.security` e `crypto.scrypt`), sem dependências novas.
- **Projeto sem login.** No Projeto 2 a skill aplicou a regra de `ADMIN_TOKEN` (variável de ambiente ou token gerado no boot) em vez de inventar um login.
- **Projeto parcialmente organizado.** No Projeto 3 a classificação foi "parcialmente em camadas", os models SQLAlchemy foram preservados e o foco foi extrair controllers, validação e autenticação. A estrutura final foi movida para `src/` para seguir o mesmo padrão dos outros projetos.
- **APIs deprecated** só apareceram no Projeto 3 (`Query.get()`, `datetime.utcnow()`), com a tabela de substituições preenchida; nos outros a seção registra "Nenhuma API deprecated detectada".
- **Consistência entre execuções.** O Projeto 2 foi executado mais de uma vez e chegou aos mesmos 11 findings e à mesma estrutura. A variação observada foi de agrupamento (dois findings unidos em um) e de achados extras ocasionais.
- **Código já refatorado.** Quando a skill rodou sobre código já refatorado, classificou a arquitetura como "MVC adequado", encontrou problemas mais sutis e fez só correções pontuais.

---

## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) instalado e autenticado
- Python 3.10+ (Projetos 1 e 3)
- Node.js 18+ e npm (Projeto 2)
- Git

### Executar a skill

A skill está em `.claude/skills/refactor-arch/` dentro de cada projeto e é invocada pelo comando `/refactor-arch`.

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch"

# Projeto 2
cd ../ecommerce-api-legacy
npm install
claude "/refactor-arch"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch"
```

Fluxo de cada execução:

1. **Fase 1** e **Fase 2** são impressas juntas: resumo do projeto e relatório de auditoria.
2. A skill pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Nenhum arquivo é alterado antes da resposta.
3. Com `y`, a **Fase 3** registra a linha de base, refatora, valida e imprime o resumo.

Para executar novamente sobre o código original, restaure o projeto a partir do commit do repositório base:

```bash
git checkout <commit-original> -- <projeto>
```

### Validar a refatoração

> No macOS, a porta 5000 costuma estar ocupada pelo AirPlay Receiver. Use `PORT=5001`.

**Projeto 1 — code-smells-project**

```bash
cd code-smells-project
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PORT=5001 python app.py
```
```bash
curl -s localhost:5001/health
curl -s localhost:5001/produtos
curl -s localhost:5001/usuarios                    # 401 (rota protegida)
TOKEN=$(curl -s -X POST localhost:5001/login -H 'Content-Type: application/json' \
  -d '{"email":"admin@loja.com","senha":"admin123"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["dados"]["token"])')
curl -s localhost:5001/usuarios -H "Authorization: Bearer $TOKEN"   # 200, sem senha
```

**Projeto 2 — ecommerce-api-legacy**

```bash
cd ecommerce-api-legacy
npm install
ADMIN_TOKEN=meu-token npm start
```
```bash
curl -s -X POST localhost:3000/api/checkout -H 'Content-Type: application/json' \
  -d '{"usr":"Ana","eml":"ana@teste.com","pwd":"senha1","c_id":1,"card":"4111111111111111"}'
curl -s localhost:3000/api/admin/financial-report                                       # 401
curl -s localhost:3000/api/admin/financial-report -H 'Authorization: Bearer meu-token'  # 200
```

**Projeto 3 — task-manager-api**

```bash
cd task-manager-api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PORT=5001 python app.py          # cria e popula o banco automaticamente
```
```bash
curl -s localhost:5001/health
curl -s localhost:5001/tasks                       # 401 (rota protegida)
TOKEN=$(curl -s -X POST localhost:5001/login -H 'Content-Type: application/json' \
  -d '{"email":"joao@email.com","password":"1234"}' \
  | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')
curl -s localhost:5001/tasks -H "Authorization: Bearer $TOKEN"      # 200
```

Variáveis de ambiente de cada projeto estão documentadas no respectivo `.env.example` e `README.md`.