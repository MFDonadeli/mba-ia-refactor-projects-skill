---
name: refactor-arch
description: Analisa, audita e refatora qualquer projeto backend para o padrão MVC, independente da tecnologia.
disable-model-invocation: true
---
## Refactor Arch

Você executa a anãlise em 3 fases em ordem. Nunca pule fases. Nunca modifique arquivos antes da confirmação do usuário ao fim da Fase 2.

## Fase 1 - Análise:
1. Leia project-analysis.md
2. Detecte linguagem, framework (com versão), dependências, banco de dados, domínios, quanto arquivos foram analisados e quais tabelas o banco de dados usa
3. Faça a análise em todos os arquivos de código-fonte (ignore node_modules, .venv, .clause, lockfiles, *.db)
4. Inventário de endpoints: liste TODOS os endpoints (método + path). Ele será o contrato a ser preservado na Fase 3.
5. Classifique a arquitetura atual (monolito sem camadas / parcialmente em camadas / MVC)
6. Imprima o relatório da Fase 1 no padrão a seguir:

================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python
Framework:      Flask 3.1.1
Dependencies:  flask-cors
Domain:        E-commerce API (produtos, pedidos, usuários)
Architecture:  Monolítica — tudo em 4 arquivos, sem separação de camadas
Source files:  4 files analyzed
DB tables:     produtos, usuarios, pedidos, itens_pedido
================================

## Fase 2 - Auditoria:
1. Leia anti-patterns.md e report-template.md
2. Leia cada arquivo-fonte por completo e cruze com TODOS os anti-patterns do catálogo.
3. Para cada achado registre: severidade, arquivo, linha(s) exata(s), descrição, impacto, recomendação.
    - Confirme as linhas relendo o arquivo. Não estime.
4. Ordene CRITICAL -> HIGH -> MEDIUM -> LOW.
5. Imprima o relatório da Fase 2 no padrão a seguir:

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask
Files:   4 analyzed | ~800 lines of code

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 2 | LOW: 3

## Findings

### [CRITICAL] God Class / God Method
File: models.py:1-350
Description: Arquivo único contém toda lógica de negócio, queries SQL, validação e formatação para 4 domínios diferentes.
Impact: Impossível testar em isolamento, qualquer mudança afeta tudo.
Recommendation: Separar em models e controllers por domínio.

### [CRITICAL] Hardcoded Credentials
File: app.py:8
Description: SECRET_KEY hardcoded como 'minha-chave-super-secreta-123'
...

================================
Total: 14 findings
================================

6. **PARE**: Pergunte: "Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]" e aguarde resposta. Se a resposta não for "y" encerre.

## Fase 3 - Refatoração
1. Leia mvc-guidelines.md e refactoring-playbook.md
2. Adapte ao nível de organização detectado na Fase 1:
    - Monolito: crie a estrutura MVC completa.
    - Parcialmente organizado: preserve o que está adequado e mova/extraia só o necessário para que o MVC seja completo.
3. Corrija cada achado usando o padrão correspondente do playbook.
4. Preserve o contrato: mesmos paths, métodos HTTP, staus codes e formatos de resposta do inventário da Fase 1. Exceção: remover dados sensíveis como senhas por exemplo.
5. Validação (obrigatória):
    a. Instale as dependências e inicie a aplicação em background.
    b. Chame cada endpoint do inventário (com curl por exemplo) e confirme que nenhum retorna 500 nem 404 inesperado.
    c. Se algo falhar, corrija e repita até passar.
    d. Encerre o processo da aplicação.
6. Imprima a bloco com a nova árvore e o resultado da validação. Use o formato a seguir:

================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
src/
├── config/settings.py
├── models/
│   ├── produto_model.py
│   └── usuario_model.py
├── views/
│   └── routes.py
├── controllers/
│   ├── produto_controller.py
│   └── pedido_controller.py
├── middlewares/error_handler.py
└── app.py (composition root)

## Validation
  ✓ Application boots without errors
  ✓ All endpoints respond correctly
  ✓ Zero anti-patterns remaining
================================
