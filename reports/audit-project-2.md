# Audit Report — ecommerce-api-legacy

```text
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-15

## Summary
CRITICAL: 4 | HIGH: 3 | MEDIUM: 2 | LOW: 2
Total: 11 findings

## Findings

### F01 [CRITICAL] Segredos hardcoded ou expostos (AP02)
File: src/utils.js:2-4, src/AppManager.js:45
Description: Há credenciais literais no código: `dbPass: "senha_super_secreta_prod_123"`, `dbUser: "admin_master"` e `paymentGatewayKey: "pk_live_1234567890abcdef"`. Além disso, a linha 45 grava no log o número completo do cartão e a chave do gateway: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)`.
Impact: Quem tiver acesso ao repositório ou aos logs obtém a chave de produção do gateway e os números de cartão dos clientes. Isso também viola o PCI-DSS.
Recommendation: Carregar a configuração de variáveis de ambiente com um módulo `config` central e não registrar cartão nem chave em log — Playbook: P02

### F02 [CRITICAL] Senha insegura (AP03)
File: src/utils.js:17-23, src/AppManager.js:18, 68
Description: `badCrypto` é um "hash" caseiro que só repete os 2 primeiros caracteres do base64 da senha e corta o resultado em 10 caracteres: senhas com o mesmo prefixo geram o mesmo valor, e é reversível. O seed grava a senha `'123'` em texto puro (linha 18), e o checkout usa a senha padrão fixa `"123456"` quando `pwd` não é enviado (linha 68).
Impact: As senhas podem ser recuperadas ou colidem trivialmente, e contas criadas sem senha ficam com uma senha conhecida.
Recommendation: Usar um hash seguro com salt (`crypto.scrypt`), remover a senha padrão e não gravar senha em texto puro no seed — Playbook: P03

### F03 [CRITICAL] Endpoint sensível sem autenticação/autorização (AP04)
File: src/AppManager.js:80, 131
Description: `GET /api/admin/financial-report` expõe a receita e a lista de alunos, e `DELETE /api/users/:id` apaga qualquer usuário. Nenhum dos dois tem middleware nem checagem de identidade ou papel.
Impact: Qualquer pessoa na rede pode ler dados financeiros e pessoais ou apagar usuários.
Recommendation: Criar um middleware de autenticação por token (Bearer, vindo de variável de ambiente) e aplicá-lo às rotas admin e de exclusão — Playbook: P04

### F04 [CRITICAL] God Class / God File (AP05)
File: src/AppManager.js:4-139
Description: A classe `AppManager` cria a conexão (linha 7), define o schema e as seeds (linhas 10-23), registra todas as rotas (linhas 25-138), aplica regras de pagamento e matrícula, valida a entrada e formata as respostas. Ela cobre os domínios checkout, relatórios e usuários.
Impact: Nada pode ser testado isoladamente, e qualquer mudança mexe no arquivo inteiro.
Recommendation: Dividir em config/, database/, models/ (um por entidade), controllers/, routes/ e middlewares/ — Playbook: P05

### F05 [HIGH] Regra de negócio na camada de rotas (AP06)
File: src/AppManager.js:28-78, 80-129, 131-137
Description: O handler de checkout tem cerca de 50 linhas com 5 callbacks aninhados. Ele cria o usuário, decide a aprovação do pagamento (`cc.startsWith("4") ? "PAID" : "DENIED"`, linha 46) e grava matrícula, pagamento e auditoria sem transação. O relatório calcula a receita dentro do handler (linhas 108-110). O DELETE remove o usuário e deixa matrículas e pagamentos órfãos, e a própria resposta admite isso (linha 135).
Impact: As regras não são reutilizáveis nem testáveis sem HTTP. Uma falha no meio do checkout deixa matrícula sem pagamento.
Recommendation: Extrair as regras para controllers/serviços (checkout em transação, exclusão em cascata) e deixar as rotas finas — Playbook: P06

### F06 [HIGH] Estado global mutável / acoplamento sem injeção de dependência (AP07)
File: src/utils.js:9-15, 25, src/AppManager.js:7, src/app.js:8-9
Description: `globalCache` e `totalRevenue` são variáveis de módulo exportadas, e `logAndCache` muta `globalCache` a cada checkout. `AppManager` instancia o próprio banco (`new sqlite3.Database(':memory:')`) em vez de recebê-lo.
Impact: O estado é compartilhado entre requisições, o cache cresce sem limite e não dá para injetar um banco de teste.
Recommendation: Criar um composition root em app.js que monta a conexão e a injeta em models e controllers, e remover o cache global — Playbook: P07

