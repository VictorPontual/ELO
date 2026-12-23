# Roteiro de entrada

Para quem chega à equipe e vai alterar o código. Siga na ordem: no fim, você terá o ambiente rodando, os testes passando e um PR aberto.

## 1. Entender o sistema (meia hora)

1. [O que é o ELO](../visao-geral/index.md): quem usa, escopo e o que está fora dele.
2. [Glossário](../visao-geral/glossario.md): os termos que aparecem no código (CEP, anuência, detalhamento, retrato...).
3. [Arquitetura](../arquitetura/index.md) e [Fluxos](../arquitetura/fluxos.md): as três apps, o login, o controle de acesso, os avisos e o painel.
4. [Decisões (ADRs)](../decisoes/index.md): por que as coisas são como são.

## 2. Montar o ambiente

1. [Ambiente local](ambiente-local.md), com ou sem Docker.
2. [Variáveis de ambiente](variaveis.md), se precisar ligar e-mail ou AD.
3. [Testes](../desenvolvimento/testes.md): rode a suíte inteira.

**Como conferir:** o sistema abre em <http://localhost:8000>, você entra com o superusuário criado no passo a passo, e os testes terminam com `OK (expected failures=4)`.

## 3. Conhecer o repositório

```text
.
├── elo/                      projeto Django (rode o manage.py daqui)
│   ├── elo/                  settings, urls e wsgi
│   ├── contas/               login, sessão única, acesso por área, pesquisadores, auditoria
│   ├── projetos/             cadastro, acompanhamento, alertas, avisos, histórico
│   ├── dashboard/            indicadores, retratos e as telas do painel
│   ├── templates/base.html   página base (menu, mensagens)
│   ├── static/               CSS e JS comuns
│   └── tests/                todos os testes, separados por app
├── importacao/               scripts da carga da planilha
├── deploy/                   atualizar.sh e ATUALIZAR.txt, que vão no pacote do servidor
├── scripts/                  pacote de atualização e scripts da documentação
├── docs/                     este site
├── docker-compose.yml        produção (com Traefik)
├── docker-compose.dev.yml    desenvolvimento (app e PostgreSQL)
├── docker-compose.import.yml teste da carga da planilha
├── Dockerfile                imagem do app
├── requirements*.txt         dependências (app, LDAP, desenvolvimento, documentação)
└── zensical.toml             configuração deste site
```

Dentro de cada app, a divisão é a de sempre no Django (`models.py`, `views.py`, `urls.py`, `forms.py`, `templates/<app>/`, `static/<app>/`, `migrations/`), mais módulos com as regras:

| Módulo | O que tem |
|---|---|
| `contas/acesso.py` | áreas, níveis e o mapa de cada rota para a sua área |
| `contas/middleware.py` | sessão única, contas administrativas, controle por área e auditoria |
| `projetos/classificacao.py` | classificação institucional e detalhamento |
| `projetos/alertas.py` | prazos do CEP e dos relatórios |
| `projetos/notificacoes.py` | envio de e-mail, WhatsApp e aviso ao NIS |
| `projetos/historico.py` | histórico de cada projeto |
| `dashboard/dados_banco.py`, `contrato.py`, `indicadores.py`, `retratos.py` | o caminho dos dados do painel |

A referência completa (cada model, cada rota) é gerada do código: [Referência](../referencia/index.md).

## 4. Fazer a primeira contribuição

1. Leia [Como contribuir](../desenvolvimento/contribuir.md): branches, commits, PR e definição de pronto.
2. Escolha uma issue pequena nas [issues abertas](https://github.com/VictorPontual/ELO/issues). Um bom começo são os bugs conhecidos listados em [Testes](../desenvolvimento/testes.md#bugs-encontrados): cada um já tem um teste que passa a valer quando o bug é corrigido.
3. Crie a branch a partir da `dev`, faça a mudança com o teste, rode a suíte e abra o PR para a `dev`.
4. Se a mudança for de um tipo comum, siga o guia: [migration](../desenvolvimento/guias/migration.md), [rota](../desenvolvimento/guias/rota.md), [indicador](../desenvolvimento/guias/indicador.md) ou [aviso](../desenvolvimento/guias/aviso.md).

**Como conferir:** o PR mostra os workflows verdes (testes no ambiente local e documentação) e o modelo de PR preenchido.

## Problemas comuns

- Erros ao subir o ambiente: [Ambiente local › Problemas comuns](ambiente-local.md#problemas-comuns).
- Teste que falha só na sua máquina: confira se rodou com `DJANGO_SETTINGS_MODULE=elo.settings_localtest`. Sem isso, os testes tentam usar o banco do `.env`.
- `Referência desatualizada` no PR: você mudou um model, uma rota ou o `.env.example`. Rode `python scripts/gerar_referencia_docs.py` e faça commit do que mudou em `docs/referencia/`. Ver [Como editar a documentação](../desenvolvimento/documentacao.md#referencia-gerada-do-codigo).
- Falta informação interna (endereço do servidor, grupo do AD, regra de negócio): pergunte à **infra do hospital** ou à **UGPesq**. Este site não guarda esses dados.
