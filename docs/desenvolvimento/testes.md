# Testes automatizados

Os testes do ELO ficam todos em `elo/tests/`, separados por app. Rodam com
`elo.settings_localtest`, que troca o banco por um SQLite descartável e desliga o que exige
HTTPS. Por isso não mexem no PostgreSQL de desenvolvimento nem precisam dele.

## Como rodar

Primeiro prepare o [ambiente local](../primeiros-passos/ambiente-local.md), com ou sem Docker.
Depois, na raiz do repositório:

=== "Com Docker"

    ```bash
    docker compose -f docker-compose.dev.yml run --rm --no-deps \
      -e DJANGO_SETTINGS_MODULE=elo.settings_localtest \
      web python manage.py test tests
    ```

    `--no-deps` dispensa o contêiner `db`. O código é o da sua máquina, montado no
    contêiner, então não é preciso refazer a imagem. No Linux, acrescente
    `--user "$(id -u):$(id -g)"` depois de `--no-deps` para os arquivos gerados não ficarem
    com dono `root`.

=== "Sem Docker (PowerShell)"

    ```powershell
    cd elo
    $env:DJANGO_SETTINGS_MODULE = "elo.settings_localtest"
    python manage.py test tests
    ```

=== "Sem Docker (Linux e macOS)"

    ```bash
    cd elo
    DJANGO_SETTINGS_MODULE=elo.settings_localtest python manage.py test tests
    ```

Para rodar só uma parte, troque `tests` pelo caminho do módulo:

```bash
python manage.py test tests.projetos                          # uma app
python manage.py test tests.projetos.test_endpoints           # um arquivo
python manage.py test tests.projetos.test_endpoints.AjaxTests # uma classe
```

**Como conferir:** a execução termina com `OK (expected failures=7)`. Em 23/12/2026 eram
234 testes (`Ran 234 tests`). As sete falhas esperadas são bugs conhecidos, descritos mais
abaixo. Qualquer `FAILED` é um problema.

## Cobertura

O `coverage` mede quais linhas do código os testes executam. Ele fica em
`requirements-dev.txt`, fora da imagem de produção.

=== "Com Docker"

    ```bash
    docker compose -f docker-compose.dev.yml run --rm --no-deps \
      -e DJANGO_SETTINGS_MODULE=elo.settings_localtest -e HOME=/tmp \
      web sh -c 'pip install -q --user -r /app/requirements-dev.txt \
        && python -m coverage run manage.py test tests \
        && python -m coverage report'
    ```

    O `coverage` é instalado no contêiner a cada execução e some quando ele termina.

