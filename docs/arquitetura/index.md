# Arquitetura

O ELO é um projeto Django com três apps, servido pelo gunicorn num contêiner Docker, atrás do proxy reverso Traefik, com banco PostgreSQL. Os diagramas desta página são texto (Mermaid) dentro do repositório e não trazem endereços reais: os da instalação são pedidos à **infra do hospital**.

## Contexto

Quem usa o ELO e com que sistemas ele conversa.

```mermaid
flowchart LR
    equipe([Equipe da UGPesq<br/>navegador])
    pesq([Pesquisadores])
    nis([Núcleo de Inovação])
    infra([Infra do hospital])

    subgraph servidor[Servidor do hospital]
        traefik[Traefik<br/>HTTPS]
        elo[ELO<br/>Django + gunicorn]
        agenda[Agendador<br/>cron]
    end

    db[(PostgreSQL)]
    ad[Active Directory]
    smtp[Servidor de e-mail]
    callmebot[CallMeBot<br/>API de WhatsApp]
    cdn[jsDelivr e Google Fonts]

    equipe -->|HTTPS| traefik --> elo
    equipe -.->|Chart.js e fontes| cdn
    elo -->|SQL, TLS opcional| db
    elo -->|LDAPS: login e grupos| ad
    elo -->|SMTP| smtp
    elo -->|HTTPS| callmebot
    agenda -->|manage.py enviar_avisos| elo
    smtp --> pesq
    smtp --> nis
    callmebot --> pesq
    infra -.->|instala e atualiza<br/>com o pacote zip| servidor
```

| Sistema | Para quê | Configuração |
|---|---|---|
| Traefik | Termina o HTTPS e encaminha ao contêiner do ELO pela rede `traefik_proxy`. | Rótulos no `docker-compose.yml`. Ver [Instalação](../operacao/instalacao.md). |
| PostgreSQL | Todos os dados do sistema. | `DB_*` ou `DATABASE_URL`. |
| Active Directory | Login e definição de quem é conta administrativa ou superusuário. | `AUTH_LDAP_*` e `LDAP_*`. |
| Servidor de e-mail | Avisos, cobranças e aviso ao NIS. | `EMAIL_*`. Vazio, os e-mails vão para o log. |
| CallMeBot | WhatsApp dos avisos periódicos, para quem prefere esse canal. Cada pesquisador gera a própria chave. | Nenhuma variável: a chave fica no cadastro do pesquisador. |
| Agendador | Roda o `enviar_avisos` de tempos em tempos. | No servidor, pela infra. |
| jsDelivr e Google Fonts | O navegador de quem usa baixa daí o Chart.js dos gráficos do painel e as fontes. O servidor não acessa esses sites. | `dashboard/templates/dashboard/_base.html` e `static/css/base.css`. Sem acesso a eles, os gráficos não aparecem e a fonte muda. |

Todas as variáveis estão em [Variáveis de ambiente](../referencia/variaveis.md).

## Componentes

O que há dentro do contêiner e quem depende de quem.

```mermaid
flowchart TB
    req[Requisição HTTP] --> mw

    subgraph projeto[Projeto Django: elo/elo]
        mw[Middlewares<br/>segurança, WhiteNoise, sessão, CSRF, autenticação,<br/>sessão única, só contas administrativas,<br/>controle por área, auditoria]
        urls[urls.py]
    end

    mw --> urls
    urls --> contas
    urls --> projetos
    urls --> dashboard

    subgraph contas[contas]
        c1[login e pesquisadores]
        c2[acesso.py: áreas e níveis]
        c3[middleware.py e signals.py]
    end

    subgraph projetos[projetos]
        p1[cadastro, edição, acompanhamento]
        p2[alertas.py e classificacao.py]
        p3[notificacoes.py e historico.py]
        p4[comando enviar_avisos]
    end

    subgraph dashboard[dashboard]
        d1[dados_banco.py → contrato.py → indicadores.py]
        d2[retratos.py]
        d3[comandos aplicar_carga e atualizar_indicadores]
    end

    projetos -->|Pesquisador| contas
    contas -->|VinculoPesquisador| projetos
    dashboard -->|lê os models| projetos
    dashboard -->|Pesquisador| contas
    dashboard -->|prazos| p2
    contas --> db[(PostgreSQL)]
    projetos --> db
    dashboard --> db
```

