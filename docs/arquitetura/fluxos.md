# Fluxos

Como os pedaços do ELO trabalham juntos nos quatro caminhos mais importantes. Cada seção diz onde está o código, para conferir antes de mudar.

## Autenticação e sessão única

O login usa a tela padrão do Django com um formulário que só aceita contas administrativas. Quem confere a senha depende de `AUTH_LDAP_SERVER_URI`:

- **preenchida** (produção): o `LDAPBackend` do `django-auth-ldap` confere no AD;
- **vazia** (desenvolvimento e testes): o `ModelBackend` do Django confere a senha guardada no banco.

```mermaid
sequenceDiagram
    actor U as Usuário
    participant L as UserLoginView
    participant B as Backend (AD ou Django)
    participant AD as Active Directory
    participant S as Sinal user_logged_in
    participant DB as Banco

    U->>L: usuário e senha
    L->>B: authenticate()
    alt com AD
        B->>AD: busca o usuário com a conta de serviço
        B->>AD: confere a senha do usuário
        B->>AD: lê os grupos
        B->>DB: cria ou atualiza o User<br/>(nome, e-mail, is_staff, is_superuser)
    else sem AD
        B->>DB: confere a senha
    end
    L->>L: confirm_login_allowed: recusa sem is_staff
    L->>S: login()
    S->>DB: apaga a sessão anterior da conta
    S->>DB: grava a sessão atual em SessaoAtiva
    L-->>U: redireciona para a lista de projetos
```

1. **Formulário** (`AdminOnlyAuthenticationForm`, `contas/views.py`): depois da senha certa, recusa a conta que não tem `is_staff` nem é superusuário.
2. **Grupos do AD** (`elo/elo/settings.py`): `LDAP_STAFF_GROUP_DN` liga o `is_staff` e `LDAP_SUPERUSER_GROUP_DN` liga o `is_superuser`. Como `AUTH_LDAP_ALWAYS_UPDATE_USER` está ligado, nome, e-mail e grupos são relidos a cada login: quem sai do grupo perde o acesso no próximo login.
3. **Sessão única** (`contas/signals.py`): ao entrar, o sinal apaga a sessão anterior da conta e grava a nova em `SessaoAtiva`. No outro dispositivo, a próxima requisição chega sem sessão e vai para o login.
4. **Garantia extra** (`SessaoUnicaMiddleware`): se uma requisição chegar com uma sessão que não é a registrada, ela é encerrada com a mensagem "Sua sessão foi encerrada porque esta conta foi acessada em outro dispositivo". Contas que já estavam logadas antes do recurso têm a sessão atual adotada.
5. **Saída:** o logout só aceita POST (botão do menu).

Para depurar o login pelo AD, use `LDAP_DEBUG=True` e veja o log do contêiner. Ver [Instalação](../operacao/instalacao.md).

## Controle de acesso

Cada requisição passa pelos middlewares de `contas` na ordem de `MIDDLEWARE` em `elo/elo/settings.py`:

```mermaid
flowchart TD
    r[Requisição] --> auth{Logado?}
    auth -- não --> view0[View]
    view0 --> lr{View exige login?}
    lr -- sim --> login[Tela de login]
    lr -- não --> ok0[Responde]
    auth -- sim --> su[SessaoUnicaMiddleware:<br/>sessão é a registrada?]
    su -- não --> login
    su -- sim --> staff{AdminOnlyAccessMiddleware:<br/>is_staff ou superusuário?}
    staff -- não --> login
    staff -- sim --> sup{Superusuário?}
    sup -- sim --> view[View]
    sup -- não --> area{ControleAcessoMiddleware:<br/>a rota está em URL_AREA?}
    area -- não --> view
    area -- sim --> nivel{Nível da conta na área}
    nivel -- sem acesso --> desvio[Vai para a primeira área liberada<br/>ou sai, se não houver nenhuma]
    nivel -- ver --> escrita{POST ou tela de edição?}
    escrita -- sim --> desvio
    escrita -- não --> view
    nivel -- ver e editar --> view
    view --> audit[RegistroAcoesMiddleware:<br/>grava POST, PUT, PATCH e DELETE]
```

As regras ficam em `contas/acesso.py`:

- `AREAS`: as seis áreas, na ordem do menu. A ordem define a "primeira área liberada".
- `URL_AREA`: o mapa de cada `url_name` para a sua área. Rota fora do mapa não passa pelo controle por área (login, logout, a tela Acessos, a página inicial).
- `URLS_SEMPRE_EDITAR`: telas de criação e edição, que pedem "ver e editar" até para abrir.
- `AREAS_SOMENTE_LEITURA`: Dashboard e Registro de ações, que não aceitam "editar".
- Sem registro em `AcessoPagina`, a conta não tem acesso à área. O superusuário não depende desses registros.

A tabela de cada rota com o nível exigido é gerada do código: [Rotas e permissões](../referencia/rotas.md).