### F07 [HIGH] Validação ausente, duplicada ou inconsistente (AP10)
File: src/AppManager.js:29-35, 46, 132
Description: Os campos do body só são checados quanto à presença (linha 35), sem tipo nem formato. Se `card` chegar como número, `cc.startsWith` (linha 46) lança uma exceção dentro do callback do sqlite. Também não há validação de e-mail, de `c_id` ou do `:id` do DELETE. A severidade subiu de MEDIUM para HIGH porque essa exceção fica sem tratamento e derruba o processo inteiro.
Impact: Uma única requisição malformada derruba a API para todos os clientes, e dados inválidos entram no banco.
Recommendation: Criar uma camada de validação centralizada (validators/) chamada antes do controller e que devolva 400 — Playbook: P10

### F08 [MEDIUM] Query N+1 (AP08)
File: src/AppManager.js:83-106
Description: O relatório busca todos os cursos, depois roda uma query de matrículas por curso (linha 92) e duas queries por matrícula, de usuário (linha 104) e de pagamento (linha 106). Isso dá 1 + C + 2·E queries com contadores manuais de callbacks pendentes.
Impact: O número de queries cresce com o número de matrículas, e a lógica de contadores é frágil: um erro deixa a resposta pendurada.
Recommendation: Usar uma única query com LEFT JOIN entre courses, enrollments, users e payments e agregar em memória — Playbook: P08

### F09 [MEDIUM] Tratamento de erro genérico, disperso ou ignorado (AP11)
File: src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 92-93, 104, 106, 133-135
Description: Cada callback trata o erro do seu jeito, com respostas em texto puro (`"Erro DB"`, `"Erro Pagamento"`). Na linha 38, um erro de banco é confundido com 404. Nas linhas 57, 92, 104, 106 e 133, `err` é ignorado: se a query da linha 92 falhar, `enrollments.length` lança TypeError. O DELETE responde sucesso mesmo com erro ou id inexistente. Não existe error handler central.
Impact: As falhas ficam escondidas ou derrubam o processo, e as respostas de erro são inconsistentes.
Recommendation: Promisificar o acesso ao banco, propagar erros com `next(err)` e usar um middleware de erro central — Playbook: P11

### F10 [LOW] Legibilidade: magic numbers e nomes ruins (AP12)
File: src/AppManager.js:29-33, 46, 108, 132, src/utils.js:19
Description: As variáveis têm uma ou duas letras (`u`, `e`, `p`, `cid`, `cc`). A aprovação depende da string literal `"4"`, e os status `'PAID'`/`'DENIED'` são literais espalhados. O loop usa o número mágico `10000`.
Impact: A regra de aprovação e os status ficam escondidos e duplicados no código.
Recommendation: Criar constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) e nomes descritivos, mantendo os nomes de campo do contrato (`usr`, `eml`...) — Playbook: P12

### F11 [LOW] Higiene: código morto e console.log no lugar de logging (AP13)
File: src/app.js:13, src/utils.js:5, 10, 13, 25, src/AppManager.js:2, 45
Description: `console.log` é usado como log da aplicação (app.js:13, utils.js:13, AppManager.js:45). `totalRevenue` é importado sem uso (AppManager.js:2). `dbUser`, `dbPass`, `smtpUser` e o export de `globalCache` nunca são usados.
Impact: Há ruído na leitura, e os logs não têm nível nem destino configurável.
Recommendation: Criar um logger simples com níveis e remover o código morto — Playbook: P13

## Deprecated APIs
Nenhuma API deprecated detectada.

## Refactoring Plan (Phase 3 preview)
- Target architecture: MVC completo (o projeto é um monolito sem camadas)
- Main changes:
  - `src/config/` com env vars (porta, chave do gateway, token admin) e `src/database/` com a conexão injetada, schema e seed
  - `src/models/` (User, Course, Enrollment, Payment, AuditLog) com queries parametrizadas e promisificadas, e relatório com JOIN
  - `src/controllers/` (checkout em transação, relatório, exclusão de usuário em cascata) e `src/routes/` finas
  - `src/middlewares/` (autenticação Bearer para admin/delete, validação e error handler central) e `src/utils/` (hash scrypt, logger)
  - Remoção de `AppManager.js` e `utils.js`; `npm start` e porta 3000 mantidos
- Endpoints to preserve: 3 (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================
```