### Responsabilidade de cada app

**`contas`**: quem entra e o que pode fazer.

- Tela de login (`UserLoginView`), com o backend do AD ou o do Django.
- Sessão única por conta (`SessaoAtiva`, sinal `registrar_sessao_unica` e `SessaoUnicaMiddleware`).
- Acesso por área (`acesso.py`, `AcessoPagina`, `ControleAcessoMiddleware`) e a tela **Acessos** do superusuário.
- Cadastro de pesquisadores (`Pesquisador`, ligado ao `auth.User`).
- Auditoria das ações de escrita (`RegistroAcao`, `RegistroAcoesMiddleware`).

**`projetos`**: o cadastro e o dia a dia.

- `Projeto` e tudo o que pendura nele: equipe, unidades, hospitais parceiros, metodologia, fomento, entregas, pendências, prorrogações, produtos, lançamentos e histórico.
- Listas de domínio com botão de criar (os endpoints `*_ajax`).
- Regras de prazo (`alertas.py`) e de classificação (`classificacao.py`).
- Envio de avisos e cobranças (`notificacoes.py`) e o comando `enviar_avisos`.
- Configurações globais de avisos e alertas (`ConfiguracaoAviso`, `ConfiguracaoAlertas`), editadas em **Ajustes**.

**`dashboard`**: o painel, só leitura.

- Lê o banco e monta os dados no formato de `contrato.py`.
- Calcula os indicadores (`indicadores.py`), sem acessar o banco.
- Guarda retratos dos dados (`Retrato`) e permite ver um retrato antigo.
- Comandos `aplicar_carga` (carga da planilha) e `atualizar_indicadores`.

### Dependências entre as apps

- `projetos` usa o `Pesquisador` de `contas` na equipe e nos avisos.
- `contas` aponta para `projetos.VinculoPesquisador` no cadastro do pesquisador, e a tela de pesquisador usa as listas de `projetos.forms`. É uma dependência circular entre as duas: por isso `contas/acesso.py` não importa models no topo do arquivo.
- `dashboard` lê os models de `projetos` e de `contas` e as regras de `projetos/alertas.py`. Nenhuma das outras apps depende de `dashboard`.

## Tecnologias

| Peça | Versão | Onde está definida |
|---|---|---|
| Python | 3.13 | `Dockerfile` |
| Django | 6.0 | `requirements.txt` |
| PostgreSQL | 16 em desenvolvimento | `docker-compose.dev.yml`. Em produção, pedir à infra. |
| gunicorn | 23 | `requirements.txt` e `docker-compose.yml` |
| WhiteNoise | 6.9 | `requirements.txt`. Serve os arquivos estáticos do próprio app. |
| Chart.js | 4.4 | carregado da CDN jsDelivr em `dashboard/templates/dashboard/_base.html` |
| django-auth-ldap | 5.1 | `requirements-ldap.txt`. Login pelo AD. |
| Traefik | da infra | rótulos no `docker-compose.yml` |

O idioma é `pt-br` e o fuso é `America/Sao_Paulo`. O banco guarda as horas em UTC.

## Detalhes

- [Fluxos](fluxos.md): autenticação e sessão única, controle de acesso, avisos e dados do painel.
- [Modelo de dados](../referencia/modelo-de-dados.md): diagrama ER e dicionário, gerados dos models.
- [Rotas e permissões](../referencia/rotas.md): cada rota com a área e o nível exigidos.
