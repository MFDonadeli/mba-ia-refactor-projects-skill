# Guidelines de Arquitetura — Padrão MVC Alvo

Use este arquivo na **Fase 3 (Refatoração)**. Ele define a estrutura final e a responsabilidade de cada camada.

## 1. Camadas e responsabilidades

Em uma API, a **View** é a camada que expõe a aplicação ao mundo: rotas HTTP e a forma da resposta (JSON). Não há templates HTML.

| Camada | Responsabilidade | Pode | Não pode |
|---|---|---|---|
| **Config** | Ler configuração do ambiente | Ler variáveis de ambiente com valores padrão seguros para desenvolvimento | Conter segredos reais hardcoded |
| **Models** | Representar entidades e acessar dados | Definir schema/entidade; executar queries parametrizadas; converter registro → dicionário sem campos sensíveis | Conhecer `request`/`response`; conter regra de negócio de fluxo; definir rotas |
| **Views / Routes** | Mapear método + path → controller | Registrar rotas; extrair parâmetros da requisição; chamar o controller; devolver a resposta HTTP | Acessar o banco; conter regra de negócio; ter `try/except` repetido |
| **Controllers** | Orquestrar o fluxo da aplicação | Validar entrada (via validators); aplicar regras de negócio; chamar models; decidir status de resposta; lançar erros de domínio | Montar SQL; conhecer detalhes do framework além do necessário |
| **Middlewares** | Preocupações transversais | Error handler central; autenticação/autorização; logging de requisição | Regra de negócio |
| **Composition root** (`app`) | Montar a aplicação | Criar o app, carregar config, conectar o banco, registrar rotas e middlewares, injetar dependências | Conter rotas ou lógica de negócio |

Camadas opcionais, usadas quando necessárias:
- `validators/` (ou `schemas/`): regras de validação reutilizadas por criar e atualizar.
- `services/`: apenas para **integrações externas** (e-mail, gateway de pagamento). Regra de negócio fica nos controllers.
- `utils/`: funções puras e genéricas, sem estado e sem acesso a banco.

## 2. Direção das dependências

```
Routes  →  Controllers  →  Models  →  Banco
   ↑            ↑
Middlewares   Services (integrações externas)
          Config ← usado por todos
```

- Uma camada só chama a camada **abaixo** dela. Models nunca importam controllers; controllers nunca importam routes.
- Dependências (conexão de banco, serviços) são **criadas no composition root** e passadas adiante, nunca criadas como globais no import do módulo.
- Routes e controllers não importam o driver do banco"

## 3. Estrutura de diretórios alvo

```
<projeto>/
├── <app_file>                  # entry point: só importa create_app() e roda
├── requirements.txt
├── .env.example                # variáveis necessárias, sem valores reais
└── src/
    ├── <app_file>              # create_app(): composition root
    ├── config/
    │   └── <settings_file>
    ├── <database_file>             # conexão / instância do ORM
    ├── models/
    │   └── <entidade>_model
    ├── controllers/
    │   └── <recurso>_controller
    ├── views/                  # (ou routes/)
    │   └── <recurso>_routes # um Blueprint por recurso
    ├── middlewares/
    │   ├── error_handler
    │   └── auth             # se houver endpoints protegidos
    ├── validators/             # opcional
    └── services/               # opcional: integrações externas
```

Convenções:
- Um arquivo por entidade (models) e por recurso (controllers e routes). Nada de arquivo único com todos os domínios.
- Nomes de arquivo seguem a convenção da linguagem (snake_case em Python, camelCase/ponto em JS).
- Se a linguagem/framework for outro, mantenha as mesmas camadas com a convenção de pastas dessa stack.

## 4. Regras obrigatórias da refatoração