=== "Sem Docker"

    Com o ambiente virtual ativo, na raiz do repositório:

    ```bash
    pip install -r requirements-dev.txt
    cd elo
    ```

    Depois defina `DJANGO_SETTINGS_MODULE` como em [Como rodar](#como-rodar) e rode:

    ```bash
    python -m coverage run manage.py test tests
    python -m coverage report
    ```

Para ver linha a linha no navegador, troque `coverage report` por `coverage html` e abra
`elo/htmlcov/index.html`. A configuração fica em `elo/.coveragerc`: as migrations, os
settings e os próprios testes ficam fora da conta.

Evolução em 15/12/2026:

| | Testes que já existiam | + endpoints | + unitários |
|---|---|---|---|
| Total | 78% | 89% | 96% |
| `projetos/views.py` | 50% | 88% | 88% |
| `contas/views.py` | 70% | 95% | 98% |
| `contas/middleware.py` | 55% | 84% | 94% |
| `projetos/notificacoes.py` | 40% | 60% | 96% |
| comandos `aplicar_carga`, `atualizar_indicadores`, `enviar_avisos` | 0% | 0% | 96% a 100% |

## Organização

```
elo/tests/
  apoio.py                  usuários por perfil, cenário de dados e catálogo de rotas
  test_controle_acesso.py   login e permissão em todas as rotas
  test_env_example.py       o .env.example lista as variáveis que o código lê
  contas/
    test_unitarios.py       formulário do pesquisador, regras de acesso por página, middlewares
    test_endpoints.py       login, logout, sessão única, pesquisadores, registro de ações, acessos
  dashboard/
    test_unitarios.py       cálculo dos indicadores, retratos, leitura do banco, comandos
                            aplicar_carga e atualizar_indicadores
    test_endpoints.py       as cinco telas, filtros por querystring, retratos antigos
  projetos/
    test_unitarios.py       alertas, classificação, metodologia, fomento, NIS, histórico, migrations,
                            notificações (e-mail, WhatsApp, NIS), comando enviar_avisos,
                            formulários da aba Acompanhamento
    test_endpoints.py       lista, cadastro, edição, vínculos, avisos, ajustes, e-mails,
                            aba Acompanhamento e AJAX
```

Os arquivos `test_unitarios.py` começam com os antigos `tests.py` de cada app, movidos sem
mudar o conteúdo (só os imports). Alguns desses testes também fazem requisições às telas; o
nome indica o foco principal, a regra de negócio. Os testes unitários acrescentados depois
ficam no fim de cada arquivo, depois de um bloco de comentário.

### `apoio.py`

- **Usuários**: `criar_superusuario()`, `criar_comum()` (sem `is_staff`) e
  `criar_staff(nivel=...)`, uma conta administrativa com o mesmo nível (`'ver'` ou
  `'editar'`) em todas as áreas da tela de acessos.
- **Cenário**: `montar_cenario()` cria o projeto `P-1` com um item de cada tipo que as rotas
  recebem na URL (participação, unidade, hospital, produto, lançamento, pendência, entrega de
  relatório), mais um segundo projeto `P-2`, que serve para testar o acesso a um item de
  outro projeto. Todos os dados são fictícios.
- **Catálogo de rotas**: `CATALOGO` lista cada `url_name` do sistema com os argumentos da URL
  e o status que o superusuário recebe num GET. O `test_controle_acesso.py` percorre esse
  catálogo para testar login e permissões em todas as rotas de uma vez.

### Ao criar uma rota nova

Dois testes falham até que ela seja registrada:

1. `CatalogoTests.test_toda_rota_do_sistema_esta_no_catalogo` pede uma entrada no `CATALOGO`
   de `tests/apoio.py`.
2. `CatalogoTests.test_toda_rota_tem_area_de_acesso_ou_e_livre_de_proposito` pede o
   `url_name` em `URL_AREA` de `contas/acesso.py`. Se a rota não deve passar pelo controle
   por página, ela vai em `ROTAS_LIVRES`, no `apoio.py`.

Com isso, a rota nova já passa pelos testes de visitante sem login, conta sem `is_staff`,
conta sem acesso, conta só de leitura e superusuário.

## Como escrever um teste

1. **Escolha o arquivo.** Regra de negócio (cálculo, formulário, notificação) vai em `tests/<app>/test_unitarios.py`. Comportamento de uma rota (o que grava, para onde redireciona, que mensagem mostra) vai em `tests/<app>/test_endpoints.py`.
2. **Escolha a classe base:**
    - `SimpleTestCase` quando não há banco, como nos cálculos de `dashboard/indicadores.py`. É o mais rápido.
    - `TestCase` para quase todo o resto: cada teste roda numa transação desfeita no fim.
    - `TransactionTestCase` só para testes que aplicam migrations (ver o [guia de migration](guias/migration.md#migration-de-dados)).
3. **Monte os dados com o `apoio.py`:** `criar_staff(nivel=acesso.NIVEL_VER)` para uma conta com acesso, `montar_cenario()` para um projeto completo, `dados_do_formulario(form)` para um POST que não muda nada. Dados novos são sempre fictícios (`exemplo.org`, `P-1`).
4. **Descreva o comportamento no nome:** `test_get_nao_apaga`, `test_relatorio_vence_no_fim_do_ciclo`. Quem lê a falha deve entender a regra sem abrir o código.
5. **Não acesse a rede:** e-mail vai para `mail.outbox`, e o WhatsApp é substituído com `mock.patch('projetos.notificacoes.urlopen')`.
6. **Bug que você achou e não vai corrigir agora:** escreva o teste com o comportamento certo, marque com `@unittest.expectedFailure`, explique na docstring e inclua o bug na lista [Bugs encontrados](#bugs-encontrados).

Exemplos completos estão nos guias de [rota](guias/rota.md#5-teste-o-comportamento), [indicador](guias/indicador.md#3-teste-o-calculo) e [aviso](guias/aviso.md#5-testes).

## O que os testes de endpoint verificam

**Controle de acesso** (`test_controle_acesso.py`), para cada rota do catálogo:

| Quem | Resultado esperado |
|---|---|
| Visitante sem login | termina na tela de login, em GET e em POST |
| Conta sem `is_staff` | é deslogada e vai para o login (hoje dá erro 500, ver bugs) |
| Conta administrativa sem nenhuma área | é deslogada nas rotas controladas |
| Conta sem a área pedida | vai para a primeira área que pode ver |
| Conta com "ver" | abre as telas de leitura, não abre telas de edição, nenhum POST passa |
| Superusuário | recebe o status do catálogo em GET (200 nas telas, 405 nas ações só POST) |

**Por rota** (`*/test_endpoints.py`): o caminho feliz (grava, registra no histórico,
redireciona para o lugar certo), dados inválidos (não grava e mostra a mensagem), item
inexistente (404), item de outro projeto (404) e, nos AJAX, os códigos 200, 400, 404 e 405
e a resposta JSON. E-mails usam a caixa de saída de teste do Django: nada é enviado de
verdade.

## O que os testes unitários verificam

- **Notificações** (`projetos/notificacoes.py`): troca das variáveis `{nome}`, `{titulo}`,
  `{sig_id}` (variável desconhecida e chave malformada não quebram o texto), escolha do
  líder (só a função "Pesquisador principal", com e sem prefetch; outro membro não substitui), envio por e-mail
  e por WhatsApp com sucesso, sem contato e com falha, um registro `AvisoEnviado` por canal,
  cobrança com texto padrão ou editado, aviso ao NIS (texto, envio único, reenvio, falha
  do servidor de e-mail sem marcar como enviado).
- **WhatsApp**: a chamada à API do CallMeBot é sempre substituída por um mock. Os testes
  conferem a URL montada (telefone só com dígitos, texto codificado, chave), mas nenhuma
  requisição sai da máquina.
- **Comandos**: `enviar_avisos` (intervalo entre avisos, `--force`, `--projeto`,
  configuração desativada, líder sem preferência, falha de um canal), `atualizar_indicadores`
  (só grava retrato quando os dados mudam, `--forcar`, `--descricao`) e `aplicar_carga`
  (arquivo, entrada padrão, carga sem mudança, arquivo inexistente, carga vazia, SQL
  inválido sem gravar retrato). O SQLite dos testes só executa um comando SQL por vez, então
  a carga de teste tem um único `UPDATE`.
- **Regras de acesso** (`contas/acesso.py`): nível de anônimo, superusuário e conta comum,
  `pode_ver`/`pode_editar`, primeira área acessível na ordem do menu, quando o método exige
  "editar".
- **Middlewares**: IP vindo do proxy (`X-Forwarded-For`), falha ao gravar a auditoria sem
  derrubar a página, sessão antiga sem registro adotada.
- **Formulários**: produto (tipo novo criado na hora, situação só para administrador,
  título obrigatório quando gerado), lançamento (regras por categoria), pesquisador (nome de
  usuário técnico único, DDD, celular e e-mail na edição).
- **Funções auxiliares**: `serie_com_outros`, `_faixa`, `controle` e `_instituicao` do
  dashboard, `_para_json` dos retratos, `_texto` do histórico e a conversão de classificação.

## Bugs encontrados

Cada bug tem um teste marcado com `@unittest.expectedFailure`, que descreve o comportamento
correto e falha enquanto o bug existir. Quando o bug for corrigido, o teste passa e a
execução acusa `unexpected success` (e sai como `FAILED`): aí é só tirar o decorador.

1. **Remoção por GET** (`RemocaoPorGetTests`, 2 testes). `remover_pesquisador`,
   `remover_unidade` e `remover_hospital` não têm `@require_POST`. As telas usam formulário
   POST, mas abrir o link da URL também apaga. Como o controle de acesso só barra escrita em
   POST, uma conta com acesso só de "ver" consegue apagar a equipe, as unidades e os hospitais
   de um projeto. Correção: `@require_POST` nas três views.
2. **Conta sem `is_staff` logada dá erro 500** (`ContaSemStaffTests`). O
   `AdminOnlyAccessMiddleware` chama `messages.error()`, mas o `MessageMiddleware` vem depois
   dele na lista `MIDDLEWARE` de `elo/settings.py`. Acontece quando alguém perde o `is_staff`
   com a sessão aberta. O mesmo vale para o `SessaoUnicaMiddleware`, embora esse caminho
   quase não seja alcançado com sessões no banco. Correção: subir o `MessageMiddleware` para
   antes dos middlewares de `contas`.
3. **Redirecionamento externo na cobrança** (`CobrancaTests.test_next_externo_nao_e_seguido`).
   `enviar_cobranca_alerta` redireciona para o campo `next` sem conferir o domínio. As
   entregas de relatório já conferem com `_voltar()` em `projetos/views.py`. Correção: usar a
   mesma checagem.
4. **`?detalhamento=abc` em Produtos esperados dá erro 500**
   (`AjustesTests.test_produtos_esperados_com_detalhamento_nao_numerico`). Um valor não
   numérico gera `ValueError` em vez de 404. É menor, só acontece com a URL digitada à mão.
5. **Tempo esgotado no WhatsApp interrompe o `enviar_avisos`**
   (`EnvioWhatsappTests.test_tempo_esgotado_na_leitura_vira_falha`). `enviar_whatsapp` só
   trata `URLError`. Se a API conecta mas demora a responder, a leitura levanta
   `TimeoutError`, que escapa e para o comando no meio, sem avisar os projetos seguintes.
   Correção: tratar também `OSError` (que inclui os dois).

O bug 2 também aparece em `MiddlewaresTests.test_sessao_trocada_desloga_com_mensagem`: o
`SessaoUnicaMiddleware` tem o mesmo problema da ordem do `MessageMiddleware`. São sete
testes com falha esperada para cinco bugs.

Há ainda um comportamento a decidir, registrado como está hoje em
`StaffSoVerTests.test_registro_de_acoes_liberado_para_ver_ainda_exige_superusuario`: a tela
de acessos permite dar "ver" no Registro de Ações a uma conta comum, mas a view só aceita
superusuário. Ou a tela não deveria oferecer essa área, ou a view deveria aceitar quem tem o
acesso.

## O que ainda falta

Com 96% de cobertura, o que sobra é pouco e quase todo difícil de alcançar em teste:

- As checagens `if not (request.user.is_staff ...)` dentro das views de `projetos`: os
  middlewares barram antes, então essas linhas só rodariam se o middleware fosse removido.
- A leitura dos avisos do Postgres no `aplicar_carga` (o SQLite não tem avisos).
- Alguns `__str__` de modelos e ramos de formulários de compatibilidade com dados antigos.

O próximo tipo de teste que faria diferença é o de interface (navegador): os gráficos do
dashboard e os formulários com JavaScript (fomento, metodologia, criação de opções por AJAX)
não são exercitados pelo cliente de teste do Django.
