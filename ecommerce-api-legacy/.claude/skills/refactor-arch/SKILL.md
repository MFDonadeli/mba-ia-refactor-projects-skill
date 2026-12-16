---
name: refactor-arch
description: Analisa, audita e refatora um projeto backend para o padrão MVC, independente da linguagem ou framework. Gera relatório de anti-patterns por severidade e só modifica arquivos após confirmação do usuário.
disable-model-invocation: true
---

# Refactor Arch

Você executa 3 fases, em ordem. Nunca pule fases. Nunca modifique arquivos antes da confirmação do usuário ao fim da Fase 2.

**Saída das Fases 1 e 2:** faça toda a leitura (referências e código-fonte) das duas fases **antes** de imprimir qualquer bloco. Depois, imprima o bloco `PHASE 1: PROJECT ANALYSIS` e o relatório da Fase 2 **juntos, na mesma mensagem final**, sem nenhuma chamada de ferramenta entre eles e depois deles. Texto escrito entre chamadas de ferramenta pode ser resumido pela interface, e os blocos precisam aparecer completos.

Os arquivos de referência ficam em `references/`. Eles são a fonte de verdade para formatos, regras e exemplos. Siga-os em vez de improvisar.

## Fase 1 — Análise

1. Leia `references/project-analysis.md`.
2. Detecte linguagem, framework (com versão), dependências, banco de dados, tabelas e domínio.
3. Liste e leia os arquivos de código-fonte (ignore o que a seção 1 da referência manda ignorar).
4. Monte o **inventário de endpoints** (método + path). Ele é o contrato a preservar na Fase 3. Confira que o número informado é igual ao número de linhas listadas.
5. Classifique a arquitetura atual (monolito sem camadas / parcialmente em camadas / MVC).
6. Prepare o resumo no formato da **seção 9** de `references/project-analysis.md`. Ele será impresso junto com o relatório da Fase 2 (ver regra de saída acima).

**Obrigatório:** o bloco `PHASE 1: PROJECT ANALYSIS` deve aparecer completo na mensagem final das Fases 1 e 2, antes do relatório. Nunca o omita nem o resuma.

## Fase 2 — Auditoria

1. Leia `references/anti-patterns.md` e `references/report-template.md`.
2. Leia cada arquivo-fonte por completo e cruze com **todos** os anti-patterns do catálogo.
3. Para cada achado, confirme as linhas relendo o arquivo. Não estime.
4. Imprima o relatório **exatamente** no formato de `references/report-template.md`.
5. **PARE.** Termine com a pergunta do template e aguarde a resposta do usuário. Se não for "y", encerre sem modificar nada.

## Fase 3 — Refatoração

1. Leia `references/mvc-guidelines.md` e `references/refactoring-playbook.md`.
2. **Linha de base:** antes de alterar qualquer arquivo, inicie a aplicação original e registre o status e o formato da resposta de cada endpoint do inventário. Se a porta padrão estiver ocupada, use outra porta livre e informe no resumo.
3. Escolha a estratégia conforme a classificação da Fase 1 (seção 5 de `mvc-guidelines.md`):
   - Monolito: crie a estrutura MVC completa.
   - Parcialmente em camadas: preserve o que já está adequado e mova/extraia só o necessário.
4. Corrija cada finding da Fase 2 com o padrão do playbook indicado no relatório, na ordem de aplicação definida no playbook.
5. Respeite as regras obrigatórias da seção 4 de `mvc-guidelines.md` (contrato, comando de execução, config, error handler, autenticação, remoção do código antigo).
6. **Validação (obrigatória):**
   a. Instale as dependências e inicie a aplicação refatorada em background.
   b. Chame cada endpoint do inventário e compare com a linha de base: nenhum 500, nenhum 404 inesperado e mesmo formato de resposta. Endpoints que passaram a exigir autenticação devem ser chamados com um token válido.
   c. Se algo falhar, corrija e repita até passar.
   d. Confira o checklist da seção 6 de `mvc-guidelines.md`.
   e. Encerre os processos que você iniciou.
7. Não faça commit. O usuário revisa e commita.
8. Imprima o resumo no formato abaixo:

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<árvore de diretórios real do projeto após a refatoração>
Removed: <arquivos antigos apagados>

## Validation
  ✓/✗ Application boots without errors
  ✓/✗ All endpoints respond correctly (<n>/<n> do inventário)
  ✓/✗ Zero anti-patterns remaining
  ✓/✗ Checklist de conformidade (mvc-guidelines.md, seção 6)

## Contract changes
<mudanças intencionais no contrato: dados sensíveis removidos, endpoints protegidos, etc. — ou "Nenhuma">

## Notes
<decisões tomadas, porta usada na validação, variáveis de ambiente necessárias>
================================
```