1. **Contrato preservado:** mesmos paths, métodos HTTP, status codes e formato de resposta do inventário da Fase 1. Única exceção permitida: remover dados sensíveis da resposta (ex: senha ou hash).
2. **Comando de execução preservado:** o app continua iniciando com o mesmo comando de antes (`python app.py`, `npm start`). Em Python, o `app.py` da raiz vira um entry point fino que chama `create_app()`.
3. **Config externa:** todo segredo e parâmetro de ambiente vem de `config/settings` → variáveis de ambiente. Valores padrão são permitidos apenas para desenvolvimento local e nunca são credenciais reais. `DEBUG` vem do ambiente e é `False` por padrão.
4. **Error handling centralizado:** um único handler converte exceções em resposta JSON. Controllers lançam erros (ex: `NotFoundError`, `ValidationError`); rotas não repetem `try/except`. Erros 500 não expõem `str(e)` ao cliente.
5. **Sem estado global mutável:** conexões e caches são criados no composition root e injetados.
6. **Endpoints perigosos:** rotas que executam SQL arbitrário ou apagam o banco devem ser removidas ou protegidas por autenticação de admin e desativadas fora do ambiente de desenvolvimento. Se forem mantidas, documente a decisão no resumo da Fase 3.
7. **Dados de seed:** se o projeto cria dados iniciais, mantenha esse comportamento (em módulo próprio) para que os endpoints continuem retornando dados.
8. **Remover código antigo:** após migrar, apague os arquivos antigos que ficaram sem uso (ex: o antigo arquivo monolítico de models ou a classe "Manager" que concentrava tudo). Não deixe duas versões do mesmo código.

## 5. Adaptação ao nível de organização

| Situação detectada na Fase 1 | O que fazer |
|---|---|
| Monolito sem camadas | Criar toda a estrutura acima; distribuir o código por entidade/recurso |
| Já tem `models/` adequados | Manter; apenas corrigir findings (ex: remover senha do `to_dict`) |
| Tem `routes/` com regra de negócio | Criar `controllers/` e mover a lógica para lá; as rotas ficam finas |
| Tem `services/` com regra de negócio | Mover regra para controllers; manter em services só integrações externas |
| Tem `utils/` com funções duplicadas ou sem uso | Remover duplicatas/código morto; manter só funções puras usadas |
| Config hardcoded no entry point | Extrair para `config/settings` |

## 6. **Autenticação e autorização (P04):** proteja todo endpoint sensível. A decisão segue esta tabela, em qualquer projeto:

   | Tipo de endpoint | Acesso |
   |---|---|
   | Leitura pública de catálogo/conteúdo, health check, índice, cadastro de conta, login | Público (mantém o acesso original) |
   | Leitura ou alteração de dados de um usuário específico (perfil, pedidos, tarefas, matrículas) | Próprio usuário ou admin |
   | Criação, alteração ou exclusão de recursos compartilhados; listagens de todos os usuários ou registros; relatórios; alteração de papel/permissão | Admin |
   | Operações destrutivas em massa (reset do banco) | Admin |
   | Execução de SQL ou código enviado pelo cliente | Remover (não existe versão segura) |

   Regras complementares:
   - **Login:** se o projeto tem login, ele passa a emitir um token assinado (mantendo o nome do campo de resposta, se já existia). Se o projeto não tem login, proteja as rotas de admin com um `ADMIN_TOKEN` lido da configuração; se a variável não estiver definida, gere um valor aleatório no boot e registre-o uma vez no log (apenas fora de produção).
   - **Sem travas extras:** não desative endpoints protegidos por flags adicionais (ex: `ALLOW_X=false`). Autenticação + autorização bastam; o endpoint deve continuar funcionando para quem tem permissão.
   - **Contas de teste:** `python app.py` / `npm start` sem variáveis extras deve subir com as mesmas contas de teste do projeto original (senhas em hash), para que o login e os endpoints protegidos possam ser validados.
   - **Respostas:** 401 para credencial ausente ou inválida, 403 para permissão insuficiente, no mesmo formato de erro do projeto.
   - **Validação:** chame cada endpoint protegido com uma credencial válida (deve responder como na linha de base) e sem credencial (deve responder 401).
   - **Documentação:** liste no resumo da Fase 3 ("Contract changes") e no README do projeto quais endpoints passaram a exigir autenticação e como obter o token.

## 7. Checklist de conformidade (verificar ao final da Fase 3)

- [ ] Estrutura de diretórios segue a seção 3
- [ ] Configuração extraída para módulo de config (sem segredos hardcoded)
- [ ] Models abstraem os dados (nenhum SQL fora de models)
- [ ] Views/Routes apenas roteiam (nenhuma regra de negócio)
- [ ] Controllers concentram o fluxo
- [ ] Error handling centralizado
- [ ] Entry point claro e com o mesmo comando de execução
- [ ] Aplicação inicia sem erros
- [ ] Todos os endpoints do inventário respondem (sem 500 e sem 404 inesperado)