Problemas conhecidos, registrados nos testes ([Testes › Bugs encontrados](../desenvolvimento/testes.md#bugs-encontrados)):

- o `MessageMiddleware` vem depois dos middlewares de `contas`, e uma conta que perde o `is_staff` com a sessão aberta recebe erro 500;
- três remoções aceitam GET e passam pelo controle como leitura;
- a tela **Acessos** permite dar "ver" no Registro de ações, mas a view só aceita superusuário.

## Avisos

O ELO manda três tipos de mensagem. Todas passam por `projetos/notificacoes.py`, e as que vão ao pesquisador ficam registradas em `AvisoEnviado`. Os alertas da lista de projetos não são mensagens: são calculados a cada abertura da tela por `calcular_alertas`, em `projetos/alertas.py`.

| Mensagem | Quando | Para quem | Canal | Texto |
|---|---|---|---|---|
| Aviso periódico | comando `enviar_avisos`, agendado no servidor | líder do projeto | e-mail e/ou WhatsApp, pela preferência do pesquisador | `ConfiguracaoAviso` (aba Avisos da edição de qualquer projeto; vale para todos) |
| Cobrança de CEP ou relatório | a equipe clica no alerta da lista de projetos | líder do projeto | e-mail | `ConfiguracaoAlertas` (Ajustes), editável antes do envio |
| Aviso ao NIS | ao salvar o projeto marcado para o NIS, uma vez só, e pelo botão "Reenviar ao NIS" | e-mail do NIS definido em Ajustes | e-mail | montado em `_texto_aviso_nis` |

```mermaid
sequenceDiagram
    participant C as cron
    participant E as enviar_avisos
    participant N as notificacoes.py
    participant DB as Banco
    participant M as Servidor de e-mail
    participant W as CallMeBot

    C->>E: python manage.py enviar_avisos
    E->>DB: ConfiguracaoAviso (ativo? intervalo?)
    loop cada projeto
        E->>N: obter_lider(projeto)
        E->>DB: último AvisoEnviado do projeto
        alt sem aviso há mais de intervalo_dias
            E->>N: enviar_aviso_para_lider()
            opt prefere e-mail
                N->>M: send_mail
            end
            opt prefere WhatsApp
                N->>W: GET com telefone, texto e chave
            end
            N->>DB: um AvisoEnviado por canal (sucesso ou falha)
        end
    end
    E-->>C: totais de envios e falhas
```

Pontos de atenção:

- **Variáveis do texto:** `{nome}`, `{titulo}` e `{sig_id}` em todos. As cobranças têm também `{data_aprovacao}`, `{data_parecer_cep}`, `{prazo_cep}`, `{tipo_relatorio}`, `{vencimento_relatorio}` e `{prazo_relatorio}`. Uma variável desconhecida fica como está no texto.
- **Sem servidor de e-mail** (`EMAIL_HOST` vazio), os e-mails vão para o log do contêiner.
- **WhatsApp:** cada pesquisador gera a própria chave do CallMeBot e ela fica no cadastro dele. O telefone, o texto e a chave vão na URL da API.
- **Opções do comando:** `--force` ignora o intervalo e a configuração desativada; `--projeto SIG_ID` envia para um projeto só.
- **Tipos de aviso** (`TipoAviso`, tela **Avisos**): textos cadastráveis. Hoje nenhum envio usa esses textos. Ver o [guia de aviso](../desenvolvimento/guias/aviso.md).

## Dados do painel e retratos

O painel nunca calcula direto sobre os models. Os dados passam por três camadas:

```mermaid
flowchart LR
    db[(Banco:<br/>projetos e contas)] --> dados[dados_banco.carregar]
    dados --> contrato[contrato.py<br/>DadosDashboard]
    contrato --> ret[retratos.atualizar<br/>grava se mudou]
    ret --> r[(Retrato<br/>JSON)]
    r --> carregar[retratos.carregar<br/>atual ou antigo]
    contrato --> carregar
    carregar --> ind[indicadores.py<br/>só contas, sem banco]
    ind --> views[views do dashboard] --> tela[Telas do painel]
```

1. **`dados_banco.py`** lê os models de `projetos` e `contas` e devolve objetos de `contrato.py` (`DadosProjeto`, `ItemOrcamento`, `EntregaRelatorio`, `DadosPesquisador`). É o único lugar que conhece os models.
2. **`contrato.py`** define o formato com dataclasses. Todo campo novo precisa de valor padrão, para os retratos antigos continuarem abrindo.
3. **`retratos.py`** serializa os dados em JSON, calcula um sha256 e grava um `Retrato` só se a assinatura mudou. A cada abertura do painel, `carregar()` lê os dados atuais e grava um retrato "automático" se algo mudou. Com `?retrato=<id>`, devolve um retrato antigo, e as contas usam a data dele como "hoje".
4. **`indicadores.py`** faz as contas (contagens, medianas, dias úteis, faixas) sobre as dataclasses, sem tocar no banco. Por isso os testes dele são rápidos (`SimpleTestCase`).
5. **Views** (`dashboard/views.py`) escolhem o retrato, aplicam os filtros (`?ano=`, `?tipo=`) e passam o resultado aos templates.

Retratos também são gravados pelos comandos `aplicar_carga` (origem "carga") e `atualizar_indicadores` (origem "manual"). A versão do formato fica em `retratos.VERSAO`: aumente quando mudar o contrato.

A fórmula de cada indicador entra em Regras de negócio, na [issue #12](https://github.com/VictorPontual/ELO/issues/12). Para criar um: [guia de indicador](../desenvolvimento/guias/indicador.md).
