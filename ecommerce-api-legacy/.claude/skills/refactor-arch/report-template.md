# Template do Relatório de Auditoria

Use este arquivo na **Fase 2 (Auditoria)**. O relatório deve seguir **exatamente** este formato, para que seja comparável entre projetos.

## Regras

1. **Ordenação:** CRITICAL → HIGH → MEDIUM → LOW. Dentro da mesma severidade, ordene pelo ID do anti-pattern (AP01, AP02...).
2. **Localização exata:** todo finding tem `arquivo:linha` ou `arquivo:linha_inicial-linha_final`. Vários locais são separados por vírgula. Use caminhos relativos à raiz do projeto. Confirme cada número de linha relendo o arquivo — nunca estime.
3. **Numeração:** findings numerados em sequência (`F01`, `F02`...) na ordem final.
4. **Referência ao catálogo:** cada finding cita o ID do anti-pattern (`AP01`...) e o padrão de correção do playbook (`P01`...).
5. **Contagem:** o `Summary` deve bater com o número de findings listados.
6. **Mínimo:** se encontrar menos de 5 findings, revise o código novamente contra todo o catálogo antes de concluir.
7. **Ajuste de severidade:** se mudou a severidade padrão do anti-pattern, explique em uma frase na `Description`.
8. **Idioma:** descrições em português; rótulos (`File`, `Description`...) em inglês, como no template.
9. Ao final, **pare e peça confirmação**. Não modifique nenhum arquivo nesta fase.

## Formato

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome da pasta do projeto>
Stack:   <linguagem> + <framework> <versão>
Files:   <N> analyzed | ~<total> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>
Total: <n> findings

## Findings

### F01 [CRITICAL] <nome do anti-pattern> (AP0X)
File: <arquivo>:<linhas>
Description: <o que foi encontrado, citando o trecho relevante>
Impact: <consequência concreta para segurança, manutenção ou performance>
Recommendation: <o que fazer> — Playbook: P0X

### F02 [CRITICAL] ...

### F0N [LOW] ...

## Deprecated APIs
<tabela com cada uso de API obsoleta encontrada, ou "Nenhuma API deprecated detectada.">

| File:line | Deprecated | Modern replacement |
|---|---|---|
| <arquivo>:<linha> | <API antiga> | <API moderna> |

## Refactoring Plan (Phase 3 preview)
- Target architecture: <MVC completo / reorganização parcial>
- Main changes: <3 a 6 bullets com as mudanças estruturais previstas>
- Endpoints to preserve: <N> (inventário da Fase 1)

================================
Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
================================
```

## Exemplo de finding bem escrito

```
### F02 [CRITICAL] SQL Injection / execução de SQL arbitrário (AP01)
File: repository.py:31, 57-59, 102
Description: Queries montadas por concatenação de strings com dados do usuário, ex: "SELECT * FROM members WHERE email = '" + email + "'" (linha 102).
Impact: Permite burlar o login com ' OR '1'='1 e ler ou apagar qualquer tabela.
Recommendation: Usar placeholders (?) com parâmetros em todas as queries — Playbook: P01
```

## Exemplo de finding mal escrito (não faça assim)

```
### [CRITICAL] Problemas de segurança
File: repository.py
Description: O código tem vários problemas de SQL.
```
Problemas: sem ID, sem linhas, sem referência ao catálogo, descrição vaga, sem impacto nem recomendação.