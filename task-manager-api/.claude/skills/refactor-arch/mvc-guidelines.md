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

## 3. Estrutura de diretórios alvo

### Python / Flask
```
<projeto>/
├── app.py                      # entry point: só importa create_app() e roda
├── requirements.txt
├── .env.example                # variáveis necessárias, sem valores reais
└── src/
    ├── __init__.py
    ├── app.py                  # create_app(): composition root
    ├── config/
    │   └── settings.py
    ├── database.py             # conexão / instância do ORM
    ├── models/
    │   └── <entidade>_model.py
    ├── controllers/
    │   └── <recurso>_controller.py
    ├── views/                  # (ou routes/)
    │   └── <recurso>_routes.py # um Blueprint por recurso
    ├── middlewares/
    │   ├── error_handler.py
    │   └── auth.py             # se houver endpoints protegidos
    ├── validators/             # opcional
    └── services/               # opcional: integrações externas
```

### Node.js / Express
```
<projeto>/
├── package.json                # script "start" continua funcionando
├── .env.example
└── src/
    ├── app.js                  # composition root + app.listen (entry point)
    ├── config/
    │   └── settings.js
    ├── database.js
    ├── models/
    │   └── <entidade>.model.js
    ├── controllers/
    │   └── <recurso>.controller.js
    ├── routes/
    │   └── <recurso>.routes.js # um express.Router por recurso
    ├── middlewares/
    │   ├── errorHandler.js
    │   └── auth.js
    ├── validators/             # opcional
    └── services/               # opcional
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

## 6. Checklist de conformidade (verificar ao final da Fase 3)

- [ ] Estrutura de diretórios segue a seção 3
- [ ] Configuração extraída para módulo de config (sem segredos hardcoded)
- [ ] Models abstraem os dados (nenhum SQL fora de models)
- [ ] Views/Routes apenas roteiam (nenhuma regra de negócio)
- [ ] Controllers concentram o fluxo
- [ ] Error handling centralizado
- [ ] Entry point claro e com o mesmo comando de execução
- [ ] Aplicação inicia sem erros
- [ ] Todos os endpoints do inventário respondem (sem 500 e sem 404 inesperado)